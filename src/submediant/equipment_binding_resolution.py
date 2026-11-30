"""Equipment adapters rebuild immutable owners before factories receive them."""
from dataclasses import dataclass,replace
from .component_model import (ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,NumericDisplay,NumericControlKind,require)
from .parameter_bindings import *

STRING_PARAMETERS=(('pressure','pressure_depth_cents'),('pressure_settle','pressure_settle_ms'),('pressure_lift','pressure_lift_ms'),
    ('level','level'),('decay','decay_seconds'),('pluck','pluck_strength'),('pluck_decay','pluck_decay_seconds'),
    ('harmonic_decay','harmonic_decay_seconds'),('brightness','brightness'),('octave_up','octave_up_level'),
    ('sub_octave','sub_octave_level'),('fourth','fourth_harmonic_level'),('quarter','quarter_frequency_level'))


@dataclass(frozen=True)
class ParameterProjection:
    resolved: ResolvedParameters
    root: str
    suppress_internal_signals: bool=False
    root_displays: tuple[DisplayElement,...]|None=None
    def __post_init__(self):
        from .component_model import identifier
        identifier(self.root);require(isinstance(self.resolved,ResolvedParameters) and type(self.suppress_internal_signals) is bool,'Invalid parameter projection')
        if self.root_displays is not None:
            require(isinstance(self.root_displays,tuple) and all(isinstance(e,DisplayElement) and e.signal_refs and all(ref.path[0]==self.root for ref in e.signal_refs) for e in self.root_displays),'Invalid parent power selection')


def string_parameter_node(d):
    from . import guitar_parameters as gp
    parameters={'pressure':gp.PRESSURE,'pressure_settle':gp.PRESSURE_SETTLE,'pressure_lift':gp.PRESSURE_LIFT,
        'level':gp.LEVEL,'decay':gp.DECAY,'pluck':gp.PLUCK_STRENGTH,'pluck_decay':gp.PLUCK_DECAY,
        'harmonic_decay':gp.HARMONIC_DECAY,'brightness':gp.BRIGHTNESS,'octave_up':gp.OCTAVE_UP,
        'sub_octave':gp.SUB_OCTAVE,'fourth':gp.FOURTH,'quarter':gp.QUARTER}
    voices=[];bank_exports=[];defaults=[]
    for i,string in enumerate(d.strings):
        v=string.voicing
        generator=ParameterNode('generator',tuple(ParameterSlot(id_,id_.replace('_',' ').title(),getattr(v,field),parameters[id_].control) for id_,field in STRING_PARAMETERS))
        slide=ParameterNode('slide',(ParameterSlot('amount','Slide amount',v.slide_level),))
        lift=ParameterNode('lift',(ParameterSlot('amount','Lift amount',v.lift_level),))
        exports=tuple(ForwardedParameter(id_,(ParameterTarget('generator',id_),)) for id_,_ in STRING_PARAMETERS)
        exports+=(ForwardedParameter('slide',(ParameterTarget('slide','amount'),)),ForwardedParameter('lift',(ParameterTarget('lift','amount'),)))
        voice=ParameterNode(string.id,(ParameterSlot('open_note','Open note',string.open_pitch,NumericControlKind.READOUT),),(generator,slide,lift),exports)
        voices.append(voice)
        names=[('open_note',string.open_pitch),*((id_,getattr(v,field)) for id_,field in STRING_PARAMETERS),('slide',v.slide_level),('lift',v.lift_level)]
        for id_,value in names:
            alias=f's{i+1}-{id_}'
            bank_exports.append(ForwardedParameter(alias,(ParameterTarget(string.id,id_),)))
            if not d.show_components: defaults.append(ParameterBinding(ParameterTarget('strings',alias),value))
    children=[ParameterNode('strings',children=tuple(voices),published=tuple(bank_exports))]
    for pickup in ('neck','bridge')[:d.pickup_count]:
        children.append(ParameterNode(pickup,(ParameterSlot('volume','Volume',getattr(d,pickup+'_volume')),ParameterSlot('tone','Tone',getattr(d,pickup+'_tone')))))
        for setting in ('volume','tone'):
            alias=pickup+'_'+setting;label=alias.replace('_',' ').title() if d.pickup_count==2 else setting.title()
            defaults.append(ParameterBinding(ParameterTarget(pickup,setting),getattr(d,alias),ParameterExposure(alias,label)))
    return ParameterNode(d.id,children=tuple(children),bindings=replace_bindings(tuple(defaults),d.parameter_bindings))


def rebuild_strings(d,values):
    strings=[]
    for s in d.strings:
        path=(d.id,'strings',s.id)
        voicing={field:values[ParameterAddress((*path,'generator'),id_)] for id_,field in STRING_PARAMETERS}
        voicing.update(slide_level=values[ParameterAddress((*path,'slide'),'amount')],lift_level=values[ParameterAddress((*path,'lift'),'amount')])
        strings.append(replace(s,open_pitch=values[ParameterAddress(path,'open_note')],voicing=replace(s.voicing,**voicing)))
    pickups={f'{p}_{name}':values[ParameterAddress((d.id,p),name)] for p in ('neck','bridge')[:d.pickup_count] for name in ('volume','tone')}
    return replace(d,strings=tuple(strings),**pickups)


def project_component(component,projection):
    if projection is None: return component
    controls=projection.resolved.controls;origins=set(projection.resolved.values)
    def visit(c,path=()):
        path=(*path,c.id);elements=[];by_id={ctl.address.id:ctl for ctl in controls if ctl.address.path==path}
        if c.panel:
            for e in c.panel.elements:
                key=ParameterAddress(path,e.id)
                if e.numeric and (key in origins or e.id in by_id): continue
                if e.signal and (projection.root_displays is not None or projection.suppress_internal_signals and len(path)>1): continue
                elements.append(e)
        if len(path)==1 and projection.root_displays is not None: elements.extend(projection.root_displays)
        for id_,ctl in by_id.items():
            elements.append(DisplayElement(id_,ctl.label,DisplayKind.SETTING,value=ctl.value.text,numeric=NumericDisplay(ctl.value,ctl.control)))
        children=tuple(visit(child,path) for child in c.children)
        panel=ComponentPanel(c.panel.title if c.panel else c.label,tuple(elements))
        def empty(node): return (node.panel is None or not node.panel.elements) and all(empty(ch) for ch in node.children)
        # Collapse only fully empty implementation groups after parameter ownership
        # and explicit parent signal selection have removed their content.
        collapse=bool(children) and (projection.suppress_internal_signals or projection.root_displays is not None) and all(empty(ch) for ch in children)
        arrangement=c.arrangement
        if arrangement is not None:
            from .panel_arrangement import project_arrangement
            arrangement=project_arrangement(arrangement,tuple(e.id for e in c.panel.elements) if c.panel else (),tuple(e.id for e in elements))
        return replace(c,panel=panel,children=children,exposed_interface_only=collapse,arrangement=arrangement)
    return visit(component)


def resolve_equipment(definition,resolver):
    from .equipment_model import GuitarDefinition
    if isinstance(definition,GuitarDefinition) and not definition.parameter_bindings and definition.power_displays is None:
        return replace(definition,parameter_projection=None) if definition.parameter_projection is not None else definition # legacy visual adapter
    node=definition.parameter_node
    if node is None:
        require(not definition.parameter_bindings,'Device does not publish parameters for bindings')
        if definition.power_displays is None: return replace(definition,parameter_projection=None) if definition.parameter_projection is not None else definition
        node=ParameterNode(definition.id)
    resolved=resolver.resolve(node)
    effective=definition.with_parameter_values(resolved.values)
    suppress=not getattr(definition,'show_components',True)
    return replace(effective,parameter_projection=ParameterProjection(resolved,definition.id,suppress,definition.power_displays))
