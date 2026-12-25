"""P30. Freeze Cedar's continuous note age, trajectories and modal decay."""
from hashlib import sha256
import math
from pathlib import Path

from .cedar_native import ExpressiveCedarBank, release_data
from .component_model import RATE, require
from .guitar_candidate import GuitarCandidateOptions, GuitarPhysicsCompiler, GuitarPhysicsModel
from .performance_model import BendPoint, Note
from .string_handling import StringHandlingRenderer


PROTOCOL = dict(
    id='P30-v1', rate_hz=RATE, voice='string-1', initial_frames=480, travel_frames=750,
    velocity=.5, upper_harmonics=[8, 12, 16], pulse_frames=34, smoothing_s=.002,
    damping_at_12_per_s=[40., 16.], probe_offsets=[-1, 60], partitions=[127, 150, 750],
    min_upper_db=.05, min_difference_db=.05, max_fundamental_db=.01,
    hypothesis='A smoothed loss at finger crossings selectively reduces upper modal energy '
               'in each axis and remains invariant to linked segments and tension bends.',
    P30a='At each of five crossings in either direction require extra attenuation over '
         '61 frames >=0.05 dB in both axes, axis difference >=0.05 dB, axis 0 stronger. '
         'Keep fundamental attenuation below 0.01 dB. Demand a positive decaying '
         'command response after the pulse.',
    P30b='Require exact crossing frames for whole and segmented slides, no events or '
         'attenuation on matched bends. Preserve results across segmentation and blocks.',
    reference='Half-semitone thresholds on a five-semitone 750-frame glide. First frame '
              'at or beyond each threshold. Energy proxy is summed squared pickup '
              'velocity envelopes. Handling, body and electrical response excluded.')

# Independently counted crossing frames for 749 intervals or five times 149 intervals.
TARGETS = [75, 225, 375, 525, 675]


def energy(modes, frame, dose=0.):
    """Dose is integrated added amplitude damping at the twelfth partial."""
    age = frame + PROTOCOL['initial_frames']
    values = {}
    for m in modes:
        if m.harmonic in [1, *PROTOCOL['upper_harmonics']]:
            require(age < .95*m.frames, 'Inconclusive. Partial inside terminal taper')
            loss = age*m.gamma/RATE + dose*(m.harmonic/12)**2
            values[m.harmonic] = (PROTOCOL['velocity']*m.velocity_coefficient*math.exp(-loss))**2
    upper = sum(values[n] for n in PROTOCOL['upper_harmonics'])
    require(upper > 0 and values[1] > 0, 'Inconclusive. Silent probe')
    return dict(upper=upper, fundamental=values[1])


def gesture(start, direction, kind):
    p = PROTOCOL
    lead, length = p['initial_frames'], p['travel_frames']
    def note(name, frame, count, pitch, **kwargs):
        return Note(name, frame, count, pitch, p['velocity'], p['voice'], **kwargs)
    if kind == 'bend':
        return (note('root', 0, lead+length, start, bends=(
            BendPoint(lead, 0.), BendPoint(lead+length-1, direction*5))),)
    notes = [note('root', 0, lead, start)]
    step = 1 if kind == 'linked' else 5
    for i in range(step, 6, step):
        notes.append(note(f'stop-{i}', notes[-1].end_frame, length*step//5,
                          start+direction*i, slide_from=notes[-1].id))
    return tuple(notes)


class SlideMeasurement:
    def __init__(self, compiler: GuitarPhysicsCompiler, options: GuitarCandidateOptions,
                 handling: StringHandlingRenderer):
        model = GuitarPhysicsModel.parse(release_data()['model'])
        self.bank = ExpressiveCedarBank(model, compiler, options, handling)

    def capture(self, start, direction, kind):
        notes = gesture(start, direction, kind)
        state = self.bank.block_state(notes, RATE)
        try:
            lead = PROTOCOL['initial_frames']
            segments = []
            for note in notes:
                if not note.bends and not note.slide_from:
                    continue
                expression = state['expression'][note.id]
                x, y = expression['knots']
                segments.append(dict(first=note.start_frame+x[-2]-lead, last=note.start_frame+x[-1]-lead,
                                     left=y[-2], right=y[-1], slide_from=note.slide_from))
            modes = state['entries'][0][1]
            probes = [dict(frame=f, **energy(modes, f)) for t in TARGETS
                      for f in (t+i for i in PROTOCOL['probe_offsets'])]
            row = dict(kind=kind, start=start, direction=direction, segments=segments,
                       native_movement_frames=[e.start-lead for e in state['handling_events']
                                               if e.kind=='movement'],
                       crossing_frames=[], expected_frames=[] if kind=='bend' else TARGETS,
                       probes=probes)
            return row, modes
        finally:
            self.bank.release_block_state(state)

    def baseline(self):
        cases = [self.capture(start, direction, kind)[0] for start, direction in ((45,1),(50,-1))
                 for kind in ('slide','linked','bend')]
        return dict(protocol=PROTOCOL, cases=cases, implementation=self.bank.implementation_id,
                    compiler=self.bank.compiler.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class SlideStudyConfig:
    def get_slide_measurement_class(self): return SlideMeasurement

    def get_slide_solver_class(self):
        from .luthier_slide_trial import SlideLoss
        return SlideLoss

    def get_slide_trial_class(self):
        from .luthier_slide_trial import SlideTrial
        return SlideTrial

    def configure_slide(self):
        from .luthier_slide_trial import SlideLoss, SlideTrial
        self.register(SlideMeasurement, self.get_slide_measurement_class(), singleton=True)
        self.register(SlideLoss, self.get_slide_solver_class(), singleton=True)
        self.register(SlideTrial, self.get_slide_trial_class(), singleton=True)
