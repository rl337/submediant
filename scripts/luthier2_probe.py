"""Luthier2 development probes. Mechanical quantities only, no playback or fitting.

Run with PYTHONPATH=src python scripts/luthier2_probe.py. All physical dimensions
are hypotheses. The analytic mobility sweep uses SI units and exp(+jwt).
"""
from dataclasses import replace
import hashlib
import json
import math

import numpy as np

from submediant.component_model import RATE
from submediant.guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from submediant.piano_hammer import PianoHammer


def network(receiver=220., loss=6., spring=120., modes=3, source=220., nearest=False):
    """Mass, stiffness and damping matrices for a shared bridge.

    Body displacement is the sum of mode displacements. Each spring stores
    k*(string - bridge)**2/2. Loss is the receiver viscous rate in 1/s.
    """
    if modes not in (1, 2, 3) or min(source, receiver, loss) <= 0 or spring < 0:
        raise ValueError("Invalid passive network")
    order = np.argsort(np.abs(np.array([225., 360., 800.])-source)) if nearest else np.arange(3)
    indices = np.r_[0, 1, 2+order[:modes]]
    mass = np.array([.003, .003, .04, .025, .02])[indices]
    frequencies = np.array([source, receiver, 225., 360., 800.])[indices]
    rates = np.array([6., loss, 45., 65., 90.])[indices]
    ports = np.column_stack((np.eye(2), -np.ones((2, modes))))
    stiffness = np.diag(mass*(2*np.pi*frequencies)**2) + spring*ports.T@ports
    return np.diag(mass), stiffness, np.diag(mass*rates)


def mobility(hz, **options):
    """Complex port velocity per unit force in m/s/N."""
    mass, stiffness, damping = network(**options)
    s = 2j*np.pi*np.asarray(hz)[..., None, None]
    dynamic = stiffness + s*damping + s*s*mass
    return s*np.linalg.inv(dynamic)[..., :2, :2]


def step_study(center, *, lossless=False, spring=120., block=64):
    """Implicit midpoint with piecewise constant forces, state ordered as x, v."""
    mass, stiffness, damping = network(source=center, receiver=center, spring=spring)
    if lossless:
        damping = np.zeros_like(mass)
    eye = np.eye(len(mass))
    zero = np.zeros_like(mass)
    energy_form = np.block([[stiffness, zero], [zero, mass]])
    left = np.block([[eye, zero], [zero, mass]])
    half = np.block([[zero, eye], [-stiffness, -damping]])/(2*RATE)
    step = np.linalg.solve(left-half, left+half)
    push = np.linalg.solve(left-half, np.vstack((zero, eye))[:, :2]/RATE)
    state = np.zeros(len(step))
    inputs = np.zeros((RATE//10, 2))
    inputs[0] = (1., -.5)
    inputs[32] = (.25, .75)
    work = dissipated = previous = worst = 0.
    for start in range(0, len(inputs), block):
        for force in inputs[start:start+block]:
            following = step@state + push@force
            velocity = (state+following)[len(mass):]/2
            work += force@velocity[:2]/RATE
            dissipated += velocity@damping@velocity/RATE
            stored = following@energy_form@following/2
            worst = max(worst, abs(stored+dissipated-work))
            if not force.any() and stored > previous+1e-18:
                raise ArithmeticError("Unforced energy gain")
            previous = stored
            state = following
    result = dict(center_hz=center, lossless=lossless, spring_n_m=spring,
                  work_j=work, stored_j=stored, dissipated_j=dissipated,
                  worst_balance_j=worst)
    if not lossless:
        hz = np.arange(center-20, center+20.125, .25)
        z = np.exp(2j*np.pi*hz/RATE)[:, None, None]
        response = (np.linalg.inv(z*np.eye(len(step))-step)@push)[:, len(mass):len(mass)+2]
        options = dict(source=center, receiver=center, spring=spring)
        mapped = RATE/np.pi*np.tan(np.pi*hz/RATE)
        mid = (z+1)*response/2
        # Diagnostic only. One center cannot correct every simultaneous register.
        scale = np.tan(np.pi*center/RATE)/(np.pi*center/RATE)
        corrected = mobility(mapped/scale, **options)
        result.update(center_corrected_error=relative(corrected, mobility(hz, **options)),
                      mapped_error=relative(mid, mobility(mapped, **options)),
                      physical_error=relative(mid, mobility(hz, **options)))
    return result


def relative(candidate, reference):
    """Relative L2 error over the entire specified grid."""
    return float(np.linalg.norm(candidate-reference)/np.linalg.norm(reference))


def bridge_study():
    """Separate receiver tuning, loss and modal truncation interventions."""
    rows = []
    peak = abs(mobility(np.arange(190, 900.125, .25))[:, 1, 0]).max()
    for lo, hi in [(190, 260), (190, 900), (340, 380), (780, 820)]:
        hz = np.arange(lo, hi+.125, .25)
        full = mobility(hz)
        drive = full[:, 0, 0]
        rows.append(dict(band_hz=[lo, hi], step_hz=.25,
            peak_relative_db=float(20*np.log10(abs(full[:, 1, 0]).max()/peak)),
            minimum_real_eigenvalue=float(np.linalg.eigvalsh(full.real).min()),
            reciprocity_max=float(abs(full[:, 0, 1]-full[:, 1, 0]).max()),
            transfer_ratio=float(np.linalg.norm(full[:, 1, 0])/np.linalg.norm(drive)),
            damped_drive_change=relative(mobility(hz, loss=120)[:, 0, 0], drive),
            detuned_drive_change=relative(mobility(hz, receiver=250)[:, 0, 0], drive),
            preview_transfer_error=[relative(mobility(hz, modes=n)[:, 1, 0],
                                             full[:, 1, 0]) for n in (1, 2)]))
    return rows


def register_study():
    """Move both strings together while leaving the bridge unchanged."""
    rows = []
    for center in (220., 360., 800.):
        hz = np.arange(center-20, center+20.125, .25)
        def transfer(count, nearest=False):
            return mobility(hz, source=center, receiver=center, modes=count, nearest=nearest)[:, 1, 0]
        full = transfer(3)
        rows.append(dict(center_hz=center, peak_mobility=float(abs(full).max()),
                         nearest_two_error=relative(transfer(2, True), full),
                         two_mode_error=relative(transfer(2), full)))
    return rows


def conditioned(model, seed, string, amount):
    """Stable per-string loss hypothesis. No dependence on event order."""
    if not 0 <= amount <= 1 or string not in range(1, 7):
        raise ValueError("Invalid condition or string")
    if not amount:
        return model
    key = f'luthier2-loss-v1/{seed}/{string}'.encode()
    draw = int.from_bytes(hashlib.sha256(key).digest()[:4], 'big')/2**32
    return replace(model, fundamental_t60_seconds=model.fundamental_t60_seconds /
                   (1+amount*(.1+.4*draw)))


def guitar_study():
    """Compare fixed hardware with fractional pickup placement and seeded loss."""
    model = GuitarPhysicsModel()
    compiler = GuitarPhysicsCompiler()
    rows = []
    for fret in (0, 5, 12):
        scale = 2**(fret/12)
        fixed = replace(model, pickup_fraction=model.pickup_fraction*scale,
                        pickup_width=model.pickup_width*scale)
        def coefficients(candidate):
            return np.array([m.velocity_coefficient for m in compiler.modes(candidate, 40+fret)])
        rows.append(dict(fret=fret, coefficient_change=relative(coefficients(fixed), coefficients(model))))
    return dict(placements=rows, seed=17, loss_amount=.5,
                t60_seconds=[math.log(1000)/compiler.modes(
                    conditioned(model, 17, i, .5), pitch)[0].gamma
                    for i, pitch in enumerate(model.tuning, 1)])


def contact(hammer, hz, velocity, factor):
    """Unshifted, reflection-free counterpart of PianoHammer at variable step."""
    mass, stiffness = hammer.effective_parameters(hz)
    impedance = hammer.tension_n/(2*hammer.speaking_length(hz)*hz)
    rate = RATE*factor
    speed = .25+3.7*velocity
    compression = 0.
    pressure = []
    released = False
    for _ in range(rate//70):
        force = stiffness*max(compression, 0.)**hammer.felt_exponent
        pressure.append(force)
        speed -= force/mass/rate
        compression += (speed-force/(2*impedance))/rate
        if compression <= 0 and speed < 0:
            released = True
            break
    return released, np.pad(pressure, (0, (-len(pressure)) % factor)).reshape(-1, factor).mean(axis=1)


def hammer_study():
    """Common causal sample bins. The 64x comparator is numerical, not truth."""
    hammer = PianoHammer()
    rows = []
    for hz in (110., 440., 1760.):
        for velocity in (.25, .9):
            native = hammer.contact_force_newtons(hz, velocity, False)
            released, baseline = contact(hammer, hz, velocity, 4)
            np.testing.assert_allclose(baseline, native, atol=1e-10)
            ref_release, ref = contact(hammer, hz, velocity, 64)
            for factor in (1, 4, 8, 16, 32):
                trial_release, trial = (released, native) if factor == 4 else contact(hammer, hz, velocity, factor)
                length = max(len(trial), len(ref))
                rows.append(dict(hz=hz, velocity=velocity, rate_hz=RATE*factor,
                    released=trial_release, reference_released=ref_release,
                    final_bin_fraction=float(trial[-1]/trial.max()),
                    force_error=relative(np.pad(trial, (0, length-len(trial))),
                                         np.pad(ref, (0, length-len(ref)))),
                    impulse_error=abs(float(trial.sum()/ref.sum()-1))))
    return rows


if __name__ == '__main__':
    print(json.dumps(dict(protocol='luthier2-mechanics-v2',
                          steps=[step_study(f) for f in (220., 360., 800.)]+[
                              step_study(220., lossless=True), step_study(220., spring=0.)],
                          bridge=bridge_study(),
                          registers=register_study(), guitar=guitar_study(), hammer=hammer_study()), indent=2, allow_nan=False))
