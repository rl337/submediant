"""MOVE23, MOVE24 and P43. Freeze instantaneous gestures and analytical targets."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from math import ceil, exp, log, pi
from pathlib import Path

from .luthier_trombone_study import C
from .luthier_vent_study import Vent, extrema, reference
from .luthier_vent_trial import VentSolver

RATE = 24000
PROTOCOL = dict(
    id='MOVE23-v1', rate_hz=RATE, ramp_ms=8, stagger_ms=8, probe_ms=2,
    speed_m_s=C, slide_length_m=.43, hand_m=.035, travel_s=.04, gate_pa=.5,
    ring_s=.020, mouth_s=.005, slide_ring_s=.008,
    hypothesis='Timed pad motion resolves overlap, transient peak and register proxy. '
               'Separate lip, tongue and pressure clocks recover slide arrivals and '
               'retained pipe motion lost under event resets.',
    rule='Each question reduces aggregate erroneous rows over frozen event controls. '
         'Match every area within 1e-9 mm2, first peak within 0.5 Hz, register index '
         'and threshold frames exactly, pressure within 1e-8 Pa and arrival within 1e-9 s. '
         'Match across 127-frame and whole-trajectory partitions.',
    scope='Local synthetic passive impedance snapshots and rotating-frame mode envelopes. '
          'No measured finger trajectories, self-oscillation or acoustic pitch claims.')


@dataclass(frozen=True)
class Pads(Vent):
    fraction: float

    def openings(self):
        return [self.opening, 1., self.fraction, 1.]


def pad_meter(pads, z):
    peaks = extrema(z)[:2]
    return dict(area_mm2=pi*16*(pads.opening+pads.fraction), first_hz=peaks[0][0],
                register=min(range(2),key=lambda i: abs(peaks[i][0]-600))+1)


def pad_targets():
    # Independent quarter-area checkpoints. First pad opens, middle pad closes.
    rise = [0., .25, .5, .75, 1.]
    delayed = [0.]*4+rise
    early = rise+[1.]*4
    for label, opening, closing in (('open-first',early,delayed),('together',early,early),
                                    ('close-first',delayed,early)):
        for i,(a,b) in enumerate(zip(opening,closing,strict=True)):
            pads = Pads(a,0.,0.,False,1-b)
            yield label, i*2, pad_meter(pads,reference(pads))


@dataclass(frozen=True)
class Slide:
    tongue_ms: int
    breath_ms: int
    lip_ms: int

    def hand(self, t):
        return .035*min(1.,t/.04)


def slide_target(path):
    launch = max(path.breath_ms,path.tongue_ms)/1000
    # Front reflected from an elbow moving at 0.875 m/s or already stationary.
    return_s = .43/(C-.875) if launch==0 else launch+.5/C
    # Two independent amplitude modes, with a unit equilibrium only on the selected one.
    lip = path.lip_ms/1000
    start = max(launch,lip)
    rise = .008*log(2)
    return dict(return_s=return_s, onset_frame=ceil((launch+rise)*RATE),
                intended_frame=ceil((start+rise)*RATE),
                upper_lock=lip-launch>=rise,
                upper_at_arrival_pa=(1-exp(-(start-launch)/.008))*exp(-(0.04-start)/.008),
                arrival_frame=round(.04*RATE), destination_hz=C/(4*.5))


def pipe_target(mode, gap_ms):
    # Exponential convolution of a 5 ms mouth filter with a 20 ms pipe envelope.
    gap = gap_ms/1000
    def response(t):
        return 1-(.020*exp(-t/.020)-.005*exp(-t/.005))/.015
    if mode=='mouth':
        residual = 1-response(gap)
        later = 1-response(gap+.004)+response(.004)
        breath = exp(-gap/.005)
    else:
        residual = exp(-gap/.020) if mode=='tongue' else 1.
        later = 1-(1-residual)*exp(-.004/.020)
        breath = 1.
    return dict(mouth_pa=breath, internal_pa=residual, audible_pa=0. if mode=='mute' else residual,
                after_4ms_pa=later)


class WindGestureMeasurement:
    def __init__(self, vent: VentSolver):
        self.vent = vent

    def baseline(self):
        end = Pads(1.,0.,0.,False,0.)
        fixed = pad_meter(end,self.vent.inlet(end))
        pads = [dict(order=order, ms=ms, target=target, before=fixed)
                for order,ms,target in pad_targets()]
        # Snap to destination and start its fundamental immediately.
        first = ceil(.008*log(2)*RATE)
        snapped = dict(return_s=.5/C, onset_frame=first, intended_frame=first,
                       upper_lock=False, upper_at_arrival_pa=0., arrival_frame=0,
                       destination_hz=C/(4*.5))
        slides = [dict(gesture=asdict(path), target=slide_target(path), before=snapped)
                  for path in (Slide(*args) for args in product((0,40),repeat=3))]
        cold = dict(mouth_pa=1., internal_pa=0., audible_pa=0., after_4ms_pa=1-exp(-.004/.020))
        pipes = [dict(mode=mode, gap_ms=gap, target=pipe_target(mode,gap), before=cold)
                 for mode,gap in product(('tongue','mouth','mute'),(4,16,160))]
        return dict(protocol=PROTOCOL, pads=pads, slides=slides, pipes=pipes,
                    comparator='instantaneous-target-cold-retrigger-v1',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class WindGestureStudyConfig:
    def get_wind_gesture_measurement_class(self): return WindGestureMeasurement

    def get_wind_gesture_solver_class(self):
        from .luthier_wind_gesture_trial import WindGestureSolver
        return WindGestureSolver

    def get_wind_gesture_trial_class(self):
        from .luthier_wind_gesture_trial import WindGestureTrial
        return WindGestureTrial

    def configure_wind_gesture(self):
        from .luthier_wind_gesture_trial import WindGestureTrial, WindGestureSolver
        self.register(WindGestureMeasurement, self.get_wind_gesture_measurement_class(), singleton=True)
        self.register(WindGestureSolver, self.get_wind_gesture_solver_class(), singleton=True)
        self.register(WindGestureTrial, self.get_wind_gesture_trial_class(), singleton=True)
