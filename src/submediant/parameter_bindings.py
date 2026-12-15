"""Resolve direct-child parameter ownership before constructing DSP or panels."""
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping
from .component_model import identifier,text,require,typed_tuple,NumericControlKind
from .ranged_values import RangedNumber


@dataclass(frozen=True)
class ParameterAddress:
    """Absolute owner path (1–8 component IDs) plus a parameter identifier.

    Paths identify declaration ownership, not a Python attribute traversal.
    Frozen addresses are keys in the resolved DSP-value table.

    >>> ParameterAddress(('studio', 'instrument'), 'gain').id
    'gain'"""
    path: tuple[str,...]
    id: str
    def __post_init__(self):
        require(isinstance(self.path,tuple) and 1<=len(self.path)<=8,'Invalid parameter owner path')
        for value in (*self.path,self.id): identifier(value)


@dataclass(frozen=True)
class ParameterSlot:
    """Locally declared control with an already-bound exact numeric value.

    ``id`` is stable identity, ``label`` display text, and ``control`` selects the
    presentation kind (knob by default). The value's range owns units/precision;
    passing a raw float instead of a RangedNumber is an error."""
    id: str
    label: str
    value: RangedNumber
    control: NumericControlKind=NumericControlKind.KNOB
    def __post_init__(self):
        identifier(self.id);text(self.label)
        require(isinstance(self.value,RangedNumber) and isinstance(self.control,NumericControlKind),'Invalid typed parameter declaration')


@dataclass(frozen=True)
class ParameterTarget:
    """Name one published parameter of a direct child.

    Ancestors cannot reach through a child to bind arbitrary grandchildren.
    The child must explicitly forward or expose the parameter first."""
    child: str
    parameter: str
    def __post_init__(self): identifier(self.child);identifier(self.parameter)


@dataclass(frozen=True)
class ParameterExposure:
    """Parent-owned public ID and display label for a bound child control.

    Exposure keeps the bound value adjustable at the parent. Omitting exposure
    from a binding fixes the value and removes the corresponding child control."""
    id: str
    label: str
    def __post_init__(self): identifier(self.id);text(self.label)


@dataclass(frozen=True)
class ForwardedParameter:
    """Publish one alias for one or more direct-child parameter targets.

    Targets must be nonempty and distinct. Resolution requires identical range
    specifications and equal values across a fan-out. Partial fan-out rebinding
    is rejected so one displayed control cannot disagree with its DSP targets."""
    id: str
    targets: tuple[ParameterTarget,...]
    def __post_init__(self):
        identifier(self.id);typed_tuple(self,'targets',ParameterTarget)
        require(self.targets and len(set(self.targets))==len(self.targets),'Invalid forwarded parameter targets')


@dataclass(frozen=True)
class ParameterBinding:
    """Parent assignment to a child interface, optionally exposed on the parent.

    ``value`` must retain the target's exact range, units and precision. Exposure
    transfers the visible control to the parent; ``None`` makes it fixed there.
    Bindings describe ownership before DSP/panel construction; they do not mutate
    a running instrument."""
    target: ParameterTarget
    value: RangedNumber
    exposure: ParameterExposure|None=None
    def __post_init__(self):
        require(isinstance(self.target,ParameterTarget) and isinstance(self.value,RangedNumber),'Expected typed parameter binding')
        require(self.exposure is None or isinstance(self.exposure,ParameterExposure),'Invalid parameter exposure')


@dataclass(frozen=True)
class ParameterNode:
    """Immutable declaration tree for local controls, children and ownership.

    ``parameters`` declares local slots; ``children`` holds immediate descendants;
    ``published`` forwards child interfaces and ``bindings`` assigns child values.
    IDs are unique within each collection. Resolution enforces depth/size limits,
    rejects competing assignments, and produces separate values and controls.
    Use ParameterResolver rather than manually interpreting this tree."""
    id: str
    parameters: tuple[ParameterSlot,...]=()
    children: tuple['ParameterNode',...]=()
    published: tuple[ForwardedParameter,...]=()
    bindings: tuple[ParameterBinding,...]=()
    def __post_init__(self):
        identifier(self.id)
        for name,kind in (('parameters',ParameterSlot),('children',ParameterNode),('published',ForwardedParameter),('bindings',ParameterBinding)): typed_tuple(self,name,kind)
        for values in (self.parameters,self.children,self.published):
            require(len({v.id for v in values})==len(values),'Duplicate parameter declaration')
        require(len(self.parameters)<=128 and len(self.children)<=32 and len(self.bindings)<=1024 and len(self.published)<=1024,'Parameter node limit exceeded')


@dataclass(frozen=True)
class ParameterControl:
    """Resolved display control and the complete set of DSP origins it owns.

    ``address`` identifies the current presentation owner. ``origins`` identifies
    all underlying declarations, constrained to that owner's subtree. The
    resolver verifies each origin has exactly this control's bound value."""
    address: ParameterAddress
    label: str
    value: RangedNumber
    control: NumericControlKind
    origins: tuple[ParameterAddress,...]
    def __post_init__(self):
        require(isinstance(self.address,ParameterAddress) and isinstance(self.value,RangedNumber) and isinstance(self.control,NumericControlKind),'Invalid resolved control')
        text(self.label);typed_tuple(self,'origins',ParameterAddress)
        require(self.origins and len(set(self.origins))==len(self.origins),'Invalid control origins')
        require(all(o.path[:len(self.address.path)]==self.address.path for o in self.origins),'Control escaped its owning parent')


@dataclass(frozen=True)
class BindingRecord:
    """Audit record of one parent assignment and the owners it superseded.

    ``owner`` and ``previous_owners`` are component paths. ``origins`` records
    original declaration addresses even after public aliases change. These
    records explain ownership; they are not additional signal processors."""
    owner: tuple[str,...]
    target: ParameterTarget
    value: RangedNumber
    exposure: ParameterExposure|None
    origins: tuple[ParameterAddress,...]
    previous_owners: tuple[tuple[str,...],...]
    def __post_init__(self):
        ParameterAddress(self.owner,'binding')
        require(isinstance(self.target,ParameterTarget) and isinstance(self.value,RangedNumber),'Invalid binding provenance')
        require(self.exposure is None or isinstance(self.exposure,ParameterExposure),'Invalid binding provenance alias')
        typed_tuple(self,'origins',ParameterAddress)
        require(self.origins,'Empty binding provenance')
        require(isinstance(self.previous_owners,tuple),'Invalid previous parameter owners')
        for owner in self.previous_owners: ParameterAddress(owner,'binding')


@dataclass(frozen=True)
class ResolvedParameters:
    """Validated immutable DSP values, visible controls and ownership evidence.

    ``values`` maps declaration addresses to exact numbers; ``controls`` contains
    the surviving display controls; ``manifest`` records binding provenance;
    ``interfaces`` maps the root's published names to original declarations.
    Input mappings are defensively copied into read-only proxies."""
    values: Mapping[ParameterAddress,RangedNumber]
    controls: tuple[ParameterControl,...]
    manifest: tuple[BindingRecord,...]
    interfaces: Mapping[str,tuple[ParameterAddress,...]]
    def __post_init__(self):
        require(isinstance(self.values,Mapping) and len(self.values)<=4096,'Invalid resolved parameter table')
        require(all(isinstance(k,ParameterAddress) and isinstance(v,RangedNumber) for k,v in self.values.items()),'Invalid resolved parameter value')
        object.__setattr__(self,'values',MappingProxyType(dict(self.values)))
        typed_tuple(self,'controls',ParameterControl);typed_tuple(self,'manifest',BindingRecord)
        require(len({c.address for c in self.controls})==len(self.controls),'Duplicate resolved control')
        require(all(all(o in self.values and self.values[o]==c.value for o in c.origins) for c in self.controls),'Resolved display/DSP value mismatch')
        require(isinstance(self.interfaces,Mapping),'Invalid published interface')
        frozen={}
        for name,origins in self.interfaces.items():
            identifier(name);require(isinstance(origins,tuple) and origins and all(o in self.values for o in origins),'Invalid interface origins')
            frozen[name]=origins
        object.__setattr__(self,'interfaces',MappingProxyType(frozen))


class ParameterResolver:
    """Resolve ownership before constructing DSP and instrument panels.

    Each parent binds only direct-child published interfaces. Fixed bindings
    remove child controls; exposed bindings create parent-owned controls. Ranges,
    units and precision must match exactly. No numeric coercion or fitting occurs.

    >>> from submediant.ranged_values import FixedRange
    >>> from submediant.parameter_bindings import ParameterNode, ParameterSlot, ParameterBinding, ParameterTarget, ParameterExposure, ParameterResolver, ParameterAddress
    >>> gain = FixedRange('0', '1', 2)
    >>> child = ParameterNode('body', (ParameterSlot('gain', 'Gain', gain.bind('.5')),))
    >>> binding = ParameterBinding(ParameterTarget('body', 'gain'), gain.bind('.25'),
    ...                            ParameterExposure('body-gain', 'Body gain'))
    >>> result = ParameterResolver().resolve(ParameterNode('instrument', children=(child,), bindings=(binding,)))
    >>> result.controls[0].address
    ParameterAddress(path=('instrument',), id='body-gain')
    >>> result.values[ParameterAddress(('instrument', 'body'), 'gain')].as_dsp_float()
    0.25
    >>> len(result.manifest)
    1"""
    implementation_id='submediant.parameter-owner-resolution-v1'
    def resolve(self,root: ParameterNode):
        require(isinstance(root,ParameterNode),'Expected a parameter tree')
        values={};controls={};manifest=[];last_owner={};node_count=0
        def view(origins):
            require(origins,'Empty parameter alias')
            selected=[values[key] for key in origins]
            require(all(v.spec==selected[0].spec for v in selected),'Fan-out needs identical parameter specifications')
            require(all(v==selected[0] for v in selected),'Unbound fan-out has unequal defaults')
            return selected[0]
        def visit(node,path=()):
            nonlocal node_count
            path=(*path,node.id);require(len(path)<=8,'Parameter depth exceeded')
            node_count+=1;require(node_count<=1024,'Parameter node limit exceeded')
            children={c.id:visit(c,path) for c in node.children};interface={}
            for slot in node.parameters:
                address=ParameterAddress(path,slot.id);require(address not in values,'Duplicate parameter identity')
                values[address]=slot.value;interface[slot.id]=(address,)
                controls[address]=ParameterControl(address,slot.label,slot.value,slot.control,(address,))
                require(len(values)<=4096,'Declared parameter limit exceeded')
            def target(t):
                require(t.child in children and t.parameter in children[t.child],'Binding must target a direct child published parameter')
                return children[t.child][t.parameter]
            assigned=set()
            for binding in node.bindings:
                origins=target(binding.target);expected=view(origins)
                require(all(not set(other).intersection(origins) or set(other)<=set(origins) for other in children[binding.target.child].values()),'Cannot split a published fan-out')
                require(binding.value.spec==expected.spec,'Binding parameter range/units/precision mismatch')
                require(not assigned.intersection(origins),'Competing parameter assignments')
                assigned.update(origins)
                previous=tuple(dict.fromkeys(last_owner.get(key,key.path) for key in origins))
                old_controls=[c for c in controls.values() if set(c.origins).intersection(origins)]
                require(all(set(c.origins)<=set(origins) for c in old_controls),'Cannot split a published fan-out')
                kind=old_controls[0].control if old_controls else NumericControlKind.KNOB
                for c in old_controls: controls.pop(c.address)
                for key in origins: values[key]=binding.value;last_owner[key]=path
                child=children[binding.target.child]
                for key in tuple(child):
                    if set(child[key]).intersection(origins): del child[key]
                if binding.exposure is not None:
                    exposure=binding.exposure;require(exposure.id not in interface,'Duplicate published exposure')
                    interface[exposure.id]=origins;address=ParameterAddress(path,exposure.id)
                    controls[address]=ParameterControl(address,exposure.label,binding.value,kind,origins)
                manifest.append(BindingRecord(path,binding.target,binding.value,binding.exposure,origins,previous))
            for published in node.published:
                require(published.id not in interface,'Duplicate published parameter')
                origins=tuple(dict.fromkeys(key for t in published.targets for key in target(t)))
                view(origins);interface[published.id]=origins
            return interface
        interface=visit(root)
        return ResolvedParameters(MappingProxyType(values),tuple(controls.values()),tuple(manifest),MappingProxyType(interface))


def replace_bindings(defaults,overrides):
    """Explicit declarations replace constructor defaults, never one another."""
    require(len({b.target for b in overrides})==len(overrides),'Competing parameter assignments')
    targets={b.target for b in overrides}
    return tuple(b for b in defaults if b.target not in targets)+tuple(overrides)
