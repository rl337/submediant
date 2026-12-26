"""Observe contact and modal energy independently of the injected dynamics."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from submediant.component_model import require
from submediant.percussion_transfer import DrumMode, PlateTransfer, WireCoupling, WireLink


OBSERVATIONS = {
    'wire_buzz': ('onset_frame', 'duty', 'work_uj', 'peak_m', 'onset_error_s', 'duty_error'),
    'plate_exchange': ('target_bin', 'linear_rms', 'trial_rms', 'error_ratio',
                       'peak_offset', 'max_step_gain'),
}
RATE = 96000
PLATE = Path(__file__).resolve().parents[1] / 'fixtures/percussion/ness-plate.txt'


def _contact(link, head, wire, velocity):
    require(all(a.shape == (3840,) and np.isfinite(a).all() for a in (head, wire, velocity)),
            'Invalid contact trace')
    force = link.contact_n_m * np.maximum(head - wire - link.gap_m, 0.)
    hits = np.flatnonzero(force)
    return (int(hits[0]) if hits.size else -1, hits.size / force.size,
            float(np.sum(abs(force * velocity)) / RATE), float(np.max(abs(wire))))


def _reference(link, tom_speed, head_speed, step):
    modes = (link.tom, link.head, link.wire)
    masses = np.array([mode.mass_kg for mode in modes])
    freq2 = (2*np.pi*np.array([mode.hz for mode in modes]))**2

    def derivative(_, z):
        tom, head, wire = z[:3]
        transfer = link.link_n_m * (tom - head)
        contact = link.contact_n_m * max(head - wire - link.gap_m, 0.)
        force = np.array([-transfer, transfer-contact, contact])
        return np.concatenate((z[3:], force/masses - z[:3]*freq2 - link.loss_per_s*z[3:]))

    answer = solve_ivp(derivative, (0., .04), [0., 0., 0., tom_speed, head_speed, 0.],
                       method='DOP853', max_step=step, t_eval=np.arange(3840)/RATE,
                       atol=1e-11, rtol=1e-8)
    require(answer.success, 'Unresolved wire reference')
    return _contact(link, answer.y[1], answer.y[2], answer.y[5])


def _benchmark(speed):
    # Simulator output and regeneration procedure in docs/inspiration/luthier2-crash.md.
    raw = PLATE.read_bytes()
    require(sha256(raw).hexdigest() ==
            '14f458d61be1abb4cc967ebcc7dc2ce5eb5747b69c09550c70d87dc46d253e8a',
            'NESS fixture mismatch')
    lines = raw.splitlines()
    modes = np.loadtxt(lines[:3])[[0, 2]]
    forces = np.loadtxt(lines[3:7])
    rows = np.loadtxt(lines[7:])
    group = rows[rows[:, 1] == speed]
    require(group.shape == (3, 33) and group[:, 0].tolist() == [96000, 192000, 384000]
            and np.all(group[:, -1] == 0) and np.all(forces[:, 1] == 0), 'Missing NESS observation')
    curves = group[:, 2:-1]
    target = curves[-1]
    require(target.max() > 0 and target.argmax() > 0, 'No delayed transfer')
    changes = np.linalg.norm(np.diff(curves, axis=0), axis=1) / np.linalg.norm(target)
    require(changes[1] < min(changes[0], .01), 'Unresolved NESS reference')
    return modes, forces[:, [0, 2]], target


class TransferActions:
    def __init__(self, wire: WireCoupling, plate: PlateTransfer):
        self.wire, self.plate = wire, plate

    def wire_buzz(self, *, wire_hz: int, head_m_s: float, tom_m_s: float, link_n_m: float):
        link = WireLink(DrumMode(.04, 140.), DrumMode(.03, 180.), DrumMode(.002, wire_hz),
                        24., .000025, 4000., link_n_m)
        coarse, target = [_reference(link, tom_m_s, head_m_s, step) for step in (.0002, .0001)]
        active = head_m_s > 0 or link_n_m > 0
        require(all((row[0] >= 0) == active for row in (coarse, target))
                and abs(coarse[0]-target[0])/RATE <= .00005 and abs(coarse[1]-target[1]) <= .002,
                'Unresolved contact reference')
        trace = self.wire.solve(link, tom_m_s, head_m_s, RATE, 3840)
        onset, duty, work, peak = _contact(link, *trace)
        if not active:
            require(not np.any(trace[2]), "Disconnected wire velocity")
        return dict(onset_frame=onset, duty=duty, work_uj=work*1e6, peak_m=peak,
                    onset_error_s=abs(onset-target[0])/RATE, duty_error=abs(duty-target[1]))

    def plate_exchange(self, *, speed: float):
        modes, probes, target = _benchmark(speed)
        # Independent linear modes leave the unseeded mode exactly at rest.
        linear_rms = float(np.sqrt(np.mean(target**2)))
        pair = self.plate.fit(tuple(modes[:, 0]), tuple(modes[:, 1]), probes)
        motion = self.plate.release(pair, speed, RATE, 14400)
        require(motion.shape == (14401, 4) and np.isfinite(motion).all()
                and np.array_equal(motion[0], [0., 0., speed, 0.]), 'Invalid plate trajectory')
        x, y, u, v = motion.T
        k, l = modes[:, 0]**2
        upper = (l*y*y + v*v)/speed**2
        curve = upper[:-1].reshape(30, 480).mean(axis=1)
        a, b, c, d, e = pair.potential
        strain = a*x**4 + b*x**3*y + c*x*x*y*y + d*x*y**3 + e*y**4
        total = (k*x*x + l*y*y + u*u + v*v + 2*strain)/speed**2
        error = float(np.sqrt(np.mean((curve-target)**2)))
        return dict(target_bin=int(target.argmax()), linear_rms=linear_rms, trial_rms=error,
                    error_ratio=error/linear_rms, peak_offset=int(abs(curve.argmax()-target.argmax())),
                    max_step_gain=float(np.diff(total).max()))
