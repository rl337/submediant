"""Native Luthier2 mechanical, injection, equipment and capture checks."""
from dataclasses import replace
from pathlib import Path
import unittest

import numpy as np
from pyiv import get_injector

from submediant import (EquipmentStudioDefinition, MusicalPart, MusicalSong, Note,
                         PerformanceBinding)
from submediant.audio_component import BlockOptions
from submediant.bowed_dsp import ContactNoiseFactory
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import BowedNote, BowTechnique
from submediant.component_model import InstrumentFamily, RATE
from submediant.equipment_dsp import CedarFactory
from submediant.equipment_model import SixStringCedarElectricDefinition
from submediant.equipment_studio import EquipmentStudioConfig
from submediant.guitar_candidate import GuitarCandidateFactory, GuitarPhysicsModel
from submediant.instrument_candidate import CandidateConfig
from submediant.luthier_bridge import BridgeAssembler, BridgeSolver, BridgeString, Soundboard
from submediant.luthier_contact import ContactResolution, HammerContact
from submediant.luthier_design import FamilyDesigner
from submediant.luthier_geometry_body import CoupledBodyGeometry
from submediant.sonic_model import SonicModel, SonicNote
from submediant.struck_bar_response import EffectiveMode, StruckBarResponse
from submediant.luthier_equipment import (FamilyEquipmentConfig, RibbonLoad, PerformanceRoom,
                                          PerformanceRoomConfig, RosinContact, SurfaceState)
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_strings import GuitarAssembly, InstrumentCondition
from submediant.performance_model import PartAssignment
from submediant.piano_equipment import PianoFactory
from submediant.piano_hammer import PianoHammer
from submediant.room_acoustics import RoomAcoustics
from test_bowed_dsp import performed, blocks
from test_room_capture import scene
from test_recording_stereo import recording_definition


def equipment(config=FamilyEquipmentConfig):
    root = Path(__file__).resolve().parents[1]
    studio = EquipmentStudioDefinition.load(root/'studios/grand-piano.equipment.json')
    song = MusicalSong('Probe',7200,(MusicalPart('part',InstrumentFamily.STRING,()),))
    binding = PerformanceBinding((PartAssignment('part','piano'),))
    return get_injector(config(song,studio,binding)), studio.devices[0]


class FamilyTests(unittest.TestCase):
    def test_solver_changes_candidate_audio_and_identity(self):
        class DisconnectedBridge(BridgeSolver):
            implementation_id = 'test.no-bridge-drive'

            def compile(self, system):
                step = super().compile(system)
                return replace(step, drive=np.zeros_like(step.drive))

        class Disconnected(FamilyCandidateConfig):
            def get_bridge_solver_class(self):
                return DisconnectedBridge

        class SilentBridge(FamilyCandidateConfig):
            def get_guitar_assembly(self):
                return GuitarAssembly(bridge_gain=0.)

        def render(config):
            factory = get_injector(config()).inject(GuitarCandidateFactory)
            model = GuitarPhysicsModel()
            note = Note('pluck',0,500,45,.5,'string-2')
            audio = factory.create(model).process((note,),{},3200).outputs['out']
            return factory.implementation_identity(model), audio

        normal, full = render(FamilyCandidateConfig)
        changed, dry = render(Disconnected)
        self.assertNotEqual(normal, changed)
        self.assertGreater(np.linalg.norm(full-dry), 0.)
        np.testing.assert_array_equal(dry, render(SilentBridge)[1])
        np.testing.assert_array_equal(full, render(FamilyCandidateConfig)[1])

    def test_board_forces_and_reduction(self):
        inj = get_injector(FamilyCandidateConfig())
        maker = inj.inject(BridgeAssembler)
        solver = inj.inject(BridgeSolver)
        board = Soundboard()
        strings = (BridgeString(220,.1,axial_hz=2300),BridgeString(330,.8,angle_rad=.3))
        full = maker.assemble(board,strings)
        transfer = full.mobility(220.)
        np.testing.assert_allclose(transfer.T,transfer,atol=1e-12)
        self.assertGreater(abs(transfer[0,3]),1e-9)
        for change in (dict(rib_height_m=0.),dict(cavity_m3=.02),dict(pins=3),
                       dict(plate=replace(board.plate,thickness_m=.004))):
            other = maker.assemble(replace(board,**change),strings)
            self.assertGreater(np.linalg.norm(transfer-other.mobility(220.)),1e-8)
        for system in (full,solver.preview(full,(220.,330.),5)):
            step = solver.compile(system)
            state = step.advance(np.zeros(len(step.transition)),[1.,0.,0.,0.])
            initial = system.energy(state)
            for _ in range(300):
                state = step.advance(state,np.zeros(4))
            self.assertLess(system.energy(state),initial)
            self.assertFalse(system.mass.flags.writeable)
        with self.assertRaises(ValueError):
            replace(board,pins=1)

    def test_candidate_and_condition(self):
        class Aged(FamilyCandidateConfig):
            def get_guitar_assembly(self):
                return GuitarAssembly(condition=InstrumentCondition(loss=.6,structure=.5,
                                      tuning=.5,noise=.5,exciter=.3),preview_modes=8)

        model = GuitarPhysicsModel()
        notes = (Note('a',0,500,45,.5,'string-1'),Note('b',0,500,45,.5,'string-2'))
        outputs = []
        for config in (CandidateConfig(),FamilyCandidateConfig(),Aged(),Aged()):
            factory = get_injector(config).inject(GuitarCandidateFactory)
            bank = factory.create(model)
            state = bank.block_state(notes,3200)
            try:
                if 'bridge' in state:
                    self.assertNotEqual(state['entries'][0][1],state['entries'][1][1])
                    self.assertGreater(np.max(abs(state['bridge'])),0.)
                outputs.append(bank.window(state,0,3200).outputs['out'])
            finally:
                bank.release_block_state(state)
        self.assertFalse(np.array_equal(outputs[0],outputs[1]))
        self.assertFalse(np.array_equal(outputs[1],outputs[2]))
        np.testing.assert_array_equal(outputs[2],outputs[3])
        def retuned(pitch):
            pair = (notes[0],Note('c',550,200,pitch,.4,'string-1'))
            state = bank.block_state(pair,3400)
            try:
                return state['bridge'].copy()
            finally:
                bank.release_block_state(state)
        left,right = retuned(47),retuned(52)
        np.testing.assert_array_equal(left[:,:550],right[:,:550])
        self.assertFalse(np.array_equal(left[:,550:],right[:,550:]))

    def test_equipment_paths(self):
        inj,piano = equipment()
        native,_ = equipment(EquipmentStudioConfig)
        before = native.inject(PianoFactory)
        after = inj.inject(PianoFactory)
        self.assertNotEqual(before.implementation_identity(),after.implementation_identity())
        note = Note('probe',0,600,60,.4,'key-60')
        def drive(factory):
            device = factory.create(piano)
            return device._physical_bridge(note,np.arange(1024)/RATE,None,False)
        self.assertGreater(np.linalg.norm(drive(before)-drive(after)),0.)
        definition = SixStringCedarElectricDefinition('g','Cedar')
        cedar = inj.inject(CedarFactory).create(definition)
        notes = (Note('plucked',0,600,45,.4,'string-1'),)
        frames = definition.tail_frames+600
        whole = cedar.process(notes,{},frames).outputs
        split = list(cedar.audio_blocks(notes,{},frames,BlockOptions(701)))
        for name,values in whole.items():
            np.testing.assert_array_equal(values,np.concatenate([b.outputs[name] for b in split]))
        np.testing.assert_allclose(whole['out'],whole['dry']+whole['sympathetic'],atol=1e-12)

    def test_contact_resolution_and_replay(self):
        class SlowerClock(FamilyEquipmentConfig):
            def get_contact_resolution(self):
                return ContactResolution(factor=2)

        hammer = PianoHammer()
        standard = equipment()[0].inject(HammerContact)
        custom = equipment(SlowerClock)[0].inject(HammerContact)
        force = standard.force(hammer,330.,.8)
        self.assertGreater(force.sum(),0.)
        self.assertFalse(np.array_equal(force,custom.force(hammer,330.,.8)))
        self.assertNotEqual(standard.implementation_identity(),custom.implementation_identity())
        np.testing.assert_array_equal(force,standard.force(hammer,330.,.8))
        with self.assertRaisesRegex(ValueError,'Reflected strikes'):
            standard.force(hammer,330.,.8,reflected_strike=object())
        with self.assertRaisesRegex(ValueError,'Unsupported contact rate'):
            ContactResolution(factor=3)

    def test_local_filter_and_impulse(self):
        hammer = PianoHammer()
        for factor in (2,4,8,16):
            a,b = [HammerContact(ContactResolution(factor,flag)).force(hammer,330.,.8)
                   for flag in (False,True)]
            self.assertAlmostEqual(a.sum(),b.sum(),places=9)
            self.assertEqual(len(b),len(a)+16)

    def test_shared_supports_thermal_memory_and_blocks(self):
        inj,_ = equipment()
        load = inj.inject(RibbonLoad)
        self.assertEqual(list(load.distribute(1.,[0.,.01],[1000.,1000.])),[1.,0.])
        np.testing.assert_allclose(load.distribute(3.,[0.,0.],[1000.,2000.]),[1.,2.])
        contact = inj.inject(RosinContact)
        state = SurfaceState((),None,np.zeros((2,2)))
        for _ in range(1000):
            contact.advance(state,.8,.4)
        hot = state.temperature
        self.assertGreater(hot,0)
        for _ in range(1000):
            contact.advance(state,0.,0.)
        self.assertLess(state.temperature,hot)
        d = CelloDefinition('c','Cello')
        notes = performed((BowedNote('a',0,2100,50,.5,'m',bow=BowTechnique(string='string-2')),))
        source = inj.inject(ContactNoiseFactory).create(d,d.strings[1])
        a = blocks(source,notes,2400,2400)['out']
        self.assertGreater(np.linalg.norm(a),0.)
        np.testing.assert_array_equal(a,blocks(source,notes,2400,127)['out'])

    def test_performance_room_uses_existing_capture(self):
        selector = get_injector(PerformanceRoomConfig()).inject(PerformanceRoom)
        dry = RoomAcoustics(((.6,.6,.6),)*6,(.1,)*6,0.,(0.,)*3,.1,.05)
        live = replace(dry,surface_bands=((.15,.1,.12),)*6)
        original = replace(scene(),acoustics=dry)
        notes = (Note('a',0,500,40,.4,'string-1'),Note('b',RATE,500,45,.4,'string-2'))
        self.assertEqual(selector.resolve(original,notes,live).acoustics,live)
        recorded = selector.compile(recording_definition(),original,notes,live)
        self.assertTrue(any(d.id=='mic-a' for d in recorded.devices))
        self.assertEqual(original.acoustics,dry)

    def test_native_family_inputs_and_provenance(self):
        designer = get_injector(FamilyCandidateConfig()).inject(FamilyDesigner)
        _,piano = equipment()
        scale = piano.profile.action.string_scale
        keys = (40,60,90)
        full = designer.piano(scale,keys,Soundboard())
        preview = designer.piano(scale,keys,Soundboard(),preview_modes=5)
        self.assertEqual(full.omitted_axial,(90,))
        self.assertEqual(len(preview.mode_hz),5)
        self.assertNotEqual(full.inputs_sha256,preview.inputs_sha256)
        strings = (BridgeString(196,.2),BridgeString(294,.8))
        body = CoupledBodyGeometry()
        vented = designer.bowed(body,strings)
        sealed = designer.bowed(replace(body,air_coupled=False),strings)
        self.assertEqual(len(vented.mode_hz),len(sealed.mode_hz)+1)
        self.assertNotEqual(vented.system.mobility(196.)[-1,0],sealed.system.mobility(196.)[-1,0])
        response = StruckBarResponse((EffectiveMode(440.,.4,.6),EffectiveMode(1760.,.1,.4)),
                                     .0001,'synthetic')
        bar = SonicModel('test',(SonicNote(69,response),),'0'*64,'synthetic')
        self.assertIs(designer.bars(bar,InstrumentCondition()),bar)
        reduced = designer.bars(bar,InstrumentCondition(loss=.6),preview_modes=1)
        self.assertIn(bar.identity,reduced.qualification)
        self.assertEqual(reduced.request_sha256,bar.request_sha256)
        self.assertEqual(SonicModel.parse(reduced.to_json()),reduced)
        self.assertEqual(len(reduced.notes[0].response.modes),1)
        self.assertLess(reduced.notes[0].response.modes[0].t60_seconds,.6)

    def test_modeler_and_candidate_share_implementation_identity(self):
        from submediant.luthier_family_modeler import FamilyModelerConfig
        from submediant.instrument_candidate import CandidateFactory
        from submediant.guitar_modeling import GuitarModelingAdapter
        fit = get_injector(FamilyModelerConfig())
        playback = get_injector(FamilyCandidateConfig())
        adapter = fit.inject(GuitarModelingAdapter)
        self.assertIs(adapter.factory,fit.inject(GuitarCandidateFactory))
        model = GuitarPhysicsModel()
        self.assertEqual(fit.inject(CandidateFactory).runtime_identity(model),
                         playback.inject(CandidateFactory).runtime_identity(model))
