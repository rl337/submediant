"""MOVE17–19. Freeze native cello events and independent motion references."""
from hashlib import sha256
from itertools import product
import math
from pathlib import Path

from .bowed_equipment import CelloDefinition
from .bowed_performance import BowedNote, BowedPerformer, BowTechnique, BowStyle, BowDirection, Excitation
from .component_model import RATE
from .phrase_directions import BeatClock

PROTOCOL = dict(
    id='MOVE17-v1', rate_hz=RATE, hair_mm=600, speed_mm_s=600, gate_frames=4800,
    blocks=[127, 512, 9600], angle_per_string_rad=.14, max_rate_rad_s=20.,
    minimum_lead_frames=120, normal_n=.6, support_n_m=2000.,
    gravity_m_s2=10., dwell_frames=240, mode_hz=110., decay_per_s=4.,
    hypothesis='Carry signed travel across gates, coordinate the two hands and preserve '
               'free string motion through bow lift and transfer to pluck.',
    rule='Each task requires all its cases. Exact discrete labels, travel and frame counts '
         'across all partitions. Load and angle errors below 1e-9. Bounce duty and '
         'pre-pluck quadrature within 1e-9, lower state error than reset in every phase.',
    reference='Synthetic hand-counted schedules and analytical free motion. No audio.')


class BowTravelMeasurement:
    def __init__(self, performer: BowedPerformer):
        self.performer = performer

    def baseline(self):
        cello = CelloDefinition('probe', 'Cello')
        def plan(second, *, chord=False, reverse=False, quiet=False):
            def note(name, frame, string, strength, voice, up):
                technique = BowTechnique(string=f'string-{string}', stroke='back' if up else 'out',
                                         direction=BowDirection.UP if up else BowDirection.DOWN,
                                         style=BowStyle.SLUR)
                pitch = cello.strings[string-1].open_pitch.as_int()+(2 if name=='a' else 3)
                return BowedNote(name, frame, 4800, pitch, strength, voice, bow=technique)
            notes = (note('a', 0, 2, .8, 'solo', False),
                     note('b', 0 if chord else 4800, second, .2 if quiet else .8,
                          'other' if chord else 'solo', reverse))
            a, b = self.performer.resolve(cello, notes, (), BeatClock(120))
            handoff = b.incoming_transition
            return dict(directions=[n.gesture.direction for n in (a,b)],
                        strings=[n.bow.string for n in (a,b)],
                        strength=[n.velocity for n in (a,b)],
                        pressure=[n.bow.pressure.as_dsp_float() for n in (a,b)],
                        shared=a.gesture.id==b.gesture.id, crossing=b.crossing_from,
                        handoff_frames=handoff.stop-handoff.start if handoff else 0,
                        second_start=b.start_frame, accepted=True)

        travel = []
        for start, style in product((60,300,540), ('slur','dip','reverse')):
            reverse = style=='reverse'
            travel.append(dict(start_mm=start, style=style,
                               native=plan(2, reverse=reverse, quiet=style=='dip'),
                               target=dict(end_mm=start if reverse else start+240,
                                           turns=int(reverse), first_overrun=2401 if start==540 else None)))
        hands = []
        for name, string, chord, fingers, lead, conflicts in (
                ('near',3,False,[1,2],120,[]), ('far',4,False,[1,2],120,['angle']),
                ('late',3,False,[1,2],-24,['landing']),
                ('double',3,True,[1,2],240,[]), ('occupied',3,True,[1,1],240,['finger']),
                ('unsettled',3,True,[1,2],119,['landing'])):
            native = plan(string, chord=chord, quiet=True)
            hands.append(dict(name=name, native=native, fingers=fingers,
                              second_landing=native['second_start']-lead,
                              target=dict(conflicts=conflicts, angle_rad=.14*(string-2),
                                          lead_frames=lead, loads_n=[.3,.3] if chord else [.6],
                                          travel_mm=120 if chord else 240)))
        lifts = []
        for (height, frames), delay, phase in product(((.0005,480),(.002,960)), (288,576), range(4)):
            seconds = (frames+delay)/RATE
            theta = phase*math.pi/2+math.tau*110*seconds
            decay = math.exp(-4*seconds)
            lift = BowTechnique(string='string-2', style=BowStyle.SAUTILLE)
            pick = BowTechnique(string='string-2', excitation=Excitation.PIZZICATO)
            notes = (BowedNote('lift',0,240,45,.6,'solo',bow=lift),
                     BowedNote('pick',240+frames+delay,480,45,.6,'solo',bow=pick))
            a, b = self.performer.resolve(cello, notes, (), BeatClock(120))
            native = dict(style=a.bow.style.value, excitation=b.bow.excitation.value,
                          dwell=a.duration_frames, pluck=b.start_frame)
            lifts.append(dict(native=native, height_m=height, transfer_frames=delay, quadrant=phase,
                              reset=[0.,0.], target=dict(flight_frames=frames,
                              duty=240/(240+frames), prepluck=[decay*math.cos(theta),decay*math.sin(theta)])))
        return dict(protocol=PROTOCOL, performer=self.performer.implementation_id,
                    travel=travel, hands=hands, lifts=lifts,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class BowTravelStudyConfig:
    def get_bow_travel_measurement_class(self): return BowTravelMeasurement

    def get_bow_travel_solver_class(self):
        from .luthier_bow_travel_trial import BowMotion
        return BowMotion

    def get_bow_travel_trial_class(self):
        from .luthier_bow_travel_trial import BowTravelTrial
        return BowTravelTrial

    def configure_bow_travel(self):
        from .luthier_bow_travel_trial import BowMotion, BowTravelTrial
        self.register(BowTravelMeasurement, self.get_bow_travel_measurement_class(), singleton=True)
        self.register(BowMotion, self.get_bow_travel_solver_class(), singleton=True)
        self.register(BowTravelTrial, self.get_bow_travel_trial_class(), singleton=True)
