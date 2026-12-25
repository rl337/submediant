"""BODY04. Free-field reference for two signed patches and a translating center."""
from dataclasses import dataclass
from hashlib import sha256
from math import sqrt
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .equipment_model import Endpoint
from .luthier_room_study import fixture
from .microphone_model import MicrophoneArrival, MicrophoneDefinition, MicrophonePattern
from .room_capture import Point3, RoomCaptureCompiler, RoomScene, SourcePosition


FREQUENCIES = np.array([137., 681., 2100.])
PROTOCOL = dict(id='BODY04-v1', patch_spacing_m=.25, fixed_mic_m=[3., 3., 2.],
                center_m=[2., 3., 2.], speed_m_s=343., rate_hz=RATE, hz=FREQUENCIES.tolist(),
                offsets_m=[-.5, -.25, 0., .25, .5], velocities_m_s=[0., .5],
                hypothesis='Propagate signed patches separately to predict cancellation and addition.',
                rule='Every complex error below 1e-9 relative to one patch and lower than collapsed '
                     'away from equal distance. Null below -80 dB, addition within 1e-9 of two. '
                     'Preserve dry weights. Same rules for translating sources at retarded positions.')


@dataclass(frozen=True)
class Passage:
    offset_m: float
    velocity_m_s: float

    def reference(self, displacement):
        # Find emission distance r² = 1 + (y - v*r/c)² at a fixed reception time.
        v = self.velocity_m_s/343.
        y = self.offset_m+displacement
        r = (sqrt(1-v*v+y*y)-y*v)/(1-v*v)
        return np.exp(-2j*np.pi*FREQUENCIES*r/343.)/r


def evaluate(compiler, offsets):
    room, _, _ = fixture()
    sources = tuple(SourcePosition(Endpoint(f'patch-{i}', 'out'), Point3(2, 3+float(y), 2))
                    for i, y in enumerate(offsets))
    pose = room.microphones[0]
    scene = RoomScene('patches', room.room, sources, (pose,), 0, 'BODY04')
    arrivals = tuple(MicrophoneArrival(f'input-{i}', source.source, 1, 0)
                     for i, source in enumerate(sources))
    mic = MicrophoneDefinition(pose.id, pose.id, pattern=MicrophonePattern.OMNI, arrivals=arrivals)
    compiled, = compiler.compile_microphones((mic,), scene)
    paths = [arrival.paths[0] for arrival in compiled.arrivals]
    return np.array([p.amplitude(compiled.pattern)*np.exp(-2j*np.pi*FREQUENCIES*p.delay_frames/RATE)
                     for p in paths])


def score(scene, dry, response):
    a, b = (scene.reference(y) for y in (-.125, .125))
    target = dry[0]*a+dry[1]*b
    error = abs(response-target)/abs(a)
    require(response.shape == target.shape and np.isfinite(error).all(), 'Invalid direction response')
    return dict(relative_errors=error.tolist(), level_ratios=(abs(response)/abs(a)).tolist(),
                max_error=float(max(error)))


class DirectionMeasurement:
    def __init__(self, compiler: RoomCaptureCompiler):
        self.compiler = compiler

    def baseline(self):
        rows = []
        for speed in PROTOCOL['velocities_m_s']:
            for offset in PROTOCOL['offsets_m']:
                passage = Passage(offset, speed)
                # Common retarded centroid for the collapsed control.
                r = 1/abs(passage.reference(0.)[0])
                position = offset-speed*r/343.
                collapsed, = evaluate(self.compiler, [position])
                require(max(abs(collapsed-passage.reference(0.))) < 1e-10, 'Invalid center delay')
                for sign in (-1, 1):
                    dry = (1, sign)
                    rows.append(dict(offset_m=offset, velocity_m_s=speed, dry=list(dry),
                                     control=score(passage, dry, sum(dry)*collapsed)))
        return dict(protocol=PROTOCOL, cases=rows, compiler=self.compiler.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class DirectionStudyConfig:
    def get_direction_measurement_class(self): return DirectionMeasurement

    def get_patch_radiation_class(self):
        from .luthier_direction_trial import PatchRadiation
        return PatchRadiation

    def get_direction_trial_class(self):
        from .luthier_direction_trial import DirectionTrial
        return DirectionTrial

    def configure_direction(self):
        from .luthier_direction_trial import PatchRadiation, DirectionTrial
        self.register(DirectionMeasurement, self.get_direction_measurement_class(), singleton=True)
        self.register(PatchRadiation, self.get_patch_radiation_class(), singleton=True)
        self.register(DirectionTrial, self.get_direction_trial_class(), singleton=True)
