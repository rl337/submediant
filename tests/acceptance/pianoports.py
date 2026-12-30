"""Prescribed load and independently observed bridge and microphone controls."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.felt_contact import WirePatch
from submediant.piano_ports import PatchWork, PortTransfer


OBSERVATIONS = {
    'force_patch': ('cases', 'error', 'change', 'drop_db'),
    'impulse_pressure': ('cases', 'error_pa', 'frames'),
    'receiver_taps': ('bins', 'error', 'product', 'changed', 'motion_db', 'output_db'),
}


def captures():
    path = Path(__file__).parents[1]/'fixtures/pianoports/observations.npz'
    require(sha256(path.read_bytes()).hexdigest() ==
            'f440edc5d366e392f1b6b09e6904f6c53beb8fce2fc0243f098219e0e058da90',
            'Piano measurements changed')
    return np.load(path, allow_pickle=False)


class PianoportsActions:
    def __init__(self, patch: PatchWork, transfer: PortTransfer):
        self.patch, self.transfer = patch, transfer

    def force_patch(self, *, pitch: int):
        with captures() as data:
            force = data['force']
            targets = data['energies'][(82, 131).index(pitch)]
        errors, changes, upper = [], [], []
        for width, target in zip((0., .02, .04), targets, strict=True):
            sums = []
            for count in (48, 96, 192):
                modes = pitch*np.arange(1, count+1)
                wire = WirePatch(tuple(modes), .004, .13, width)
                work = self.patch.energies(wire, force.copy(), 192000)
                require(work.shape == modes.shape and (work >= 0).all(), 'Missing modes')
                errors.append(abs(work-target[:count]).sum()/target[:count].sum())
                sums.append(np.array([work.sum(), work[modes >= 2000].sum()]))
                require(sums[-1][1] > 0, 'Missing upper work')
            changes.extend(abs(sums[-2]/sums[-1]-1))
            upper.append(sums[-1][1])
        return dict(cases=len(errors), error=max(errors), change=max(changes),
                    drop_db=10*np.log10(upper[0]/upper[-1]))

    def receiver_taps(self):
        with captures() as data:
            taps = data['taps']
        errors, products, motion = [], [], []
        a = 1-np.exp(-2*np.pi*1080/48000)
        for key in taps:
            responses = []
            for bank, treble in zip(key, (1., .45), strict=True):
                for row, hz in zip(bank, (187.5, 375, 750, 1500, 3000), strict=True):
                    low = a/(1-(1-a)*np.exp(-2j*np.pi*hz/48000))
                    expected = treble+(1-treble)*low
                    for side in (0, 1):
                        impulse, velocity, pressure, output = row[[0, 1, 2+side, 4+side]]
                        force = impulse*48000  # Convert the board kick to frame-average newtons.
                        transfer = self.transfer.separate(force, velocity, pressure, output, floor=1e-12)
                        errors.append(abs(transfer.output_per_pressure-expected))
                        prediction = (transfer.mobility*transfer.pressure_per_velocity
                                      *transfer.output_per_pressure*force)
                        products.append(abs(prediction/output-1))
                        responses.append(transfer.mobility)
            motion.append(responses)
        return dict(bins=len(errors), error=max(errors), product=max(products),
                    changed=int(np.count_nonzero(taps[:, 0, :, :4] != taps[:, 1, :, :4])),
                    motion_db=np.ptp(20*np.log10(np.abs(motion)), axis=0).max(),
                    output_db=np.ptp(20*np.log10(abs(taps[:, 0, :, 4])), axis=0).max())

    def impulse_pressure(self, *, rates_hz: list):
        errors = []
        frames = 0
        for rate in rates_hz:
            # Two signed paths at fixed physical delays. Accumulate their
            # contributions independently of the measured impulse replay.
            drive = np.array([.5, -.25, 0., .75])
            response = np.zeros(rate//500 + 1)
            expected = np.zeros(len(response)+len(drive)-1)
            for delay, gain in ((rate//1000, 320.), (rate//500, -80.)):
                response[delay] = gain*(-.002)
                expected[delay:delay+len(drive)] += gain*drive/rate
            actual = self.transfer.radiate(drive, rate, impulse_ns=-.002, pressure_pa=response)
            errors.append(max(abs(actual-expected)))
            frames += len(actual)
        return dict(cases=len(errors), error_pa=float(max(errors)), frames=frames)
