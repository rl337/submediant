"""CORE08 and CORE09. Measure each parameter edit through a fresh EquipmentStudio."""
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import os
import platform
import time

import numpy as np

from .bowed_equipment import CelloDefinition
from .bowed_performance import BowedNote, BowTechnique
from .component_model import InstrumentFamily, RATE, identity, require
from .equipment_model import (Connection, Endpoint, EquipmentStudioDefinition,
                              MixerDefinition, SixStringCedarElectricDefinition)
from .equipment_studio import EquipmentStudio
from .instrument_timbre import InstrumentTimbreAnalyzer, TimbreAnalysisConfig
from .luthier_bridge import Soundboard
from .luthier_equipment import FamilyEquipmentConfig
from .luthier_strings import GuitarAssembly
from .performance_model import MusicalPart, MusicalSong, Note, PartAssignment, PerformanceBinding

PROTOCOL = dict(id='CORE08-09-v1', rate=RATE, repetitions=3, limit_ns=2_000_000_000,
                max_signal_error=.05, max_edit_error=.25, note_frames=4800, velocity=.45,
                hypothesis='Fewer modes preserve the construction edit within two seconds.',
                rule='Every fresh session meets the limit with lower state count, changed PCM, '
                     'matched gestures and support. Require both signal and edit accuracy.')


@dataclass(frozen=True)
class BudgetEdit:
    study: str
    parameter: str
    values: tuple[float, float]
    full_count: int


EDITS = (BudgetEdit('CORE08','rib_height_m',(.007,.012),19),
         BudgetEdit('CORE09','third_mode_hz',(220.,232.),7))


class PlaybackClock:
    def now(self):
        return time.perf_counter_ns()


class BudgetStudio:
    """Bind immutable assembly parameters at the session boundary."""
    def session(self, edit: BudgetEdit, value: float, count: int):
        duration, velocity = PROTOCOL['note_frames'], PROTOCOL['velocity']
        if edit.study == 'CORE08':
            instrument = SixStringCedarElectricDefinition('source','Cedar')
            note = Note('pulse',0,duration,45,velocity,'string-1')
            assembly = GuitarAssembly(board=Soundboard(rib_height_m=value),
                                      preview_modes=None if count == edit.full_count else count)

            class Config(FamilyEquipmentConfig):
                def get_guitar_assembly(self):
                    return assembly
        else:
            require(edit.study=='CORE09','Unsupported playback study')
            instrument = CelloDefinition('source','Cello')
            note = BowedNote('pulse',0,duration,57,velocity,'voice',
                             bow=BowTechnique(string='string-4',pressure=.6))
            modes = list(instrument.profile.modes[:count])
            modes[2] = replace(modes[2],frequency=value)
            instrument = replace(instrument,profile=replace(instrument.profile,modes=tuple(modes)))
            Config = FamilyEquipmentConfig
        song = MusicalSong('Timing probe',duration,(MusicalPart('part',InstrumentFamily.STRING,(note,)),))
        devices = (instrument,MixerDefinition('mix','Master'))
        cable = Connection(Endpoint('source','out'),Endpoint('mix','in'))
        definition = EquipmentStudioDefinition('budget',devices,(cable,),Endpoint('mix','out'))
        binding = PerformanceBinding((PartAssignment('part','source'),))
        return EquipmentStudio(definition,Config).session(song,binding)


class PlaybackBudgetMeasurement:
    def __init__(self, studio: BudgetStudio, clock: PlaybackClock, timbre: InstrumentTimbreAnalyzer):
        self.studio, self.clock, self.timbre = studio, clock, timbre

    def capture(self, edit, value, count, repeats):
        require(3 <= count <= edit.full_count, 'Invalid mode count')
        timings = []
        for i in range(repeats):
            start = self.clock.now()
            session = self.studio.session(edit,value,count)
            built = self.clock.now()
            with session.render() as result:
                end = self.clock.now()
                require(start < built < end,'Invalid playback clock')
                timings.append(dict(build_ns=built-start,render_ns=end-built,total_ns=end-start))
                notes = next(d.notes for d in session.plan.devices if d.definition.id=='source')
                evidence = dict(value=value, count=count, frames=result.frames,
                                gesture=identity(notes), render=result.render_id, wav=result.wav_sha256)
                if i == 0:
                    fixed = evidence
                    pcm = result.pcm.astype(float)/32768
                    pitch = notes[0].pitch
                else:
                    require(evidence==fixed,'Inconclusive. Playback changed across sessions')
        require(pcm.ndim==1 and pcm.any(),'Missing mono playback')
        timbre = self.timbre.analyze(pcm,sample_rate=RATE,fundamental_hz=440*2**((pitch-69)/12),
                                     partial_ratios=(1,2,3,4),anchor_source='Nominal score pitch').report()
        return dict(fixed,timbre=timbre),timings,pcm

    def measure(self, edit, count, repeats):
        captures = [self.capture(edit,v,count,repeats) for v in edit.values]
        cases,timings,signals = zip(*captures)
        require(cases[0]['gesture']==cases[1]['gesture'] and cases[0]['frames']==cases[1]['frames'],
                'Inconclusive. Gesture or duration changed')
        return dict(study=edit.study,parameter=edit.parameter,cases=list(cases)),list(timings),signals

    def baseline(self, repeats=PROTOCOL['repetitions']):
        groups = [self.measure(edit,edit.full_count,repeats) for edit in EDITS]
        evidence = dict(protocol=PROTOCOL,groups=[g[0] for g in groups],
                        environment=[platform.system(),platform.machine(),platform.python_version(),np.__version__],
                        openblas_threads=os.environ.get('OPENBLAS_NUM_THREADS'),
                        studio=type(self.studio).__qualname__,clock=type(self.clock).__qualname__,
                        measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
        timings = [g[1] for g in groups]
        return dict(evidence,timings=timings,timing_sha256=identity(timings)), [g[2] for g in groups]


class PlaybackBudgetConfig(TimbreAnalysisConfig):
    def get_playback_clock_class(self): return PlaybackClock
    def get_budget_studio_class(self): return BudgetStudio
    def get_playback_budget_measurement_class(self): return PlaybackBudgetMeasurement

    def configure(self):
        super().configure()
        self.register(PlaybackClock,self.get_playback_clock_class(),singleton=True)
        self.register(BudgetStudio,self.get_budget_studio_class(),singleton=True)
        self.register(PlaybackBudgetMeasurement,self.get_playback_budget_measurement_class(),singleton=True)
