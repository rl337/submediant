"""External Voc observations and independent pressure and delay controls."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.linalg import expm

from submediant.component_model import require
from submediant.tract_motion import (ClosurePressure, MouthMotion, MouthState, TractPath,
                                     VocalBranch)


def pocket_energy(area):
    # Two equal half-compliances joined through a finite conductance.
    system = np.array([[-4050., 4000., 50.], [4000., -4000.-1000.*area, 0.],
                       [0., 0., 0.]])
    return expm(.04*system)[1, 2]**2


def sweep_control(hz):
    frames = np.arange(48000)
    phase = 2*np.pi*hz/24000
    delay = 12+2.3*np.sin(2*np.pi*frames/2400)
    wave = np.sin(phase*frames)
    perfect = .5*(np.sin(phase*(frames-delay))+np.sin(phase*(frames-delay-6)))
    return wave, delay, perfect


def power(signal):
    return np.mean(signal[-24000:]**2)


def spurs(signal):
    spectrum = np.fft.rfft(signal[-24000:])/24000
    unwanted = np.abs(np.arange(spectrum.size)-1000) > 200
    return np.sum(np.abs(spectrum[unwanted])**2)


def voc_targets():
    fixture = Path(__file__).parents[1]/'fixtures/tracts/voc_release.txt'
    require(sha256(fixture.read_bytes()).hexdigest() ==
            '88c6db5f5ccc60d319ce10558d253d27e8bb93d4f78c1ed0ad0cd8f6b1448e7a',
            'Voc reference changed')
    return np.loadtxt(fixture)


def history_control():
    return np.array([[36, 1.18, .05], [36, .86, .09], [36, .54, .13],
                     [36, .22, .17], [36, 0., .21], [36, 0., .25],
                     [36, .16, .234], [36, .32, .218], [36, .48, .202]])


OBSERVATIONS = {
    'length_sweep': ('suppression_db', 'notch_db', 'blended_db', 'ideal_error'),
    'carry_mouth': ('history', 'split', 'reset', 'release'),
    'vent_burst': ('energy_error', 'margin', 'unexpected'),
    'branch_release': ('onset', 'energy_error', 'held', 'vented'),
}


class TractsActions:
    def __init__(self, path: TractPath, mouth: MouthMotion, pressure: ClosurePressure,
                 branch: VocalBranch):
        self.path, self.mouth, self.pressure, self.branch = path, mouth, pressure, branch

    def length_sweep(self):
        suppression, notch, errors = [], [], []
        for mix in (0., .25):
            levels = []
            for hz in (1000, 2000):
                wave, delay, ideal = sweep_control(hz)
                args = wave, delay*340/24000, 24000, 6*340/24000, ((700, 2), (2050, 2)), mix
                smooth = self.path.render(*args)
                levels.append(power(smooth))
                if not mix:
                    errors.append(np.sqrt(power(smooth-ideal)))
                if hz == 1000:
                    coarse = self.path.render(*args, interpolate=False)
                    suppression.append(10*np.log10(spurs(coarse)/max(spurs(smooth), 1e-30)))
            notch.append(10*np.log10(levels[0]/max(levels[1], 1e-30)))
        return dict(suppression_db=min(suppression), notch_db=notch[0], blended_db=notch[1],
                    ideal_error=max(errors))

    def carry_mouth(self):
        initial = MouthState(36, 1.5, .01)
        goals = [MouthState(36, 0., .30)]*6+[initial]*3

        def run(state, sequence):
            trace, releases = [], []
            for goal in sequence:
                state, release = self.mouth.step(state, goal, 512/48000)
                trace.append((state.position, state.diameter, state.velum))
                if release is not None:
                    releases.append(release)
            return state, trace, releases

        _, full, vents = run(initial, goals)
        mid, start, _ = run(initial, goals[:6])
        _, stop, _ = run(mid, goals[6:])
        _, reset, _ = run(initial, goals[6:])
        # Move the sealed constriction before reopening.
        moved = [MouthState(i, 0., .01) for i in (36, 36, 36, 36, 36, 34, 35)]
        _, _, positions = run(initial, moved+[initial]*3)
        return dict(history=np.max(abs(np.array(full)-history_control())),
                    split=np.max(abs(np.array(full)-np.array(start+stop))),
                    reset=np.max(abs(np.array(stop)-np.array(reset))),
                    release=int(positions == [35] and not vents))

    def vent_burst(self):
        def observe(area, closed=True):
            controls = [(closed, area, .04), (False, area, .01), (False, area, .01)]
            return self.pressure.release(controls, 25., 500.)

        sealed, = observe(0.)
        errors, margins = [], []
        for area in (.02, .06, .12):
            expected = pocket_energy(area)/pocket_energy(0.)
            value, = observe(area)
            errors.append(abs(value/sealed-expected))
            margins.append(min(1-expected, abs(float(area < .05)-expected))-errors[-1])
        return dict(energy_error=max(errors), margin=min(margins), unexpected=len(observe(.01, False)))

    def branch_release(self):
        onsets, errors = [], []
        for row, vent in zip(voc_targets(), (.01, .01, .01, .30), strict=True):
            blocks = int(row[0])
            y = self.branch.response(36, vent, blocks, 48000)
            indices = np.flatnonzero(y)
            onset = indices[0] if indices.size else -1
            onsets.append(abs(onset-row[1]))
            levels = (y[-512:].reshape(4, 128)**2).sum(axis=1)
            if vent == .01:
                errors.append(np.max(abs(levels/row[2:]-1)))
        return dict(onset=max(onsets), energy_error=max(errors[:2]), held=errors[2],
                    vented=sum(levels))
