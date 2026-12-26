"""Measure isolated reflected waves, branch loading and pressure regimes."""

import numpy as np

from submediant.vent_response import RegisterPipe, RegisterResponse, SlideLoop, StaggeredProbe

FREQUENCIES = np.arange(400, 2101)/20
OPENINGS = (0., .01, .02, .04, .08, .125, .25, .5, .75, 1.)


def moments(ports):
    return [value for block in (ports[:864], ports[864:]) for port in block.T
            for value in (port.sum(), port@port, abs(port).max())]


def resonances(response, previous):
    level = abs(response)
    low = np.argmax(level[:601])
    peaks = np.where((level[1:-1] > level[:-2]) & (level[1:-1] > level[2:]))[0]+1
    top = min((i for i in peaks if i > 1100), key=lambda i: abs(previous-FREQUENCIES[i]))
    loudest = 1100+np.argmax(level[1100:])
    return FREQUENCIES[low], level[low], FREQUENCIES[top], level[top], FREQUENCIES[loudest]


def track(responses):
    previous = 90.
    rows = []
    for response in responses:
        rows.append(resonances(response, previous))
        previous = rows[-1][2]
    return rows


def dominant(wave):
    tail = wave[-8192:]
    if not np.isfinite(tail).all() or tail.std() < 1e-9:
        raise ValueError('No finite signal')
    power = abs(np.fft.rfft(np.hanning(len(tail))*(tail-tail.mean()), 65536))
    return (28+np.argmax(power[28:410]))*48000/65536


OBSERVATIONS = {
    'release_piston': ('error', 'holdout_error', 'cleared_error'),
    'move_probe': ('pressure_error', 'velocity_error', 'lip_error', 'nearest_jump'),
    'track_vent': ('shut', 'drift', 'loss', 'suppression', 'det_error', 'track_error', 'swap'),
    'blow_register': ('anchor', 'held', 'host_cross', 'native_cross', 'disagreements'),
}


def cents(ratio):
    return float(np.max(abs(1200*np.log2(ratio))))


def cylinder():
    return RegisterPipe(2.8, .00695, 2.8/3, .004, .006)


class VentsActions:
    def __init__(self, loop: SlideLoop, probe: StaggeredProbe, register: RegisterResponse):
        self.loop, self.probe, self.register = loop, probe, register

    def release_piston(self, *, reference: list):
        ticks = np.arange(2048)
        drive = np.sin(np.pi*np.clip(ticks-375, 0, 50)/50)
        ports = np.outer(drive, [1., -.3])
        cells = round(1.48*(2**.25-1)*48000/343.4)
        gain = np.exp(-.06*343.4/48000*.00583/.005825)
        errors, controls = [], []
        for reopen, expected in zip((864, 981), reference, strict=True):
            stroke = np.clip(np.maximum(863-ticks, ticks+1-reopen)/864, 0, 1)
            args = (ports, stroke, cells, float(gain), .003)
            actual = self.loop.scatter(*args)
            cleared = self.loop.scatter(*args, clear=True)
            errors.append(float(np.max(abs(np.asarray(expected)-moments(actual)))))
            controls.append(float(np.max(abs(actual[864:]-cleared[864:]))))
        return dict(error=errors[0], holdout_error=errors[1], cleared_error=min(controls))

    def move_probe(self, *, frequency: float):
        x = np.linspace(2., 3., 129)
        phase = 2*np.pi*frequency/48000
        z = 1.205*343.37
        p = np.sin(phase*np.arange(6))
        v = np.sin(phase*(np.arange(5)+.5))/z
        pressure, speed = self.probe.sample(p, v, x)
        lip = .2*(x == 2.5)
        tapped, _ = self.probe.sample(p+.2, v, x[lip > 0])
        driven = pressure.copy()
        driven[lip > 0] = tapped
        exact = np.sin(phase*x)
        return dict(pressure_error=float(max(abs(pressure-exact))),
                    velocity_error=float(max(abs(speed*z-exact))),
                    lip_error=float(max(abs(driven-pressure-lip))),
                    nearest_jump=float(max(abs(np.diff(p[np.rint(x).astype(int)])))))

    def track_vent(self, *, reference: list):
        pipe = cylinder()
        sweeps = [self.register.impedance(pipe, FREQUENCIES, opening) for opening in (None, *OPENINGS)]
        det = [np.linalg.det(self.register.shunt(pipe, FREQUENCIES, u)) for u in OPENINGS]
        actual, host = np.array(track(sweeps)), np.array(reference)
        rows = np.stack((actual, host))
        return dict(shut=cents(rows[:, 1, [0, 2]]/rows[:, 0, [0, 2]]),
                    drift=cents(rows[:, :, 2]/rows[:, :1, 2]),
                    loss=float(np.max(20*np.log10(rows[:, :1, 3]/rows[:, :, 3]))),
                    suppression=float(np.min(20*np.log10(rows[:, 0, 1]/rows[:, -1, 1]))),
                    det_error=float(np.max(abs(np.array(det)-1))),
                    track_error=cents(actual[:, 2]/host[:, 2]),
                    swap=min(cents(row[:, 4]/row[:, 2]) for row in rows))

    def blow_register(self, *, reference: list):
        trial = [(p, 85., u) for p in (1800, 4800, 3300) for u in (0., .5, 1.)]
        pressure = (4800, 5000, 5500, 6000, 6500, 7000)
        trial.extend((p, 40., .125) for p in pressure)
        observed = np.array([dominant(self.register.blow(cylinder(), p, lip, u, 16384))
                             for p, lip, u in trial])
        host = np.asarray(reference)

        def crossing(freq):
            return next((p for p, a, b in zip(pressure[1:], freq[9:], freq[10:]) if a < 60 <= b), 0)

        return dict(anchor=cents(observed[:6]/host[:6]), held=cents(observed[6:9]/host[6:9]),
                    host_cross=crossing(host), native_cross=crossing(observed),
                    disagreements=int(np.sum((host[10:14] >= 60) != (observed[10:14] >= 60))))
