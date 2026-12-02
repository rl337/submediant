"""Intentional selection and read-only rendering of retained equipment."""
from submediant.equipment_representation_model import GraphLayout,ComponentPlot
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from submediant.equipment_representation_model import (RepresentationFamily as F,ViewSize,EquipmentViewRequest as Request,EquipmentViewOptions as Options,RouteOccurrence)
from submediant.equipment_representation import EquipmentViewConfig,EquipmentViewRenderer
from submediant.component_model import SignalRef,identity
from submediant.source_takes import SourceTakePackage
from test_production_packages import inputs
from pyiv import get_injector


class EquipmentRepresentationTests(unittest.TestCase):
    def test_family_matrix_selection_and_reuse(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);package=SourceTakePackage(root/'take');package.initialize('take',**inputs(root));manifest=package.build()
            renderer=get_injector(EquipmentViewConfig()).inject(EquipmentViewRenderer)
            with package.open_view() as result:
                before=(result.render_id,result.wav_sha256,identity(result.plan.effective_studio))
                cases=[('a',F.SCHEMATIC,None,None),('a',F.MINIMAL,None,None),
                       (('mic-a','capsule'),F.NUMERIC,'low_cut',None),('mix',F.METER,None,SignalRef(('mix',),'left')),
                       ('mic-a',F.PLOT,None,None),('mic-a',F.FACE,None,None),('mic-a',F.GRAPH,None,None)]
                from submediant.performance_execution import PerformanceRenderer
                from submediant.performance_spool import SpoolingExecutor
                with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('synthesis')),patch.object(SpoolingExecutor,'render',side_effect=AssertionError('DSP')):
                    for device,family,setting,signal in cases:
                        with self.subTest(family=family):
                            request=Request('view',device if isinstance(device,tuple) else (device,),family,ViewSize(3800,3700),setting,signal,plot=ComponentPlot.POLAR if family is F.PLOT else None,graph_layout=GraphLayout(F.MINIMAL,F.MINIMAL) if family is F.GRAPH else None)
                            rendered=renderer.render(result,(request,),Options(3840,3840))
                            ET.fromstring(rendered.svg)
                            self.assertEqual(rendered.manifest['instances'][0]['family'],family.value)
                            self.assertEqual(rendered.manifest['renderId'],result.render_id)
                            self.assert_text_inside_cards(rendered,renderer)
                            self.assertEqual(before,(result.render_id,result.wav_sha256,identity(result.plan.effective_studio)))
                # Actual graph routes avoid every card, including inner boundary
                # occurrences, and show fan-in/out without coordinate-made junctions.
                graph=Request('console',('mix',),F.GRAPH,ViewSize(3800,3800),graph_layout=GraphLayout(F.MINIMAL,F.MINIMAL))
                drawing=renderer.render(result,(graph,),Options(3840,3840))
                meta=drawing.manifest;xml=ET.fromstring(drawing.svg)
                self.assertTrue(any(o['face']=='inner' for o in meta['occurrences']))
                self.assertTrue(any(n.attrib.get('data-crossing')=='unconnected' for n in xml.iter()))
                self.assertTrue(all(e['state']=='shown' for e in meta['topologyCoverage'] if e['scope']==['mix']))
                for line in xml.iter('{http://www.w3.org/2000/svg}polyline'):
                    if line.attrib.get('data-route')!='actual':continue
                    points=[tuple(map(float,p.split(','))) for p in line.attrib['points'].split()]
                    for a,b in zip(points,points[1:]):
                        self.assertTrue(a[0]==b[0] or a[1]==b[1])
                        for occurrence in meta['occurrences']:
                            box=occurrence['bounds'];x,y,w,h=(box[k] for k in ('x','y','width','height'))
                            crosses=(a[1]==b[1] and y<a[1]<y+h and min(a[0],b[0])<x+w and max(a[0],b[0])>x) or (a[0]==b[0] and x<a[0]<x+w and min(a[1],b[1])<y+h and max(a[1],b[1])>y)
                            self.assertFalse(crosses,(a,b,box))
                # Long names are measured rather than truncated or scaled.
                studio=result.plan.effective_studio
                long=replace(studio.devices[0],label='Guitar with a deliberately long equipment name')
                enlarged=replace(result,plan=replace(result.plan,effective_studio=replace(studio,devices=(long,*studio.devices[1:]))))
                request=Request('long',('a',),F.SCHEMATIC,ViewSize(3000,600))
                long_view=renderer.render(enlarged,(request,),Options(3000,1000))
                self.assertIn(long.label,long_view.svg)
                self.assertGreater(long_view.manifest['instances'][0]['minimum']['width'],renderer.render(result,(request,),Options(3000,1000)).manifest['instances'][0]['minimum']['width'])
                # Repeated instances require explicit occurrence mapping for routed rig edges.
                reqs=(Request('first',('a',),F.SCHEMATIC,ViewSize(600,600)),Request('second',('a',),F.MINIMAL,ViewSize(600,600)))
                rendered=renderer.render(result,reqs,Options())
                self.assertEqual([i['path'] for i in rendered.manifest['instances']],[['a'],['a']])
                self.assertEqual(len({i['id'] for i in rendered.manifest['instances']}),2)
                # A semantic connection is drawn between the specified copies only.
                selected=(*reqs,Request('mic',('mic-a',),F.SCHEMATIC,ViewSize(600,600)))
                explicit=renderer.render(result,selected,Options(1920,1800),routes=(RouteOccurrence('second','out','mic','a'),))
                self.assertEqual(explicit.manifest['edges'][0]['source'],'second')
                with self.assertRaisesRegex(ValueError,'executed graph'):
                    renderer.render(result,selected,Options(1920,1800),routes=(RouteOccurrence('first','out','mic','out'),))
                with self.assertRaisesRegex(ValueError,'instance'):
                    renderer.render(result,reqs,Options(max_instances=1))
                with self.assertRaisesRegex(ValueError,'edge limit'):
                    renderer.render(result,selected,Options(max_edges=1),routes=(RouteOccurrence('first','out','mic','a'),RouteOccurrence('second','out','mic','a')))

                failures=[('missing numeric',Request('v',('a',),F.NUMERIC,ViewSize(600,600)),Options(),'numeric setting'),
                    ('wrong plot',Request('v',('a',),F.PLOT,ViewSize(600,600),plot=ComponentPlot.POLAR),Options(),'not applicable'),
                    ('small',Request('v',('a',),F.SCHEMATIC,ViewSize(10,10)),Options(),'readable bounds'),
                    ('unknown',Request('v',('unknown',),F.SCHEMATIC,ViewSize(600,600)),Options(),'Unknown component'),
                    ('missing observation',Request('v',('a',),F.METER,ViewSize(600,600),signal=SignalRef(('a',),'not-retained')),Options(),'observation'),
                    ('window',Request('v',('mix',),F.METER,ViewSize(600,600),signal=SignalRef(('mix',),'left')),Options(stop_frame=48000),'window'),
                    ('canvas',reqs[0],Options(100,100),'canvas')]
                for name,request,options,message in failures:
                    with self.subTest(case=name),self.assertRaisesRegex(ValueError,message):renderer.render(result,(request,),options)
                with self.assertRaisesRegex(ValueError,'explicit representation'):
                    Request('fallback',('a',),(F.PLOT,F.SCHEMATIC),ViewSize(600,600))
                leaf=Request('leaf',('mic-a','capsule'),F.GRAPH,ViewSize(600,600),graph_layout=GraphLayout(F.MINIMAL,F.MINIMAL))
                self.assertEqual(renderer.render(result,(leaf,),Options()).manifest['instances'][0]['scope'],'atomic-boundary')
            with self.assertRaises(ValueError):renderer.render(result,(Request('closed',('mix',),F.METER,ViewSize(600,600),signal=SignalRef(('mix',),'left')),),Options())
            self.assertEqual(package.build(),manifest)

    def assert_text_inside_cards(self,rendered,renderer):
        root=ET.fromstring(rendered.svg);font=renderer.typography.load()
        for occurrence in rendered.manifest['occurrences']:
            group=next(g for g in root.iter() if g.attrib.get('id')=='instance-'+occurrence['id'])
            box=occurrence['bounds'];left,top,width,height=(box[k] for k in ('x','y','width','height'))
            for text in group.iter('{http://www.w3.org/2000/svg}text'):
                x,y=float(text.attrib['x']),float(text.attrib['y']);a,b,c,d=font.getbbox(text.text or '',anchor='ls')
                self.assertTrue(left<=x+a<=x+c<=left+width,(text.text,box))
                self.assertTrue(top<=y+b<=y+d<=top+height,(text.text,box))

    def test_nested_boundaries_generic_ports_and_declared_control_kinds(self):
        # Synthetic topology fixture: no measured-signal claims, no DSP required.
        from types import SimpleNamespace
        import io,wave
        from submediant.component_model import (ComponentDefinition as C,ComponentPanel,DisplayElement,DisplayKind,
            NumericDisplay,NumericControlKind as K,Port,PortKind,Direction,audio_in,audio_out)
        from submediant.equipment_model import MixerDefinition,EquipmentStudioDefinition,Endpoint,Connection,SixStringSimpleElectricDefinition,wire
        from submediant.equipment_parameters import GAIN
        controls=ComponentPanel('Controls',tuple(DisplayElement(name,name,DisplayKind.SETTING,value='1.00',
            numeric=NumericDisplay(GAIN.bind(1),kind)) for name,kind in (('fixed',K.READOUT),('gain',K.KNOB),('level',K.SLIDER))))
        leaf=C('many','Four optional inputs',(*tuple(Port('in'+str(i),PortKind.AUDIO,Direction.INPUT,required=False) for i in range(4)),audio_out()))
        middle=C('group','Nested group',(audio_in(),audio_out()),(leaf,),
            (wire(None,'in','many','in0'),wire('many','out',None,'out')))
        class Device(MixerDefinition):
            @property
            def component(self):
                return C(self.id,self.label,(Port('in',PortKind.AUDIO,Direction.INPUT,required=False),audio_out()),
                    (middle,),(wire(None,'in','group','in'),wire('group','out',None,'out')),controls)
        studio=EquipmentStudioDefinition('geometry',(SixStringSimpleElectricDefinition('source','Geometry source',show_components=False),Device('device','Synthetic geometry')),(Connection(Endpoint('source','out'),Endpoint('device','in')),),Endpoint('device','out'))
        stream=io.BytesIO()
        with wave.open(stream,'wb') as wav:wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(24000);wav.writeframes(bytes(2000))
        result=SimpleNamespace(signals={},plan=SimpleNamespace(effective_studio=studio,configuration_id=identity(studio)),
            render_id=identity('synthetic-topology'),wav_sha256=identity('synthetic-wav'),wav=stream.getvalue())
        renderer=get_injector(EquipmentViewConfig()).inject(EquipmentViewRenderer)
        for family in (F.GRAPH,F.FACE):
            with self.subTest(family=family):
                rendered=renderer.render(result,(Request('test',('device',),family,ViewSize(3800,3800),plot=ComponentPlot.POLAR if family is F.PLOT else None,graph_layout=GraphLayout(F.MINIMAL,F.MINIMAL) if family is F.GRAPH else None),),Options(3840,3840))
                self.assert_text_inside_cards(rendered,renderer)
                xml=ET.fromstring(rendered.svg)
                if family is F.FACE:
                    self.assertEqual({n.attrib.get('data-control') for n in xml.iter() if 'data-control' in n.attrib},{'knob','slider'})
                    self.assertEqual({n.attrib['data-setting'] for n in xml.iter() if 'data-control' in n.attrib},{'gain','level'})
                else:
                    occurrences=rendered.manifest['occurrences']
                    self.assertEqual({o['face'] for o in occurrences if o['path']==['device','group']},{'inner','outer'})

    def test_config_override_is_used(self):
        from submediant.schematic_symbols import SchematicSymbols
        class Symbols(SchematicSymbols):pass
        class Config(EquipmentViewConfig):
            def get_symbols_class(self):return Symbols
        self.assertIsInstance(get_injector(Config()).inject(EquipmentViewRenderer).symbols,Symbols)
