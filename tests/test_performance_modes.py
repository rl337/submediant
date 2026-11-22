"""Automatic performance modes remain separate from authored musical controls."""
from dataclasses import replace
from pathlib import Path
import tempfile,unittest
import numpy as np
from submediant.phrase_directions import PerformanceMode,DirectionProfile,BeatClock,PhraseDirection
from submediant.bowed_performance import BowedPerformer,BowedInterpretationOptions,BowedNote,BowTechnique,Vibrato
from submediant.bowed_amplitude import BowAmplitudeShape,AmplitudePoint
from submediant.bowed_controls import SpectralColorCurve,ColorPoint,ContactDriveCurve
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_dsp import BowedStringAudio,editorial_controls
from submediant.performance_model import MusicalSong,MusicalPart,PerformanceBinding,PartAssignment,BendPoint
from submediant.component_model import InstrumentFamily
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
ROOT=Path(__file__).resolve().parents[1]


def held(**bow):return BowedNote('hold',0,48000,54,.6,'m',bow=BowTechnique(string='string-3',**bow))
def perform(notes,mode=PerformanceMode.NORMAL,phrases=(),**options):
    return BowedPerformer(BowedInterpretationOptions(performance_mode=mode,**options)).resolve(CelloDefinition('c','Cello'),notes,phrases,BeatClock(120))


class PerformanceModeTests(unittest.TestCase):
    def test_four_modes_and_non_expressive_neutral_fallbacks(self):
        self.assertEqual({m.value for m in PerformanceMode},{'non-expressive','normal','awkward','goat'})
        phrase=PhraseDirection('marked',DirectionProfile.GOAT,0,4,('part',),1,0)
        n=perform((held(),),PerformanceMode.NON_EXPRESSIVE,(phrase,),amplitude_shape=BowAmplitudeShape.shaped(),color_curve=SpectralColorCurve.constant(6),contact_curve=ContactDriveCurve.constant(2))[0]
        self.assertEqual(n.amplitude.shape,BowAmplitudeShape.flat());self.assertEqual(n.gesture.color.curve,SpectralColorCurve.constant(0));self.assertEqual(n.gesture.contact.curve,ContactDriveCurve.constant(1));self.assertEqual(n.contours,());self.assertIsNone(n.mode_contour)
    def test_non_expressive_retains_authored_curves_vibrato_and_dynamics(self):
        shape=BowAmplitudeShape((AmplitudePoint(0,.3),AmplitudePoint(1,.8)))
        note=replace(held(vibrato=Vibrato(15),amplitude=shape,color_curve=SpectralColorCurve.constant(-4),contact_curve=ContactDriveCurve.constant(.4),pressure=.7),bends=(BendPoint(0,-.1),BendPoint(12000,.2)))
        n=perform((note,),PerformanceMode.NON_EXPRESSIVE)[0]
        self.assertEqual(n.bow,note.bow);self.assertEqual(n.velocity,note.velocity);self.assertEqual(n.gesture.amplitude.shape,shape);self.assertEqual(n.gesture.contact.curve,note.bow.contact_curve)
        expected=perform((note,))[0];d=CelloDefinition('c','Cello')
        a=BowedStringAudio(d,d.strings[2]).process((n,),{},50000).outputs;b=BowedStringAudio(d,d.strings[2]).process((expected,),{},50000).outputs
        for port in a:np.testing.assert_array_equal(a[port],b[port])
    def test_modes_supply_baseline_and_zero_strength_direction_preserves_it(self):
        note=held();zero=PhraseDirection('zero',DirectionProfile.GOAT,.5,3,('part',),0,.25)
        for mode in (PerformanceMode.AWKWARD,PerformanceMode.GOAT):
            with self.subTest(mode=mode):
                a=perform((note,),mode)[0];b=perform((note,),mode,(zero,))[0];self.assertIsNotNone(a.mode_contour)
                frames=np.arange(0,48000,73)
                for x,y in zip(editorial_controls(a,frames,CelloDefinition('c','Cello')),editorial_controls(b,frames,CelloDefinition('c','Cello'))):np.testing.assert_array_equal(x,y)
    def test_local_direction_blends_smoothly_from_non_neutral_baseline(self):
        phrase=PhraseDirection('local',DirectionProfile.GOAT,1,3,('part',),1,.25)
        baseline=perform((held(),),PerformanceMode.AWKWARD)[0];actual=perform((held(),),PerformanceMode.AWKWARD,(phrase,))[0]
        frames=np.array([11999,12000,12001,24000]);d=CelloDefinition('c','Cello');a=editorial_controls(baseline,frames,d);b=editorial_controls(actual,frames,d)
        for x,y in zip(a,b):self.assertEqual(x[0],y[0]);self.assertEqual(x[1],y[1]);self.assertLess(abs(x[2]-y[2]),1e-5)
        self.assertAlmostEqual(b[0][-1],.6+.18+.06);self.assertAlmostEqual(b[1][-1],2*(.35+.65*.5))
    def test_shared_stroke_mode_clock_and_invalid_mode(self):
        a=replace(held(stroke='s'),duration_frames=12000);b=replace(held(stroke='s'),id='second',start_frame=12000,duration_frames=36000,pitch=55)
        notes=perform((a,b),PerformanceMode.GOAT)
        self.assertEqual((notes[1].mode_contour.start,notes[1].mode_contour.stop),(0,48000))
        with self.assertRaises(ValueError):BowedInterpretationOptions(performance_mode='goat')
    def test_session_mode_override_preserves_injected_calibration_and_identity(self):
        class Config(EquipmentStudioConfig):
            def get_bowed_interpretation_options(self):return replace(super().get_bowed_interpretation_options(),amplitude_shape=BowAmplitudeShape.flat())
        song=MusicalSong('Probe',48000,(MusicalPart('cello',InstrumentFamily.STRING,(held(),)),));studio=EquipmentStudioDefinition.load(ROOT/'studios/cello-room.equipment.json');binding=PerformanceBinding((PartAssignment('cello','cello'),))
        ids=[]
        for mode in (PerformanceMode.NORMAL,PerformanceMode.GOAT):
            session=EquipmentStudio(studio,Config).session(song,binding,performance_mode=mode)
            self.assertEqual(session.plan.devices[0].notes[0].amplitude.shape,BowAmplitudeShape.flat());self.assertTrue(any(t.phrase=='performance-mode' and t.profile==mode.value for t in session.plan.interpretation_trace));ids.append(session.plan.interpretation_identity)
        self.assertNotEqual(*ids)

    def test_non_normal_modes_preserve_block_partitioning_and_authored_vibrato(self):
        from submediant.audio_component import BlockOptions
        d=CelloDefinition('c','Cello');a=replace(held(stroke='shared'),duration_frames=1800);b=replace(held(stroke='shared'),id='second',start_frame=1800,duration_frames=4200,pitch=55)
        for mode in PerformanceMode:
            with self.subTest(mode=mode):
                notes=perform((a,b),mode);expected=BowedStringAudio(d,d.strings[2]).process(notes,{},6500).outputs
                for size in (1,127,2048):
                    pieces=list(BowedStringAudio(d,d.strings[2]).audio_blocks(notes,{},6500,BlockOptions(size)))
                    for port in expected:np.testing.assert_array_equal(expected[port],np.concatenate([p.outputs[port] for p in pieces]))
    def test_guitar_modes_now_use_native_velocity_and_trace(self):
        from submediant.cli import main
        song=MusicalSong.load(ROOT/'tests/fixtures/guitar-techniques.song.json');studio=EquipmentStudioDefinition.load(ROOT/'studios/cedar-room.equipment.json');binding=PerformanceBinding.load(ROOT/'examples/performance/cedar.binding.json')
        a=EquipmentStudio(studio).session(song,binding).render();b=EquipmentStudio(studio).session(song,binding,performance_mode=PerformanceMode.GOAT).render()
        self.assertNotEqual(a.wav,b.wav);self.assertTrue(any(t.phrase=='performance-mode' and t.status=='resolved' for t in b.plan.interpretation_trace))
    def test_cli_mode_selects_actual_audio_and_rejects_imported_profile(self):
        from submediant.cli import main
        hashes=[]
        with tempfile.TemporaryDirectory() as folder:
            for mode in ('normal','non-expressive'):
                out=Path(folder)/(mode+'.wav')
                self.assertEqual(main(['audio',str(ROOT/'examples/performance/bow-color-and-contact.song.json'),str(out),'--studio',str(ROOT/'studios/cello-room.equipment.json'),'--binding',str(ROOT/'examples/performance/grain-and-ember.binding.json'),'--performance-mode',mode]),0)
                hashes.append(out.read_bytes())
            self.assertNotEqual(*hashes)
            import gzip,io
            from contextlib import redirect_stderr
            imported=Path(folder)/'imported.json';imported.write_bytes(gzip.decompress((ROOT/'tests/fixtures/black-canal.sequence.json.gz').read_bytes()));error=io.StringIO()
            with redirect_stderr(error):self.assertEqual(main(['audio',str(imported),str(Path(folder)/'unsupported.wav'),'--performance-mode','goat']),2)
            self.assertIn('--performance-mode requires a note-driven musical song',error.getvalue())

    def test_partial_intensity_blends_automatic_terms_not_authored_pressure(self):
        phrase=PhraseDirection('half',DirectionProfile.GOAT,1,3,('part',),.5,.25)
        n=perform((held(),),PerformanceMode.AWKWARD,(phrase,))[0];p,c,r,v=editorial_controls(n,np.array([24000]),CelloDefinition('c','Cello'))
        self.assertAlmostEqual(p[0],.75);self.assertAlmostEqual(c[0],(-3*.675+2*.675)/2);self.assertAlmostEqual(r[0],.03);self.assertAlmostEqual(v[0],11)
