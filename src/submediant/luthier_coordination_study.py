"""MOVE08/11/25 and P45a. Freeze event-only schedules and independent controls."""
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from .component_model import RATE
from .luthier_head_study import HeadStrike, quadrature
from .luthier_limb_study import Demand, exhaustive, snapshot
from .luthier_limb_trial import LimbPlanner
from .percussion_events import DrumStrike, HatPosition, HatState

PROTOCOL = dict(
    id='MOVE25-v1', rate_hz=RATE, blocks=[1, 127, 512, 8192],
    hypothesis='Reserving physical contact and travel resolves hand and foot conflicts '
               'missed by single-frame triggers. Local head loss recovers partial energy. '
               'Measured actuator lags predict sticking-specific misses at fixed pedals.',
    rule='Match every conflict, overlap and frame across blocks. Reduce each task’s '
         'number of incorrect rows. Preserve signed errors jointly and both pedal frames. '
         'Every modal energy within 1e-9 including zero load.',
    recovery_frames=240, hand_cycle_frames=1200, independent_transfer_frames=720,
    press_rate_per_s=20., intrinsic_rate_per_s=2., energy_tolerance=1e-9,
    origin='Local prescribed actuators and HIT03 disk. Diagnostic schedules only.')


def tap(name, frame, limb, duration):
    event = (HatPosition(name, frame, 'hi-hat', HatState.CLOSED) if name=='hat'
             else DrumStrike(name, frame, 'kick' if limb.endswith('F') else 'snare', .7))
    return Demand(event, (limb,), duration, limb)


def schedule(key, inputs, occupancy=1, lags=(0, 0, 0)):
    if key=='MOVE08':
        # The left tap stays on the head through the separate right-hand strike.
        return (tap('touch', 0, 'LH', occupancy), tap('strike', 120, 'RH', 1),
                tap('next', inputs['next_frame'], 'LH', 1))
    if key=='MOVE11':
        return (tap('hat', 0, 'LF', occupancy), tap('first', 120, 'RF', 1),
                tap('second', inputs['next_frame'], 'LF', 1))
    hat, kick, hand = lags
    return (tap('start', 0, 'RH', PROTOCOL['hand_cycle_frames']),
            tap('hat', 1080+hat, 'LF', 2400), tap('first', 1140+kick, 'RF', 240),
            tap('next', 1200+hand, inputs['hand'], 1))


def occupancy_cases():
    for dwell, delta in product((480, 1920), (-1, 0, 1)):
        yield 'MOVE08', dict(dwell=dwell, next_frame=dwell+240+delta), dwell+240
    for linked, frame in product((False, True), (719, 720, 1439, 1440)):
        yield 'MOVE11', dict(linked=linked, dwell=720, next_frame=frame), 720 if linked else 1440


def energy(dwell, radius, load):
    # Independent disk quadrature and a scalar exponential for each cosine mode.
    drive = quadrature(HeadStrike(.45, 0., .05), 20)[:, 0]
    touch = quadrature(HeadStrike(radius, 0., .05), 20)[:, 0]
    rate = 2.+20.*load*touch**2
    return (drive**2*np.exp(-2*rate*(dwell-120)/RATE)).tolist()


# Synthetic observed latencies after subtracting the intended inter-limb offsets.
# Calibration offsets for LF, RF, LH, RH at a neutral clock.
CALIBRATION = (4, 8, 12, -4)
# Repetition clock, measured LF, RF, LH and RH residuals in frames.
REPETITIONS = ((-12, -8, -4, 0, -16), (-4, 0, 4, 8, -8), (0, 4, 8, 12, -4),
               (4, 8, 12, 16, 0), (8, 12, 16, 20, 4), (16, 20, 24, 28, 12))


class CoordinationMeasurement:
    def __init__(self, planner: LimbPlanner):
        self.planner = planner

    def baseline(self):
        rows = []
        for key, inputs, release in occupancy_cases():
            tasks = schedule(key, inputs)
            target = exhaustive(schedule(key, inputs, release))
            rows.append(dict(key=key, inputs=inputs, score=snapshot(tasks),
                             before=self.planner.assign(tasks, 512), reference=target,
                             free_frame=release, overlap=max(0, release-inputs['next_frame'])))
        for dwell, radius, load in product((480, 1920), (0., .75), (0., .5, 1.)):
            rows.append(dict(key='P45a', inputs=dict(dwell=dwell, radius=radius, load=load),
                             before=energy(dwell, radius, 0.), reference=energy(dwell, radius, load)))
        for (clock, lf, rf, lh, rh), hand in product(REPETITIONS, ('LH', 'RH')):
            inputs = dict(clock=clock, hand=hand)
            tasks = schedule('MOVE25', inputs)
            lags = [lf, rf, lh if hand=='LH' else rh]
            rows.append(dict(key='MOVE25', inputs=inputs, score=snapshot(tasks),
                             before=self.planner.assign(tasks, 512), errors=lags,
                             reference=exhaustive(schedule('MOVE25', inputs, lags=lags))))
        return dict(protocol=PROTOCOL, cases=rows, planner=self.planner.implementation_id,
                    calibration=list(CALIBRATION),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class CoordinationStudyConfig:
    def get_coordination_measurement_class(self): return CoordinationMeasurement

    def get_coordination_solver_class(self):
        from .luthier_coordination_trial import ContactSchedule
        return ContactSchedule

    def get_coordination_trial_class(self):
        from .luthier_coordination_trial import CoordinationTrial
        return CoordinationTrial

    def configure_coordination(self):
        from .luthier_coordination_trial import ContactSchedule, CoordinationTrial
        self.register(CoordinationMeasurement, self.get_coordination_measurement_class(), singleton=True)
        self.register(ContactSchedule, self.get_coordination_solver_class(), singleton=True)
        self.register(CoordinationTrial, self.get_coordination_trial_class(), singleton=True)
