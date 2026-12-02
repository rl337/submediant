"""Required per-view detail and exhaustive seven-layout contracts, with real inventories."""
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import io,unittest,wave
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from submediant.component_model import ComponentDefinition as C,SignalRef,audio_in,audio_out,identity
from submediant.equipment_model import EquipmentStudioDefinition,wire
from submediant.equipment_representation_model import (RepresentationFamily as F,ComponentPlot,ComponentDetail,GraphLayout,
    EquipmentViewRequest as Request,EquipmentViewOptions as Options,ViewSize,ComponentRepresentations)
from submediant.component_representations import ComponentRepresentationLayouts
from submediant.equipment_representation import EquipmentViewConfig,EquipmentViewRenderer
from submediant.observation_snapshots import ObservationEquipment

ROOT=Path(__file__).resolve().parents[1]


def fixture(component):
    data=io.BytesIO()
    with wave.open(data,'wb') as wav:wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(24000);wav.writeframes(bytes(2000))
    values=np.sin(np.arange(1000)*.07)*.1
    signals={SignalRef(path,p.id):values for path,node in component.walk() for p in node.ports if p.kind.value=='audio'}
    return SimpleNamespace(signals=signals,plan=SimpleNamespace(effective_studio=SimpleNamespace(devices=(ObservationEquipment(component),),routing=()),configuration_id=identity(component)),
                           render_id=identity('synthetic-exposure'),wav_sha256=identity('synthetic-audio'),wav=data.getvalue())


class ComponentExposureTests(unittest.TestCase):
    def test_every_actual_component_has_all_seven_contracts(self):
        layouts=ComponentRepresentationLayouts();count=0;kinds=set()
        paths=sorted((ROOT/'studios').glob('*.equipment.json'))+sorted((ROOT/'examples/performance').glob('**/*.equipment.json'))
        self.assertGreater(len(paths),10)
        for path in paths:
            studio=EquipmentStudioDefinition.load(path)
            for device in studio.devices:
                kinds.add(device.KIND)
                for component_path,component in device.component.walk():
                    with self.subTest(studio=path.name,path=component_path):
                        contract=layouts.describe(component_path,component)
                        self.assertEqual({l.family for l in contract.layouts},set(F));self.assertEqual(len(contract.layouts),7)
                        self.assertTrue(all(l.minimum.width>0 and l.minimum.height>0 for l in contract.layouts));count+=1
        self.assertGreater(count,100);self.assertGreaterEqual(len(kinds),8)
    def test_all_families_on_atomic_and_composite_components(self):
        leaf=C('unit','Actual atomic boundary',(replace(audio_in(),required=False),audio_out()))
        composite=C('unit','Actual composite',(replace(audio_in(),required=False),audio_out()),(replace(leaf,id='child'),),
                    (wire(None,'in','child','in'),wire('child','out',None,'out')))
        renderer=get_injector(EquipmentViewConfig()).inject(EquipmentViewRenderer)
        from submediant.performance_spool import SpoolingExecutor
        with patch.object(SpoolingExecutor,'render',side_effect=AssertionError('DSP')):
            for component in (leaf,composite):
                result=fixture(component);before=identity(component)
                for family in F:
                    with self.subTest(component=bool(component.children),family=family):
                        measured=family in (F.METER,F.PLOT)
                        request=Request('unit',('unit',),family,ViewSize(3000,3000),signal=SignalRef(('unit',),'out') if measured else None,
                                        plot=ComponentPlot.WAVEFORM if family is F.PLOT else None,graph_layout=GraphLayout(F.SCHEMATIC,F.FACE) if family is F.GRAPH else None)
                        drawing=renderer.render(result,(request,),Options(3840,3840));self.assertEqual(drawing.manifest['version'],2)
                        self.assertEqual(drawing.manifest['instances'][0]['family'],family.value)
                        self.assertEqual(len(drawing.manifest['layoutContracts']),1+len(component.children))
                self.assertEqual(identity(component),before)
    def test_required_detail_and_invalid_contract_matrix(self):
        args=('unit',('unit',),F.SCHEMATIC,ViewSize(600,600))
        cases=[lambda:Request('unit',('unit',),available=ViewSize(600,600)),
               lambda:Request(*args,graph_layout='invalid'),lambda:Request('unit',('unit',),F.GRAPH,ViewSize(600,600)),
               lambda:Request('unit',('unit',),F.PLOT,ViewSize(600,600)),
               lambda:Request('unit',('unit',),(F.MINIMAL,F.FACE),ViewSize(600,600)),
               lambda:GraphLayout(F.GRAPH,F.MINIMAL),lambda:ComponentDetail(('unit','child'),F.GRAPH),
               lambda:ComponentRepresentations(('unit',),()),
               lambda:Request('unit',('unit',),F.PLOT,ViewSize(600,600),plot=ComponentPlot.POLAR,signal=SignalRef(('unit',),'out'))]
        for i,case in enumerate(cases):
            with self.subTest(case=i),self.assertRaises((ValueError,TypeError)):case()
    def test_graph_overrides_are_explicit_and_validated(self):
        leaf=C('child','Observed child',(audio_in(),audio_out()))
        root=C('unit','Parent',(replace(audio_in(),required=False),audio_out()),(leaf,),(wire(None,'in','child','in'),wire('child','out',None,'out')))
        renderer=get_injector(EquipmentViewConfig()).inject(EquipmentViewRenderer);result=fixture(root)
        detail=ComponentDetail(('unit','child'),F.METER,signal=SignalRef(('unit','child'),'out'))
        request=Request('root',('unit',),F.GRAPH,ViewSize(3000,3000),graph_layout=GraphLayout(F.SCHEMATIC,F.FACE,(detail,)))
        drawing=renderer.render(result,(request,),Options(3840,3840))
        occurrences=drawing.manifest['occurrences'];self.assertEqual([o['family'] for o in occurrences],['schematic','signal-meter'])
        unknown=replace(request,graph_layout=GraphLayout(F.SCHEMATIC,F.FACE,(replace(detail,path=('unit','unknown'),signal=SignalRef(('unit','unknown'),'out')),)))
        with self.assertRaisesRegex(ValueError,'Unknown graph'):renderer.render(result,(unknown,),Options(3840,3840))
        with self.assertRaisesRegex(ValueError,'observation'):renderer.render(replace_result_signals(result,{}),(request,),Options(3840,3840))
        collapsed=Request('root',('unit',),F.MINIMAL,ViewSize(1000,1000));coverage=renderer.render(result,(collapsed,),Options()).manifest['coverage']
        self.assertEqual(coverage[1]['abstractedBy'],['unit'])
        self.assertIsNotNone(occurrences[1]['observation']);self.assertEqual(occurrences[1]['observation']['port'],'out')
    def test_plot_meaning_and_extrema_are_actual_data(self):
        renderer=get_injector(EquipmentViewConfig()).inject(EquipmentViewRenderer);result=fixture(C('unit','Signal',(audio_out(),)))
        for plot in (ComponentPlot.WAVEFORM,ComponentPlot.SPECTRUM):
            request=Request('plot',('unit',),F.PLOT,ViewSize(2000,2000),signal=SignalRef(('unit',),'out'),plot=plot)
            drawing=renderer.render(result,(request,),Options());self.assertEqual(drawing.manifest['instances'][0]['plot'],plot.value)
            self.assertIn('actual retained waveform' if plot is ComponentPlot.WAVEFORM else 'periodic Hann power per bin',drawing.svg)
        with self.assertRaisesRegex(ValueError,'at least two'):renderer.render(result,(request,),Options(stop_frame=1))
        request=replace(request,plot=ComponentPlot.POLAR,signal=None)
        with self.assertRaisesRegex(ValueError,'not applicable'):renderer.render(result,(request,),Options())
    def test_layout_provider_override_is_used_and_incomplete_profile_rejected(self):
        class Layouts(ComponentRepresentationLayouts):
            def describe(self,path,component):
                contract=super().describe(path,component)
                return replace(contract,layouts=tuple(replace(l,minimum=ViewSize(1200,300)) if l.family is F.SCHEMATIC else l for l in contract.layouts))
        class Config(EquipmentViewConfig):
            def get_layouts_class(self):return Layouts
        renderer=get_injector(Config()).inject(EquipmentViewRenderer);result=fixture(C('unit','Unit',(audio_out(),)))
        with self.assertRaisesRegex(ValueError,'readable bounds'):renderer.render(result,(Request('unit',('unit',),F.SCHEMATIC,ViewSize(600,600)),),Options())




    def test_nested_outer_override_preserves_distinct_inner_policy_and_edges(self):
        leaf=C('child','Leaf',(audio_in(),audio_out()))
        group=C('group','Nested composite',(audio_in(),audio_out()),(leaf,),(wire(None,'in','child','in'),wire('child','out',None,'out')))
        root=C('unit','Root',(replace(audio_in(),required=False),audio_out()),(group,),(wire(None,'in','group','in'),wire('group','out',None,'out')))
        request=Request('nested',('unit',),F.GRAPH,ViewSize(3800,3800),graph_layout=GraphLayout(F.SCHEMATIC,F.MINIMAL,(ComponentDetail(('unit','group'),F.FACE),)))
        renderer=get_injector(EquipmentViewConfig()).inject(EquipmentViewRenderer)
        drawing=renderer.render(fixture(root),(request,),Options(3840,3840));meta=drawing.manifest
        occurrences=[o for o in meta['occurrences'] if o['path']==['unit','group']]
        self.assertEqual({o['face']:o['family'] for o in occurrences},{'outer':'equipment-face','inner':'schematic'})
        by_id={o['id']:o for o in meta['occurrences']}
        for edge in meta['edges']:
            source,target=by_id[edge['source']],by_id[edge['target']]
            self.assertEqual(source['path'],edge['sourcePath']);self.assertEqual(target['path'],edge['targetPath'])
            self.assertIn(edge['sourcePort'],[p['id'] for p in source['ports']]);self.assertIn(edge['targetPort'],[p['id'] for p in target['ports']])
        self.assertEqual(len(meta['edges']),4)

    def test_explicit_port_subset_is_truthful_and_cannot_hide_routed_endpoint(self):
        from submediant.equipment_model import Endpoint,Connection
        from submediant.equipment_representation_model import RouteOccurrence
        source=C('unit','Diagnostic source',(audio_out(),audio_out('dry')))
        sink=C('sink','Sink',(audio_in(),audio_out()))
        result=fixture(source);result.plan.effective_studio=SimpleNamespace(devices=(ObservationEquipment(source),ObservationEquipment(sink)),routing=(Connection(Endpoint('unit','out'),Endpoint('sink','in')),))
        renderer=get_injector(EquipmentViewConfig()).inject(EquipmentViewRenderer)
        requests=(Request('source',('unit',),F.SCHEMATIC,ViewSize(800,800),ports=('out',)),Request('sink',('sink',),F.MINIMAL,ViewSize(800,800)))
        route=RouteOccurrence('source','out','sink','in');before=identity(source)
        drawing=renderer.render(result,requests,Options(),routes=(route,));first=drawing.manifest['occurrences'][0]
        self.assertEqual([p['id'] for p in first['ports']],['out']);self.assertEqual(first['omittedPorts'],[dict(id='dry',kind='audio',direction='out')])
        self.assertEqual(drawing.manifest['instances'][0]['scope'],'selected-port-boundary');self.assertEqual(identity(source),before)
        for ports in (('dry',),('unknown',)):
            with self.subTest(ports=ports),self.assertRaises(ValueError):renderer.render(result,(replace(requests[0],ports=ports),requests[1]),Options(),routes=(route,))
        for ports in ((),('out','out')):
            with self.subTest(ports=ports),self.assertRaises(ValueError):replace(requests[0],ports=ports)
        all_ports=renderer.render(result,(replace(requests[0],ports=None),),Options()).manifest['occurrences'][0]
        self.assertEqual([p['id'] for p in all_ports['ports']],['out','dry']);self.assertEqual(all_ports['omittedPorts'],[])
        reverse=renderer.render(result,(replace(requests[0],ports=('dry','out')),),Options()).manifest['occurrences'][0]
        self.assertEqual([p['id'] for p in reverse['ports']],['out','dry'])
        with self.assertRaises(ValueError):Request('bad',('unit',),F.METER,ViewSize(800,800),signal=SignalRef(('unit',),'out'),ports=('out',))


def replace_result_signals(result,signals):return SimpleNamespace(**{**vars(result),'signals':signals})
