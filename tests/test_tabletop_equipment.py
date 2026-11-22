"""Tabletop poses, genuine per-string LED levels and note-driven pressure."""
from dataclasses import replace
import unittest
import numpy as np

from submediant.component_model import DisplayKind,SignalRef
from submediant.equipment_model import GuitarDefinition,EquipmentLayoutStyle
from submediant.equipment_studio import EquipmentStudio
from submediant.performance_model import Note,MusicalSong
from submediant.performance_layout import port_point,Rect,ConnectionEnd
from submediant.tabletop_layout import validate_cable,validate_poses
from submediant.rig_geometry import CaseLayers,ModulePose
from submediant.equipment_dsp import FretPressureEnvelope,StringGenerators,frequency
from test_equipment_performance import fixture


def tabletop(studio,pressure=None):
    return replace(studio,layout_style=EquipmentLayoutStyle.TABLETOP,devices=tuple(
        replace(d,show_components=False,string_leds=True,pressure_depth_cents=d.pressure_depth_cents if pressure is None else pressure) if isinstance(d,GuitarDefinition) else d for d in studio.devices))


class TabletopEquipmentTests(unittest.TestCase):
    def test_small_tilted_modules_and_actual_cable_paths(self):
        song,studio,binding=fixture();session=EquipmentStudio(tabletop(studio)).session(song,binding)
        layout=session.plan.layout;validate_poses(layout)
        self.assertTrue(any(p.angle<0 for p in layout.poses));self.assertTrue(any(p.angle>0 for p in layout.poses))
        roots=[g for g in layout.groups if len(g.path)==1]
        self.assertGreater(len({g.box.width for g in roots}),1)
        for c in layout.connections:
            if not c.scope:
                validate_cable(layout,c)
                self.assertGreater(len(c.physical_path),len(c.points))
                self.assertEqual(c.points[0],layout.connection_port(c,ConnectionEnd.SOURCE)[0])
        self.assertFalse(any(p.id.path[0]=='guitar' and len(p.id.path)>1 for p in layout.placements))
        self.assertTrue(all(root.interface_only for root in layout.visibility.hidden if root.controller==('guitar',)))
        strip_refs={p.element.signal for p in layout.placements if p.element.kind is DisplayKind.LED_STRIP}
        self.assertEqual(strip_refs,{SignalRef(('guitar','strings',f'string-{i}'),'out') for i in range(1,7)})
        self.assertTrue(next(g for g in layout.groups if g.path==('cabinet',)).dividers)
        self.assertTrue(any(layout.divider_crossings(c) for c in layout.connections if c.scope))
        cab=next(p for p in layout.poses if p.key=='cabinet')
        cable=next(c for c in layout.connections if not c.scope)
        with self.assertRaisesRegex(ValueError,'overlaps'):
            validate_cable(layout,replace(cable,physical_path=(cable.physical_path[0],(cab.box[0]+cab.box[2]/2,cab.box[1]+cab.box[3]/2),cable.physical_path[-1])))

    def test_positive_and_negative_socket_pixels_follow_pose(self):
        from PIL import Image,ImageDraw
        for angle in (-3.5,3.5):
            with self.subTest(angle=angle):
                image=Image.new('RGB',(500,300));box=(120,100,200,100);pose=ModulePose('unit',box,angle)
                layers=CaseLayers(image,{'unit':box},True);layers.angles={'unit':angle}
                layer,draw=layers.begin('unit');point=(120,150)
                draw.ellipse((point[0]-3,point[1]-3,point[0]+3,point[1]+3),fill='#ff0000');layers.end('unit')
                pixels=np.asarray(image);ys,xs=np.where((pixels[:,:,0]>150)&(pixels[:,:,1]<20))
                expected=pose.point(point)
                self.assertLess(abs(float(xs.mean())-expected[0]),1.5)
                self.assertLess(abs(float(ys.mean())-expected[1]),1.5)
                self.assertEqual(pose.port((point,'left'))[0],expected)

    def test_rendering_mode_does_not_change_any_audio_sample(self):
        song,studio,binding=fixture();song=replace(song,duration_frames=4800,parts=(replace(song.parts[0],notes=(replace(song.parts[0].notes[0],duration_frames=2400),)),))
        normal=EquipmentStudio(studio).session(song,binding).render()
        changed=EquipmentStudio(tabletop(studio)).session(song,binding).render()
        self.assertEqual(normal.wav,changed.wav)
        self.assertEqual(set(normal.signals),set(changed.signals))
        self.assertTrue(all(np.array_equal(normal.signals[k],changed.signals[k]) for k in normal.signals))

    def test_each_strip_uses_its_own_string_output(self):
        song,studio,binding=fixture();studio=tabletop(studio)
        for index,open_pitch in enumerate((40,45,50,55,59,64),1):
            with self.subTest(string=index):
                note=Note('solo',0,2400,open_pitch+5,.5,f'string-{index}')
                short=replace(song,duration_frames=4800,parts=(replace(song.parts[0],notes=(note,)),))
                session=EquipmentStudio(studio).session(short,binding);result=session.render()
                strips=[p for p in result.layout.placements if p.element.kind is DisplayKind.LED_STRIP]
                active=[p for p in strips if np.any(result.signals[p.element.signal][:1000])]
                self.assertEqual([p.element.signal.path[-1] for p in active],[f'string-{index}'])


class FretPressureTests(unittest.TestCase):
    def test_eased_contacts_open_strings_short_notes_and_slides(self):
        pressure=FretPressureEnvelope(6,840,600);note=Note('n',0,2400,60,.7,'string-4');offsets=np.arange(2400,dtype=float)
        curve=pressure.curve(note,offsets,55)
        self.assertAlmostEqual(curve[0],-.06);self.assertEqual(curve[1000],0);self.assertAlmostEqual(curve[-1],-.06)
        self.assertTrue(np.all((curve>=-.06-1e-12)&(curve<=0)))
        self.assertFalse(np.any(pressure.curve(replace(note,pitch=55),offsets,55)))
        self.assertEqual(pressure.curve(replace(note,slide_from='source'),offsets,55)[0],0)
        self.assertEqual(pressure.curve(note,offsets,55,True)[-1],0)
        self.assertEqual(pressure.curve(replace(note,finger_lift=False),offsets,55)[-1],0)
        short=replace(note,duration_frames=40)
        self.assertGreaterEqual(pressure.curve(short,np.arange(40,dtype=float),55).min(),-.06-1e-12)

    def test_real_generator_combines_score_bends_with_pressure(self):
        from submediant.performance_model import BendPoint
        d=GuitarDefinition('g','Guitar',brightness=0,octave_up_level=0,sub_octave_level=0,fourth_harmonic_level=0,pressure_depth_cents=6)
        note=Note('n',0,4800,60,.6,'string-4',bends=(BendPoint(2400,1),))
        generator=StringGenerators(d);actual=generator.render((note,),4800);offsets=np.arange(4800,dtype=float)
        bends=np.interp(offsets,[0,2400],[0,1]);pitches=60+bends+generator.pressure.curve(note,offsets,55)
        phases=2*np.pi*np.concatenate(([0.],np.cumsum(frequency(pitches)[:-1])))/24000
        envelope=d.level.as_dsp_float()*.6*np.minimum(1,(offsets+1)/100)*np.exp(-offsets/(24000*d.decay_seconds.as_dsp_float()))
        self.assertTrue(np.allclose(actual,np.sin(phases)*envelope,atol=1e-12,rtol=1e-12))
        self.assertEqual(note.bends,(BendPoint(2400,1),))
        open_note=replace(note,pitch=55,bends=())
        self.assertTrue(np.array_equal(StringGenerators(d).render((open_note,),4800),StringGenerators(replace(d,pressure_depth_cents=0)).render((open_note,),4800)))

    def test_short_slide_integrates_from_previous_effective_pitch(self):
        d=GuitarDefinition('g','Guitar',brightness=0,octave_up_level=0,sub_octave_level=0,fourth_harmonic_level=0,pressure_depth_cents=6)
        source=Note('a',0,2400,60,.7,'string-4');target=Note('b',2400,40,62,.7,'string-4',slide_from='a')
        generator=StringGenerators(d);actual=generator.render((source,target),2440)
        offsets=np.arange(2400,dtype=float);p=60+generator.pressure.curve(source,offsets,55,True);hz=frequency(p)
        end_phase=2*np.pi*hz.sum()/24000
        terminal=d.level.as_dsp_float()*.7*np.exp(-2399/(24000*d.decay_seconds.as_dsp_float()))
        target_p=62+generator.pressure.curve(target,np.arange(40,dtype=float),55)
        target_p[:]=np.linspace(p[-1],target_p[-1],40)
        self.assertEqual(target_p[0],p[-1])
        phases=end_phase+2*np.pi*np.concatenate(([0.],np.cumsum(frequency(target_p)[:-1])))/24000
        expected=np.sin(phases)*terminal*np.exp(-np.arange(40)/(24000*d.decay_seconds.as_dsp_float()))
        self.assertTrue(np.allclose(actual[2400:],expected,atol=1e-12,rtol=1e-12))
