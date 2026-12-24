"""STR02. Fixed-step point damping and an independent spring pick from rest."""
from hashlib import sha256
import json
import math

from .component_model import RATE, require
from .luthier_landing_study import LandingMeasurement, LandingMode, PROTOCOL


def _step(rhs, t, state, dt):
    """One fourth-order Runge-Kutta step in SI units."""
    def advance(slope, interval):
        return tuple(x+interval*k for x, k in zip(state, slope, strict=True))

    a = rhs(t, state)
    b = rhs(t+dt/2, advance(a, dt/2))
    c = rhs(t+dt/2, advance(b, dt/2))
    d = rhs(t+dt, advance(c, dt))
    return advance((u+2*v+2*w+z for u, v, w, z in zip(a, b, c, d, strict=True)), dt/6)


class LandingContact:
    """One free coordinate with a localized velocity load or spring drive."""
    def land(self, mode: LandingMode, x, v, position):
        shape = math.sin(PROTOCOL['harmonic']*math.pi*position)

        def derivative(t, state):
            q, velocity = state
            local_force = -PROTOCOL['damper_ns_m']*(shape*velocity)
            return velocity, (shape*local_force-mode.stiffness*q)/mode.mass_kg-2*mode.gamma_s*velocity

        dt = 1/(RATE*PROTOCOL['substeps'])
        previous = initial = mode.energy(x, v)
        gain = 0.
        for i in range(PROTOCOL['contact_frames']*PROTOCOL['substeps']):
            x, v = _step(derivative, i*dt, (x, v), dt)
            current = mode.energy(x, v)
            gain = max(gain, current-previous)
            previous = current
        return previous, gain/initial

    def pull(self, mode: LandingMode, speed, feedback):
        def extension(t, state):
            return speed*t-(state[0] if feedback else 0.)

        def derivative(t, state):
            q, v, _ = state
            force = PROTOCOL['pick_stiffness_n_m']*extension(t, state)
            acceleration = (force-mode.stiffness*q)/mode.mass_kg-2*mode.gamma_s*v
            return v, acceleration, force*v

        dt = 1/(RATE*PROTOCOL['substeps'])
        limit = PROTOCOL['release_extension_m']
        state = (0., 0., 0.)
        for i in range(round(.005/dt)):
            t = i*dt
            end = _step(derivative, t, state, dt)
            if extension(t+dt, end) >= limit:
                # Stop the drive at release. A full extra step would add work.
                lo, hi = 0., dt
                for _ in range(36):
                    h = (lo+hi)/2
                    if extension(t+h, _step(derivative, t, state, h)) < limit:
                        lo = h
                    else:
                        hi = h
                return t+hi, _step(derivative, t, state, hi)[2]
            state = end
        raise ValueError('Inconclusive. Missing pick separation')


class LandingTrial:
    def __init__(self, measurement: LandingMeasurement, contact: LandingContact):
        self.measurement, self.contact = measurement, contact

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. STR02 replay mismatch')
        mode = LandingMode(**before['mode'])
        p = PROTOCOL
        cases, picks = [], []
        for row in before['cases']:
            final, gain = self.contact.land(mode, row['x_m'], row['v_m_s'], row['position'])
            delta = final-row['free_j']
            error = abs(final/row['target_j']-1)
            selective = (abs(delta) <= p['node_tolerance']*row['incoming_j']
                         if row['position'] == .5 else error < row['free_error'])
            passed = (selective and error <= p['max_relative_energy_error']
                      and gain <= p['step_gain_tolerance'])
            cases.append(dict(row, final_j=final, delta_j=delta, relative_error=error,
                              max_gain_fraction=gain, passed=passed))
        for row in before['picks']:
            time, work = self.contact.pull(mode, row['speed_m_s'], row['feedback'])
            target = row['target']
            error = max(abs(time/target['time_s']-1), abs(work/target['work_j']-1))
            picks.append(dict(row, time_s=time, work_j=work, delta_s=time-target['time_s'],
                              delta_j=work-target['work_j'], max_relative_error=error,
                              passed=error <= p['max_pick_error']))
        return dict(before, baseline_sha256=sha256(evidence).hexdigest(),
                    contact=type(self.contact).__qualname__, cases=cases, picks=picks,
                    verdict='verified' if all(r['passed'] for r in cases+picks) else 'refuted')
