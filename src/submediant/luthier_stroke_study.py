"""MOVE04/06/07. Freeze projected shafts, isolated head hits and authored taps."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path

from .component_model import RATE
from .luthier_head_study import HeadStrike, quadrature
from .luthier_head_trial import HeadProjection

PROTOCOL = dict(
    id='MOVE04-v1', rate_hz=RATE, shaft_radius_m=.007, approach_frames=1200,
    head_radius_m=.18, rim_height_m=.0054, normal_speed_m_s=2., overlap_frames=480,
    hypothesis='Resolving 3D shaft paths, rim timing and repeated tip flights reduces '
               'errors on each grid without adding hand commands.',
    reference='Synthetic parallel and crossing segments, independent HIT03 quadrature, '
              'plane crossings and a geometric series of rebound velocities.',
    rule='Fewer incorrect cases in each grid. Require exact labels, times in rounded '
         'frames and command identities. Tolerance 1e-9 m and rad for posture, 1e-8 '
         'for signed projections and 1e-6 N s for impulses. Preserve event order '
         'across 127 and 512 frame blocks.')


@dataclass(frozen=True)
class Tap:
    hand: str
    frame: int
    speed_m_s: float
    drive_frames: int


def posture_cases():
    for crossed, height in product((False,True), (.008,.014,.020,.060)):
        # The nearest points are midpoints at a crossing, corresponding points otherwise.
        vertical = min(.040,height)
        distance = vertical if crossed else (.18**2+vertical**2)**.5
        yield dict(crossed=crossed, height_m=height, projected_collision=crossed,
                   target=dict(clearance_m=distance-.014, collision=distance<.014,
                               hat_travel_m=.080-height, snare_travel_m=.040,
                               torso_rad=-.3217505543966422 if crossed else 0.))


def rolls():
    return dict(
        single=[Tap('R',0,1.,120)],
        flam=[Tap('L',0,.6,120),Tap('R',240,1.,120)],
        independent=[Tap('R',0,1.,120),Tap('L',1200,.6,120)],
        double=[Tap('R',0,1.,1440)],
        buzz=[Tap('R',0,1.,2520)],
        alternating=[Tap('R',0,1.,2520),Tap('L',600,1.,2520)])


def summarize(events):
    events = sorted(events)
    gaps = [b[0]-a[0] for a,b in zip(events,events[1:])]
    return dict(frames=[r[0] for r in events], sources=[r[1] for r in events],
                impulses_ns=[r[2] for r in events], gaps=gaps,
                overlaps=[max(0,PROTOCOL['overlap_frames']-gap) for gap in gaps])


def series(commands, repeated):
    events = []
    for i,tap in enumerate(commands):
        for n in range(4 if repeated else 1):
            frame = round(3000*tap.speed_m_s*(1-.6**n))
            if frame < tap.drive_frames:
                events.append((tap.frame+frame,i,.064*tap.speed_m_s*.6**n))
    return summarize(events)


class StrokeMeasurement:
    def __init__(self, head: HeadProjection):
        self.head = head

    def baseline(self):
        hits = []
        # Frames from head to nominal rim contact, by radius and shaft slope.
        for radius, delays in [(0.,[-65,151,367]),(.5,[-65,43,151]),(.85,[-65,-32,0])]:
            hit = HeadStrike(radius,0.,.05)
            for slope,delay in zip((0.,.1,.2),delays,strict=True):
                for separate in (False,True):
                    hits.append(dict(hit=asdict(hit), slope=slope, separate=separate,
                                     before=dict(signed=self.head.project(hit).tolist(),
                                                 rim_frame=0 if separate else None,
                                                 sticks=2 if separate else 1),
                                     target=dict(signed=quadrature(hit,20).tolist(),
                                                 rim_frame=0 if separate else delay,
                                                 sticks=2 if separate else 1)))
        bursts = [dict(name=name, commands=[asdict(c) for c in commands],
                       before=series(commands,False), target=series(commands,True))
                  for name,commands in rolls().items()]
        return dict(protocol=PROTOCOL, postures=list(posture_cases()), hits=hits, bursts=bursts,
                    head=self.head.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class StrokeStudyConfig:
    def get_stroke_measurement_class(self): return StrokeMeasurement

    def get_stroke_motion_class(self):
        from .luthier_stroke_trial import StickMotion
        return StickMotion

    def get_stroke_trial_class(self):
        from .luthier_stroke_trial import StrokeTrial
        return StrokeTrial

    def configure_stroke(self):
        from .luthier_stroke_trial import StickMotion, StrokeTrial
        self.register(StrokeMeasurement, self.get_stroke_measurement_class(), singleton=True)
        self.register(StickMotion, self.get_stroke_motion_class(), singleton=True)
        self.register(StrokeTrial, self.get_stroke_trial_class(), singleton=True)
