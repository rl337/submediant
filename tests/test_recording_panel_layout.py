"""Compact microphone interfaces and horizontally ordered stereo console strips."""
from dataclasses import replace
from pathlib import Path
import unittest
import numpy as np
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.component_model import DisplayKind,SignalRef,PortKind
from submediant.panel_visibility import VisibilityPlan
from submediant.room_capture import RoomScene,RoomCaptureConfig
from test_recording_stereo import recording_definition,recording_session

ROOT=Path(__file__).resolve().parents[1]


class RecordingPanelLayoutTests(unittest.TestCase):
    def test_direct_and_geometric_microphones_have_one_visible_output_and_plain_arrivals(self):
        direct=EquipmentStudioDefinition.load(ROOT/'studios/session-ensemble.equipment.json')
        geometric=RoomCaptureConfig().compile(direct,RoomScene.load(ROOT/'studios/rooms/rickshaw-stop.room.json'))
        for studio in (direct,geometric):
            with self.subTest(profile=type(studio).__name__):
                session=EquipmentStudio(studio).session(MusicalSong.load(ROOT/'examples/performance/session-ensemble.song.json'),PerformanceBinding.load(ROOT/'examples/performance/session-ensemble.binding.json'))
                layout=session.plan.layout
                for mic in (d for d in studio.devices if d.KIND in ('microphone','room-microphone')):
                    placements=[p for p in layout.placements if p.id.path[0]==mic.id]
                    signals=[p.element.signal for p in placements if p.element.signal]
                    self.assertEqual(signals,[SignalRef((mic.id,),'out')])
                    arrivals=[p.element for p in placements if p.element.id.startswith('arrival-')]
                    self.assertEqual(len(arrivals),len(mic.arrivals))
                    for element,arrival in zip(arrivals,mic.arrivals):
                        self.assertIs(element.kind,DisplayKind.SETTING);self.assertIsNone(element.numeric)
                        self.assertEqual(element.label,arrival.source.device+'.'+arrival.source.port)
                        if mic.KIND=='room-microphone':self.assertIn(str(len(arrival.paths)-1)+' reflections',element.value)
                    self.assertTrue(any(h.controller==(mic.id,) for h in layout.visibility.hidden))
                    dotted=[c for c in layout.connections if c.kind is PortKind.ACOUSTIC and c.target.path==(mic.id,)]
                    self.assertEqual(len(dotted),len(mic.arrivals))

    def test_console_input_strips_form_one_horizontal_row(self):
        session=recording_session();layout=session.plan.layout
        channels=next(d for d in session.plan.effective_studio.devices if d.id=='mix').channels
        groups=[next(g for g in layout.groups if g.path==('mix',c.id)) for c in channels]
        self.assertEqual(len({g.box.y for g in groups}),1)
        self.assertEqual([g.box.x for g in groups],sorted(g.box.x for g in groups))
        self.assertTrue(all(a.box.right<b.box.x for a,b in zip(groups,groups[1:])))
        for channel in channels:
            signals={ref for p in layout.placements if p.id.path==('mix',channel.id) for ref in p.element.signal_refs}
            self.assertEqual(signals,{SignalRef(('mix',channel.id),'left'),SignalRef(('mix',channel.id),'right')})

    def test_view_projection_does_not_change_any_audio_observation(self):
        # Restore the full implementation surface for an independent view of
        # exactly the same DSP tree. The factory continues to use the same paths.
        from unittest.mock import patch
        from submediant.microphone_model import MicrophoneDefinition
        from submediant.room_capture_model import RoomMicrophoneDefinition
        from test_room_capture import scene
        direct=recording_definition()
        geometric=RoomCaptureConfig().compile(direct,scene(.3))
        for definition,kind in ((direct,MicrophoneDefinition),(geometric,RoomMicrophoneDefinition)):
            with self.subTest(kind=kind.__name__):
                actual=recording_session(definition).render();original=kind.component.fget
                def expanded(mic):
                    component=original(mic)
                    return replace(component,exposed_interface_only=False,arrangement=None)
                with patch.object(kind,'component',property(expanded)):
                    detailed=recording_session(definition).render()
                self.assertEqual(actual.wav,detailed.wav)
                self.assertEqual(actual.render_id,detailed.render_id)
                self.assertNotEqual(actual.layout.diagram_identity,detailed.layout.diagram_identity)
                self.assertEqual(set(actual.signals),set(detailed.signals))
                for ref in actual.signals:np.testing.assert_array_equal(actual.signals[ref],detailed.signals[ref])

    def test_many_arrivals_and_long_names_fit_without_omission(self):
        from types import SimpleNamespace
        from submediant import MicrophoneDefinition,MicrophoneArrival
        from submediant.equipment_model import Endpoint,EquipmentLayoutStyle
        from submediant.skin_model import ATOMCORE
        session=recording_session()
        for count in (1,24):
            with self.subTest(count=count):
                arrivals=tuple(MicrophoneArrival('arrival'+str(i),Endpoint('s'*61+f'{i:03}', 'p'*64),.5,30) for i in range(count))
                mic=MicrophoneDefinition('mic','Many sources',arrivals=arrivals)
                # Geometry-only fixture: no pretend executable audio graph.
                view=SimpleNamespace(devices=(mic,),skin=ATOMCORE,tabletop_width=1100,connections=(),
                    layout_style=EquipmentLayoutStyle.TABLETOP,topological_order=lambda:('mic',))
                layout=session.layout.build(view)
                elements=[p.element for p in layout.placements]
                self.assertEqual(sum(e.signal is not None for e in elements),1)
                self.assertEqual(sum(e.id.startswith('arrival-') for e in elements),count)
                self.assertLessEqual(layout.height,3840)

    def test_oversized_console_fails_instead_of_shrinking_or_wrapping(self):
        from submediant import StereoMixerChannel
        from submediant.equipment_model import Connection,Endpoint
        definition=recording_definition()
        console=next(d for d in definition.devices if d.id=='mix')
        channels=tuple(StereoMixerChannel('channel'+str(i),'Channel '+str(i)) for i in range(12))
        oversized=replace(definition,devices=tuple(replace(d,channels=channels) if d is console else d for d in definition.devices),
            connections=tuple(Connection(Endpoint('mic-'+('a' if i%2==0 else 'b'),'out'),Endpoint('mix',c.id)) for i,c in enumerate(channels)))
        with self.assertRaisesRegex(ValueError,'canvas|Panel arrangement|rectangle'):
            recording_session(oversized)
