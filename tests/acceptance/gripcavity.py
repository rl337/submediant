"""Controls for ringing bodies, moving grips and aperture loss."""
from hashlib import sha256
import json
from math import exp, pi, sqrt, tau
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.signal import freqz

from submediant.component_model import require
from submediant.grip_cavity import MovingGrip, RoofCavity, TineBody, TineResponse, VentedBlock


def grip_control(time, loss):
    return np.array([energy*exp(-2*loss*quad(
        lambda t: (a+(b-a)*t/.08)**2, 0., time)[0])
        for energy, a, b in zip((1., .7, .4), (1., .2, -.3), (.1, .4, .9))])


def roof_control(volume):
    # Squared angular frequency roots from trace and determinant.
    roof = (520*tau)**2
    air = 141120/volume
    plug = air*.0002**2/.00007
    return np.sqrt(np.sort(np.roots([1., -(roof+plug+air*.003**2/.005), roof*plug])))/tau


def cover_control(cover):
    cutoff = 400*2**(5.49*(1-cover)**1.5)
    ratio = np.tan(pi*5000/44100)/np.tan(pi*cutoff/44100)
    gain = (1-.5*cover)/abs(1-ratio**2+1j*ratio/(.707+1.5*cover))
    return 210*sqrt(1-.9*cover), 20*np.log10(gain)


def tine_drive():
    time = np.arange(2048)/44100
    return (sum(a*np.sin(tau*time*f) for f, a in zip((196, 1210, 4120), (.4, .2, .1)))
            * np.exp(-12*time)).astype('<f4')


def measure(trace):
    result = []
    for frames, y in zip(np.split(np.arange(2048), 4), np.split(trace, 4)):
        tones = [np.mean(y*np.exp(-1j*tau*f*frames/44100)) for f in (196, 1210, 4120)]
        result.append([np.linalg.norm(y)/sqrt(len(y)), *np.real(tones), *np.imag(tones)])
    return np.array(result)


OBSERVATIONS = {
    'cowbell_sweep': ('error_mj', 'fade_gap', 'release'),
    'resize_cavity': ('error_hz', 'spacing', 'shift', 'vented'),
    'cover_response': ('pole_error', 'gain_error', 'fall_hz', 'loss_db', 'board'),
    'tine_projection': ('relative', 'held', 'wrong_cover'),
}


def box():
    return TineBody(210., ((460., 5., .9), (1120., 6., .4), (2700., 6., .18)), .58, 6500.)


class GripCavityActions:
    def __init__(self, grip: MovingGrip, block: VentedBlock, tine: TineResponse):
        self.grip, self.block, self.tine = grip, block, tine

    def cowbell_sweep(self):
        initial = np.array([1., .7, .4])
        energy = initial
        errors, gaps = [], []
        path = ([1., .2, -.3], [.55, .3, .3], [.1, .4, .9])
        for i in range(2):
            energy = self.grip.remaining(energy, path[i], path[i+1], .04, 30.)
            target = grip_control((i+1)*.04, 30.)
            errors.append(max(abs(energy-target)))
            fade = initial*target.sum()/initial.sum()
            gaps.append(max(abs(energy-fade))/target.sum())
        released = self.grip.remaining(initial, path[0], path[2], .08, 0.)
        return dict(error_mj=max(errors), fade_gap=min(gaps), release=max(abs(released-initial)))

    def resize_cavity(self):
        poles, errors, vented = [], [], []
        for volume in (200e-6, 350e-6, 500e-6):
            body = RoofCavity(.005, 520., .003, .00007, .0002, volume)
            hz = self.block.frequencies(body, 141120.)
            bare = self.block.frequencies(body, 0.)
            poles.append(hz)
            errors.append(max(abs(hz-roof_control(volume))))
            vented.append(len(bare) == 1 and abs(bare[0]-520.) < 1e-7)
        return dict(error_hz=max(errors), spacing=min(min(520-low, high-520) for low, high in poles),
                    shift=-np.diff(poles, axis=0).max(), vented=all(vented))

    def cover_response(self):
        board = TineBody(0., ((380., 3., .55),), 1., 0.)
        drive = tine_drive()
        base = self.tine.render(board, drive, 44100, 0.)
        frequencies, gains, targets, solid = [], [], [], []
        for cover in (0., .5, 1.):
            port = self.tine.opening(box(), cover, 44100)
            _, transfer = freqz(port.numerator, port.denominator, worN=[5000.], fs=44100)
            frequencies.append(port.air_hz)
            gains.append(20*np.log10(abs(transfer[0])))
            targets.append(cover_control(cover))
            actual = self.tine.render(board, drive, 44100, cover)
            solid.append(self.tine.opening(board, cover, 44100).air_hz == 0.
                         and np.array_equal(actual, base) and np.any(actual))
        delta = np.abs(np.column_stack((frequencies, gains))-targets)
        return dict(pole_error=delta[:, 0].max(), gain_error=delta[:, 1].max(),
                    fall_hz=frequencies[0]-frequencies[-1], loss_db=gains[0]-gains[-1],
                    board=all(solid))

    def tine_projection(self):
        raw = (Path(__file__).resolve().parents[1]/'fixtures/gripcavity/body.json').read_bytes()
        require(sha256(raw).hexdigest() ==
                'cde52915d0c8e8b305c67d21512df8a783b11984ed52806523398abde5bdb92e',
                'Changed body reference')
        target = np.array(json.loads(raw))
        observed = np.array([measure(self.tine.render(box(), tine_drive(), 44100, cover))
                             for cover in (0., .5, 1., .73)])
        scale = np.linalg.norm(target, axis=2)
        errors = np.linalg.norm(observed-target, axis=2)/scale
        wrong = np.linalg.norm(observed[0]-target[-1], axis=1)/scale[-1]
        return dict(relative=errors[:-1].max(), held=errors[-1].max(), wrong_cover=min(wrong))
