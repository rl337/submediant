"""Two-axis bridge observations on independent PMS and Pajupilli inputs."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from submediant.string_ports import BridgeTransfer


OBSERVATIONS = {
    'bridge_clock': ('event_error', 'error', 'delayed_error'),
    'guitar_ports': ('body_error', 'reversal', 'immediate', 'pickup_error', 'support', 'changed'),
}


def taps():
    path = Path(__file__).parents[1]/'fixtures/stringports/taps.npz'
    if sha256(path.read_bytes()).hexdigest() != 'f903909752ff774fd85ea6aaa40f5912e2312094a7c37c3b81abdbeea9522734':
        raise ValueError('Changed string measurements')
    return np.load(path)


def relative(x, target):
    return float(np.linalg.norm(x-target)/np.linalg.norm(target))


def pickup(model, mode, key):
    # Independent numerical projection of the pluck profile and aperture.
    x, w = np.polynomial.legendre.leggauss(48)
    u = (x+1)/2
    phase = np.pi*mode.harmonic
    p = model.pluck_fraction
    pluck = w @ (u*(p*np.sin(phase*p*u)+(1-p)*np.sin(phase*(1-(1-p)*u))))
    aperture = w @ np.sin(phase*(model.pickup_fraction+.5*model.pickup_width*x))/2
    omega = 2*np.pi*mode.frequency_hz
    base = 2*np.pi*440*2**((key-69)/12)
    return -pluck*aperture*(omega**2+mode.gamma**2)/(omega*base)*model.output_scale


class StringportsActions:
    def __init__(self, bridge: BridgeTransfer, compiler: GuitarPhysicsCompiler):
        self.bridge = bridge
        self.compiler = compiler

    def bridge_clock(self):
        errors, shifts, offsets = [], [], []
        with taps() as archive:
            for frame, case in zip((240, 324), archive['harp'], strict=True):
                response = self.bridge.response(archive['kernel'], case[:, :2].T)
                events = self.bridge.events(case[:, 3:].T)
                offsets.extend(abs(t-frame) for t in events)
                errors.append(relative(response, case[:, 2]))
                shifts.append(relative(np.r_[0., response[:-1]], case[:, 2]))
        return dict(event_error=max(offsets), error=max(errors), delayed_error=min(shifts))

    def guitar_ports(self):
        model = GuitarPhysicsModel()
        errors, reversals, gains, pickup_errors = [], [], [], []
        with taps() as archive:
            body = archive['guitar']
            kernels = body[:2, 0, :, 2]
            for positive, negative in body:
                reversals.append(relative(-negative[:, 2], positive[:, 2]))
            for case in body[2]:
                errors.append(relative(self.bridge.response(kernels, case[:, :2].T), case[:, 2]))
            for key in (47, 58):
                modes = self.compiler.modes(model, key)[:8]
                gains.append([m.velocity_coefficient for m in modes])
                pickup_errors.extend(abs(m.velocity_coefficient-pickup(model, m, key)) for m in modes)
            kernel = self.compiler.electrical_kernel(model)
            changed = max(np.max(abs(gains-archive['signed'])), np.max(abs(kernel-archive['electrical'])))
        return dict(body_error=max(errors), reversal=max(reversals),
                    immediate=bool((body[:, :, 0, 2] != 0).all()),
                    pickup_error=max(pickup_errors),
                    support=len(kernel) if (kernel > 0).all() else 0, changed=changed)
