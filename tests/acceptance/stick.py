"""Independent continuous and geometric controls for vertical percussion strokes."""
from math import exp, expm1, log1p
import numpy as np
from scipy.optimize import brentq
from scipy.special import jn_zeros

from submediant.component_model import require
from submediant.luthier_acoustic_models import MembraneProjection
from submediant.stick_motion import Shaft, StickContacts, StickGeometry, Stroke, Tip, TipFlight
from .contact import integrate_disk


OBSERVATIONS = {
    "check_rebound": ("frame_error", "height_error_m", "impulse_error_ns", "lower", "earlier",
                      "weaker", "unchanged", "beats_free"),
    "shaft_sweep": ("clearance_error_m", "travel_error_m", "yaw_error_rad", "overlap", "projected"),
    "rim_timing": ("frames", "sticks", "signed_error", "trigger_misses"),
    "strike_sequence": ("contacts", "ancestry", "timing", "impulse_error_ns", "authored_misses",
                        "blocks_match"),
}


def reference(speed, drag):
    launch = .6*speed
    if drag:
        def height(t):
            return -(launch+24/drag)*expm1(-drag*t)/drag-24*t/drag
        apex = log1p(launch*drag/24)/drag
        duration = brentq(height, apex, 2*launch/24)
        peak = height(apex)
        incoming = 24/drag-(launch+24/drag)*exp(-drag*duration)
    else:
        duration, peak, incoming = launch/12, launch**2/48, launch
    return duration, peak, (.064*speed, .064*incoming, .04*drag*peak)


class StickActions:
    def __init__(self, flight: TipFlight, contacts: StickContacts, geometry: StickGeometry,
                 head: MembraneProjection):
        self.flight, self.contacts, self.geometry, self.head = flight, contacts, geometry, head

    def check_rebound(self, *, speed: float):
        free, held = flights = [self.flight.solve(Tip(.04, .6, 24., drag), speed) for drag in (0, 12)]
        errors = []
        for f, drag in zip(flights, (0, 12)):
            duration, peak, impulses = reference(speed, drag)
            errors.append([abs(f.duration_s-duration)*24000, abs(f.apex_m-peak),
                           np.max(abs(np.array([f.first_ns, f.second_ns, f.grip_ns])-impulses))])
        time, height, impulse = np.max(errors, axis=0)
        return dict(frame_error=time, height_error_m=height, impulse_error_ns=impulse,
                    lower=held.apex_m < free.apex_m, earlier=held.duration_s < free.duration_s,
                    weaker=held.second_ns < free.second_ns, unchanged=held.first_ns == free.first_ns,
                    beats_free=errors[1][0] < 24000*abs(reference(speed, 0)[0]-reference(speed, 12)[0]))

    def shaft_sweep(self, *, crossed: bool, stand_mm: int):
        height = stand_mm/1000
        hat = Shaft((.09, .06) if crossed else (-.09, 0.), (-.09, .3), .007, .08, height)
        snare = Shaft((-.09, .06) if crossed else (.09, 0.), (.09, .3), .007, .04, 0.)
        gap = self.geometry.clearance(hat, snare)
        expected = ((0 if crossed else .18**2)+min(.04, height)**2)**.5-.014
        return dict(clearance_error_m=abs(gap-expected), projected=crossed, overlap=gap < -1e-12,
                    travel_error_m=max(abs(hat.travel-(.08-height)), abs(snare.travel-.04)),
                    yaw_error_rad=abs(hat.bearing/2-(-.3217505543966422 if crossed else 0.)))

    def rim_timing(self, *, distance: float, slope: float, separate: bool):
        hit = self.geometry.rim_delay(.18, distance, slope, .0054, 2., 0 if separate else None)
        errors = []
        for order in range(4):
            signed = self.head.project(distance=distance, angle_rad=0., radius=.05,
                                       angular_order=order, radial_count=2)
            target = integrate_disk(order, jn_zeros(order, 2), distance, 0., .05, nodes=20, angles=80)
            require(signed.shape == target.shape, "Missing signed projection")
            errors.append(np.max(abs(signed-target)))
        return dict(frames=hit.frame, sticks=hit.stick_count, signed_error=np.max(errors),
                    trigger_misses=not separate)

    def strike_sequence(self, *, commands: list):
        strokes = tuple(Stroke(*row) for row in commands)
        target = []
        for index, stroke in enumerate(strokes):
            for n in range(5):
                offset = round(3000*stroke.speed_m_s*(1-.6**n))
                if offset >= stroke.drive_frames:
                    break
                target.append((stroke.frame+offset, index, .064*stroke.speed_m_s*.6**n))
            else:
                raise ValueError("Sequence exceeds the four-contact reference")
        target.sort()

        def render(width):
            blocks = list(self.contacts.blocks(Tip(.04, .6, 24., 0.), strokes, width))
            end = max(s.frame+s.drive_frames for s in strokes)
            require(len(blocks) == (end+width-1)//width, "Incorrect block count")
            require(all(h.frame//width == i for i, block in enumerate(blocks) for h in block),
                    "Contact emitted in wrong block")
            return [h for block in blocks for h in block]

        hits = render(127)
        frames, indices, impulses = map(list, zip(*target))
        actual = [h.frame for h in hits]
        windows = [(b-a, max(0, a+480-b)) for a, b in zip(frames, frames[1:])]
        observed = list(self.contacts.intervals(tuple(hits), 480))
        error = np.max(abs(np.array([h.impulse_ns for h in hits])-impulses)) if len(hits)==len(target) else 1.
        return dict(contacts=len(hits), ancestry=[h.source for h in hits] == indices,
                    timing=actual == frames and observed == windows, impulse_error_ns=error,
                    blocks_match=hits == render(512),
                    authored_misses=len(target) != len(strokes))
