"""External string commands, signed pluck forces and numerical release controls."""
import numpy as np

from submediant.string_release import (BridgeAttack, BridgeMode, CourseTransfer, CrownRelease,
                                       ForcePulse, PluckObservation, StringJunction)


OBSERVATIONS = {
    'crown_commands': ('rows', 'duration_error', 'decay_error', 'loss_error', 'shortening'),
    'bridge_contacts': ('rows', 'impulse_error', 'centroid_error', 'weak_board', 'weak_nail'),
    'pick_tipping': ('rows', 'reaction_error', 'imbalance', 'path_error'),
    'course_landing': ('rows', 'frequency_error', 'amplitude_error', 'energy_error'),
}


def triangle(position, modes):
    # Unit peak, piecewise straight initial displacement. Differentiate in
    # space spectrally to normalize the envelope to 1/n instead of 1/n².
    x, w = np.polynomial.legendre.leggauss(32)
    projection = np.zeros(len(modes))
    for a, b in ((0, position), (position, 1)):
        u = a+(x+1)*(b-a)/2
        height = np.minimum(u/position, (1-u)/(1-position))
        projection += (b-a)*np.sin(np.pi*np.outer(modes, u))@(height*w)
    return projection*(np.pi**2/2)*position*(1-position)*modes


class ReleasesActions:
    def __init__(self, attack: BridgeAttack, courses: CourseTransfer,
                 junction: StringJunction, crown: CrownRelease):
        self.attack, self.courses = attack, courses
        self.junction, self.crown = junction, crown

    def crown_commands(self, *, trials):
        decay, loss, edges, measured = [], [], [], []
        for speed, caps, normal, crossing, start, end in trials:
            trace = self.crown.commands(48000, 42., 42.+np.arange(1, 513)/512, speed)
            ref = np.tile(normal, (512, 1))
            ref[start:end] = crossing
            span = np.flatnonzero(trace.high_loss[:, 0] > normal[0]+.04)
            edges.append(max(abs(span[0]-start), abs(span[-1]+1-end)) if span.size else 512)
            loss.append(abs(trace.high_loss-ref).max())
            decay.append(abs(np.array(trace.decay_s)-caps).max())
            measured.append(trace.decay_s)
        return dict(rows=len(trials), duration_error=int(max(edges)), decay_error=float(max(decay)),
                    loss_error=float(max(loss)), shortening=float(min(np.subtract(*measured))))

    def bridge_contacts(self, *, trials):
        impulses, centroids, board, nail = [], [], [], []
        for length, peak, targets in trials:
            pull = np.zeros(960)
            pull[:length] = peak*np.sin(np.pi*np.arange(length)/length)
            unload = ForcePulse(length, 24, -.0001)
            strike = ForcePulse(length, 2, .00004)
            observed = []
            for pulses, (impulse, hz) in zip(((), (unload,), (strike,), (unload, strike)),
                                              targets, strict=True):
                result = self.attack.trace(BridgeMode(.02, 220, 25), 48000, pull, pulses)
                impulses.append(abs(result.impulse_ns-impulse))
                centroids.append(abs(result.centroid_hz-hz))
                observed.append(result.centroid_hz)
            board.append(abs(observed[1]-observed[0]))
            nail.append(abs(observed[2]-observed[0]))
        return dict(rows=len(impulses), impulse_error=max(impulses), centroid_error=max(centroids),
                    weak_board=min(board), weak_nail=min(nail))

    def pick_tipping(self, *, gaps, expected, paths):
        errors, imbalance, delays = [], [], []
        zero = np.zeros(len(gaps))
        for a, b, sign in ((gaps, zero, 1), (zero, gaps, -1)):
            f, g = self.junction.reaction(a, b, 2, 1, .1)
            errors.extend(abs(g-sign*np.array(expected)))
            errors.extend(abs(f+sign*np.array(expected)))
            imbalance.extend(abs(f+g))
        for pos, nut, bridge in paths:
            a, b = self.junction.return_delays(120, pos)
            delays.extend([abs(a-nut), abs(b-bridge), abs(a+b-240)])
        return dict(rows=len(imbalance), reaction_error=float(max(errors)),
                    imbalance=float(max(imbalance)), path_error=float(max(delays)))

    def course_landing(self, *, courses, shifts):
        n = np.arange(1, 9)
        observations = []
        for x in (.25, .2):
            raw = triangle(x, n)
            raw[np.isclose(n*x, np.round(n*x))] = .01  # unresolved residual at a node
            observations.append(PluckObservation(x, tuple(raw)))
        recovered = self.courses.recover(tuple(observations), .05)
        amplitude, frequency, energy = [], [], []
        for course in courses:
            for shift in shifts:
                f, before = self.courses.transfer(recovered, .31, course, shift, .5, 20., 0.)
                landed, after = self.courses.transfer(recovered, .31, course, shift, .5, 20., .03)
                ref = course*n*np.exp(np.log(2)*shift/12)
                frequency.extend([abs(f-ref).max(), abs(landed-ref).max()])
                amplitude.append(abs(before-triangle(.31, n)).max())
                energy.append(abs((after/before)**2-np.where(n % 2, np.exp(-1.2), 1.)).max())
        return dict(rows=len(energy), amplitude_error=float(max(amplitude)),
                    frequency_error=float(max(frequency)), energy_error=float(max(energy)))
