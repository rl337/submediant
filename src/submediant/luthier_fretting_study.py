"""MOVE15. Preserve native string choices and freeze hand-calculated reach cases."""
from dataclasses import dataclass, asdict
from hashlib import sha256
from pathlib import Path

from .component_model import RATE, require
from .guitar_candidate import GuitarPhysicsModel, TUNING, validate_guitar_notes
from .performance_model import Note

PROTOCOL = dict(
    id='MOVE15-v1', rate=RATE, scale_m=.648, spacing_m=.009, max_span_m=.095,
    max_barre_m=.012, min_pressure_pa=25000, area_per_string_m2=.00004,
    hypothesis='Time-resolved finger occupancy distinguishes feasible alternatives '
               'from impossible hand schedules even when native event checks pass.',
    rule='Match every hand-counted conflict set, peak finger count, transfer overlap '
         'and minimum pressure. Span and travel within 1e-7 m. Preserve every voice '
         'and gate through 127, 512 and whole-phrase partitions.',
    reference='Local synthetic two-stop fixture. Half-open coverage. '
              'Equal divisions of normal load over simultaneous contacts of a finger.')


@dataclass(frozen=True)
class Touch:
    finger: int
    string: int
    fret: int
    start: int
    end: int
    force_n: float = 1.2


def fixtures():
    a, b = Touch(1,2,5,0,6000), Touch(2,3,5,0,6000)
    close, high, mixed = (2,3), (1,2), (1,3)
    # Independently calculated chord on the 648 mm scale.
    longitudinal = .121773789255808
    diagonal = (longitudinal**2+.009**2)**.5
    spread = (longitudinal**2+.018**2)**.5
    def case(name, voices, contacts, count, problems=(), overlap=0, pressure=30000,
             span=.009, speed=3., travel=0.):
        notes = tuple(Note(f't{j}-{i}', start, 2400, pitch, .5, f'string-{string}')
                      for j,(start,pair) in enumerate(zip((0,3600), voices, strict=True))
                      for i,(pitch,string) in enumerate(zip((50,55),pair,strict=True)))
        validate_guitar_notes(GuitarPhysicsModel(),notes,6000)
        return dict(name=name, voices=[n.voice for n in notes], gates=[
            dict(string=int(n.voice[-1]), fret=n.pitch-TUNING[int(n.voice[-1])-1],
                 start=n.start_frame, end=n.end_frame, pitch=n.pitch) for n in notes],
            native_valid=True, native_hand_verdict=None, speed_m_s=speed,
            contacts=[asdict(c) for c in contacts],
            target=dict(peak_fingers=count, conflicts=sorted(problems), overlap_frames=overlap,
                        minimum_pa=pressure, max_span_m=span, max_shift_m=travel))
    yield case('held',(close,close),(a,b),2)
    yield case('alternate',(high,high),(Touch(1,1,10,0,6000),Touch(2,2,10,0,6000)),2)
    yield case('wide',(mixed,mixed),(Touch(1,1,10,0,6000),b),2,['span'],span=spread)
    for force, names in ((2.4,()),(1.2,('pressure',))):
        yield case('barre-'+str(force),(close,close),
                   (Touch(1,2,5,0,6000,force),Touch(1,3,5,0,6000,force)),1,names,
                   pressure=force*12500)
    yield case('wide-barre',(mixed,mixed),
               (Touch(1,1,10,0,6000,2.4),Touch(1,3,5,0,6000,2.4)),1,['span','barre'],span=spread)
    for gap in (-120,0,120):
        yield case('substitute-'+str(gap),(close,close),
                   (Touch(1,2,5,0,1200),Touch(3,2,5,1200+gap,6000),b),
                   3 if gap<0 else 2,['gap'] if gap>0 else (),max(0,-gap),0 if gap>0 else 30000)
    for speed in (1.5,3.):
        yield case('shift-'+str(speed),(close,high),
                   (Touch(1,2,5,0,2400),Touch(2,3,5,0,2400),
                    Touch(1,1,10,3600,6000),Touch(2,2,10,3600,6000)),
                   2,['shift'] if speed<2 else (),speed=speed,travel=diagonal)


class FrettingMeasurement:
    def baseline(self):
        cases = list(fixtures())
        require(all([g['pitch'] for g in r['gates']] == [50,55,50,55] for r in cases),
                'Changed pitch fixture')
        return dict(protocol=PROTOCOL,cases=cases,measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class FrettingStudyConfig:
    def get_fretting_measurement_class(self): return FrettingMeasurement

    def get_fretting_solver_class(self):
        from .luthier_fretting_trial import HandSchedule
        return HandSchedule

    def get_fretting_trial_class(self):
        from .luthier_fretting_trial import FrettingTrial
        return FrettingTrial

    def configure_fretting(self):
        from .luthier_fretting_trial import HandSchedule, FrettingTrial
        self.register(FrettingMeasurement, self.get_fretting_measurement_class(), singleton=True)
        self.register(HandSchedule, self.get_fretting_solver_class(), singleton=True)
        self.register(FrettingTrial, self.get_fretting_trial_class(), singleton=True)
