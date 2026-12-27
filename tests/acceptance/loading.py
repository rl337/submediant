"""Uncoupled decay, scalar impedance elimination and direct bank controls."""
from hashlib import sha256
from math import tau
from pathlib import Path

import numpy as np

from submediant.bridge_loading import (ElasticLink, LowPass, ModalLoad, ParallelLane,
                                       ParallelResponse, ResonantMode)
from submediant.luthier_bridge import BridgeAssembler, PartialPort
from submediant.component_model import require
from submediant.guitar_scale import BridgeLoad, BridgeMode, StringCourse


def pole_reference(body_hz):
    course = StringCourse(.65, .004, .0004, 2e11, .002)
    body = BridgeMode(body_hz, .05, 80., (.65, 0., 0., 0., 0., 0.))
    scalar = BridgeLoad((body,)).decay(course, 0, 0, 1, 220.)
    string = [1., 2., (tau*220)**2]
    support = [1., tau*body_hz/80, (tau*body_hz)**2]
    determinant = np.convolve(string, support)
    shear = .65*.004*(tau*220)**2*.65/np.pi
    determinant[-1] -= shear**2/(.004*.65/2*.05)
    roots = np.roots(determinant)
    positive = roots[roots.imag > 0]
    return body, scalar, positive[np.argsort(positive.imag)]


def branches(long, raised):
    if long:
        return tuple(((230., 2.), (215., 40. if i == raised else 2.)) for i in range(2))
    return () if raised is None else (((221., 40. if raised else 2.),),)


def eliminate(hz, paths):
    # Each child presents its own impedance in series with its connecting spring.
    s = 1j*tau*hz
    spring = 100/s

    def impedance(f, loss):
        return .001*(s+2*loss+(tau*f)**2/s)

    load = impedance(220, 2)
    ratios = []
    for path in paths:
        child = 0.
        chain = []
        for mode in reversed(path):
            child += impedance(*mode)
            ratio = spring/(spring+child)
            chain.insert(0, ratio)
            child *= ratio
        load += child
        ratios.extend(np.cumprod(chain))
    return np.array([1., *ratios])/load


def capture():
    path = Path(__file__).resolve().parents[1]/'fixtures/loading/bank.npy'
    require(sha256(path.read_bytes()).hexdigest() ==
            'cd929fefff8c5ac220b4a036d678e48b8b1f30b2166ab30787fa52767e3e6bcf',
            'Changed bank capture')
    rows = np.load(path)
    require(rows.shape == (6, 1540) and np.isfinite(rows).all() and
            (rows[:, :4] == rows[0, :4]).all(), 'Incomplete controls')
    return rows[0, :4], rows[:, 4:].reshape(2, 3, 1536)


def relative(signal, target):
    return np.linalg.norm(signal-target)/np.linalg.norm(target)


OBSERVATIONS = {
    'sweep_load': ('hz_error', 'loss_error', 'split_hz', 'departure_hz', 'duplicate_loss',
                   'misses', 'scalar_peak'),
    'damp_receiver': ('mobility', 'power', 'damped', 'detached', 'isolation'),
    'exchange_branches': ('mobility', 'power', 'damped', 'swap'),
    'restore_bank': ('suffix', 'silence', 'running', 'paused', 'wrong_clock', 'blocks'),
}


class LoadingActions:
    def __init__(self, network: ModalLoad, assembler: BridgeAssembler, bank: ParallelResponse):
        self.network, self.assembler, self.bank = network, assembler, bank

    def sweep_load(self):
        errors, departures = [], []
        for hz in range(200, 241, 5):
            body, scalar, expected = pole_reference(hz)

            def poles(loss):
                port = PartialPort(220., .0013, loss, .65, 1, .65)
                return self.network.poles(self.assembler.partials((port,), body))

            actual = poles(1.)
            require(actual.shape == (2,), 'Missing oscillatory pole')
            errors.extend(actual-expected)
            departures.append(min(abs(actual.imag/tau-220)))
            if hz == 220:
                split = (actual[1]-actual[0]).imag/tau
                departure = departures[-1]
                duplicate = actual.real.mean()-poles(1+scalar).real.mean()
                peak = scalar
        return dict(hz_error=max(abs(np.imag(errors)))/tau, loss_error=max(abs(np.real(errors))),
                    split_hz=split, departure_hz=departure, duplicate_loss=duplicate,
                    misses=sum(np.array(departures) > 1), scalar_peak=peak)

    def _sweep(self, long):
        velocities, errors, power = [], [], []
        for raised in (None, 0, 1):
            paths = branches(long, raised)
            modes, links = [ResonantMode(220., .001, 2.)], []
            for path in paths:
                parent = 0
                for frequency, loss in path:
                    links.append(ElasticLink(parent, len(modes), 100.))
                    modes.append(ResonantMode(frequency, .001, loss))
                    parent = len(modes)-1
            system = self.network.assemble(tuple(modes), tuple(links))
            traces = []
            for hz in (210, 220, 230):
                velocity = system.mobility(hz)[:, 0]
                errors.append(max(abs(velocity-eliminate(hz, paths))))
                # Peak phasors. Both time averages include the same one-half.
                dissipated = np.vdot(velocity, system.damping@velocity).real
                power.append(abs(1-dissipated/velocity[0].real))
                traces.append(velocity)
            velocities.append(np.array(traces))
        return velocities, dict(mobility=max(errors), power=max(power))

    def damp_receiver(self):
        (free, normal, damped), result = self._sweep(False)
        isolated = [eliminate(f, ())[0] for f in (210, 220, 230)]
        return dict(result, damped=relative(damped[:, 0], normal[:, 0]),
                    detached=relative(normal[:, 0], free[:, 0]),
                    isolation=max(abs(free[:, 0]-isolated)))

    def exchange_branches(self):
        (normal, left, right), result = self._sweep(True)
        return dict(result, damped=relative(left[:, 0], normal[:, 0]),
                    swap=abs(left-right[:, [0, 3, 4, 1, 2]]).max())

    def restore_bank(self):
        (delay, decay, loop, post), host = capture()
        lane = ParallelLane(delay, decay, LowPass(3000., .70810676, loop),
                            LowPass(9000., .70710678, post))
        pulse = np.zeros(1536)
        pulse[0] = 1.
        window = slice(256, 768)
        errors, silent, running, paused, wrong = [], [], [], [], []
        for full, muted, off in host:
            running.append(relative(muted[768:], full[768:]))
            paused.append(relative(off[768:], full[256:1024]))
            wrong.append(relative(off[768:], full[768:]))
            for count, expected in enumerate((full, muted, off)):
                gains = np.ones((2, len(pulse)))
                gains[:count, window] = 0.
                actual = self.bank.observe(lane, 48000., pulse, gains[0], gains.any(axis=0))
                if count:
                    silent.extend((max(abs(actual[window])), max(abs(expected[window]))))
                errors.append(relative(actual[768:], expected[768:]))
        return dict(suffix=max(errors), silence=max(silent), running=max(running),
                    paused=max(paused), wrong_clock=min(wrong), blocks=len(host))
