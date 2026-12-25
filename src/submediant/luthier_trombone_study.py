"""WIND03. Freeze loss, reopening, area and slide travel independently."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import math
from pathlib import Path

from .component_model import require
from .luthier_valve_study import BORE, ValveBore
from .luthier_valve_trial import ValveSolver


RATE = 34400
C = 344.
LEG = .010
PROTOCOL = dict(
    id='WIND03-v1', rate_hz=RATE, speed_m_s=C, density_kg_m3=1.2,
    hypothesis='Advancing a sealed branch and propagating to a moving elbow recover '
               'the missing return and work. Area-weighted scattering balances both ports.',
    rule='Match all exits, signs and stored, lost and returned energies. Match each '
         'port power. Resolve the stationary 20 mm path increment and both signs of work. '
         'Strictly lower summed errors than each memoryless control.',
    incident_w=1., packet_s=.0002, leg_s=LEG, hand_travel_m=.010,
    max_energy_j=1e-12, max_power_w=1e-16, max_time_s=1e-10, max_ratio_error=1e-8,
    reference='Local analytical paths. Matched outlets, rigid sealed reflections and '
              'lossless moving reflection of a narrow action-conserving packet.')


@dataclass(frozen=True)
class ValveGesture:
    reopen_frame: int

    def opening(self, frame):
        return float(frame == 0 or frame >= self.reopen_frame)


@dataclass(frozen=True)
class Travel:
    launch_s: float
    speed_m_s: float

    def hand(self, t):
        return self.speed_m_s * max(0., LEG-abs(t-LEG))


def sealed(bore, gesture, loss):
    frames = RATE*bore.slide_m/C
    require(abs(frames-round(frames))<1e-10, 'Fractional valve path')
    legs = math.ceil(gesture.reopen_frame/round(frames))
    frame = legs*round(frames)
    remaining = math.exp(-2*loss*frame/RATE)/RATE
    return dict(frame=frame, exit='tail' if legs%2 else 'lead',
                stored_j=math.exp(-2*loss*gesture.reopen_frame/RATE)/RATE,
                returned_j=remaining, lost_j=1/RATE-remaining,
                pressure_pa=math.sqrt(remaining*RATE*bore.endpoint(bore.slide_m).impedance))


def flight(path, length):
    # Select the linear motion segment containing the elbow interception.
    launch = path.launch_s
    speed = path.speed_m_s
    end_at_turn = C*(LEG-launch)
    boundary_at_turn = length/2+speed*LEG
    if end_at_turn >= boundary_at_turn:
        velocity, offset = speed, length/2
    else:
        velocity, offset = -speed, length/2+2*speed*LEG
    hit = (offset+C*launch)/(C-velocity)
    require(0 < hit < 2*LEG and abs(hit-LEG) > PROTOCOL['packet_s'], 'Packet crosses turn')
    ratio = (C-velocity)/(C+velocity)
    return dict(time_s=2*(hit-launch), ratio=ratio, work_j=(ratio-1)*PROTOCOL['packet_s'])


def powers(incident, reflected, impedances):
    return [(a*a-b*b)/z for a,b,z in zip(incident, reflected, impedances, strict=True)]


class TromboneMeasurement:
    def __init__(self, valve: ValveSolver):
        self.valve = valve

    def baseline(self):
        loops, ports, motion = [], [], []
        for bore in (BORE, ValveBore(slide_m=.6, radius_m=.008)):
            for frame in (95, 155):
                gesture = ValveGesture(frame)
                for loss in (0., 85.):
                    # AIR04 is stationary. Re-querying the open junction in silence
                    # carries no in-flight waves and accounts for no propagation loss.
                    output = self.valve.junction(gesture.opening(frame)) @ [0., 0., 0.]
                    loops.append(dict(bore=asdict(bore), gesture=asdict(gesture), loss_per_s=loss,
                                      target=sealed(bore, gesture, loss),
                                      before=dict(returned_j=float(output[0]**2)/RATE,
                                                  lost_j=0., stored_j=0.)))
        for area in (.25, 1., 4.):
            z = BORE.endpoint(BORE.bypass_m).impedance
            impedances = [z, z/area]
            for a,b in ((1.,1.), (1.,-1.), (1.,.5), (1.,-.5)):
                # Solve pressure continuity and zero net inward volume flow.
                pressure = 2*(a+area*b)/(1+area)
                target = [pressure*(2*x-pressure)/zi for x,zi in zip([a,b], impedances)]
                ports.append(dict(area_ratio=area, incident_pa=[a,b], impedances=impedances,
                                  target_w=target, before_w=powers([a,b],[b,a],impedances)))
        length = BORE.endpoint(BORE.slide_m).length_m
        for speed in (0., 1.):
            for launch in (.003, .007, .009, .014):
                path = Travel(launch,speed)
                motion.append(dict(path=asdict(path), length_m=length, target=flight(path,length),
                                   before=dict(time_s=(length+2*path.hand(launch))/C,
                                               ratio=1., work_j=0.)))
        return dict(protocol=PROTOCOL, loops=loops, ports=ports, motion=motion,
                    junction=self.valve.implementation_id, implementation='static-snapshot-v1',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class TromboneStudyConfig:
    def get_trombone_measurement_class(self): return TromboneMeasurement

    def get_trombone_solver_class(self):
        from .luthier_trombone_trial import TromboneSolver
        return TromboneSolver

    def get_trombone_trial_class(self):
        from .luthier_trombone_trial import TromboneTrial
        return TromboneTrial

    def configure_trombone(self):
        from .luthier_trombone_trial import TromboneSolver, TromboneTrial
        self.register(TromboneMeasurement, self.get_trombone_measurement_class(), singleton=True)
        self.register(TromboneSolver, self.get_trombone_solver_class(), singleton=True)
        self.register(TromboneTrial, self.get_trombone_trial_class(), singleton=True)
