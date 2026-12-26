"""Compare load recovery, listening distance and reciprocal compact radiation."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.special import j1, struve

from submediant.component_model import require
from submediant.luthier_acoustic_models import PipeBoundary
from submediant.wind_acoustics import Cylinder
from submediant.wind_radiation import WindRadiation


OBSERVATIONS = {
    "recover_boundary": ("prior_decrease", "resistance_error", "reactance_error", "inversion_error",
                         "reflection", "resistance_gain", "reactance_gain", "null_error", "ideal_error"),
    "move_receiver": ("distinct", "minimum_change", "fixed_inlet", "pressure_error",
                      "propagation_error", "contrast_db"),
    "couple_apertures": ("diagonal", "decisions", "admissible", "angular_decreases",
                         "grid_decreases", "angular_error", "grid_error"),
}

HZ = np.arange(22.5, 500., 5.)
TUBE = Cylinder(.43, .008)
K = 2*np.pi*HZ/344
X = K*TUBE.radius_m
ZC = 1.2*344/(np.pi*TUBE.radius_m**2)


def _prior():
    # Original Linux paired report. Its strict release comparison is below roundoff.
    raw = (Path(__file__).resolve().parents[1]/"fixtures/wind/wind08-paired.json").read_bytes()
    require(sha256(raw).hexdigest() == "098f234a71c76ab28b54b3ec0a0eb207db0bcc555816a10c0013c745f58f9fac",
            "Changed paired bell report")
    return json.loads(raw)


class RadiationActions:
    def __init__(self, boundary: PipeBoundary, radiation: WindRadiation):
        self.boundary, self.radiation = boundary, radiation

    def _response(self, mode, distance=1., **kwargs):
        fields = []
        for hz in HZ.tolist():
            r = self.boundary.reflection(mode, hz, radius_m=TUBE.radius_m)
            fields.append(self.radiation.observe(TUBE, hz, r, distance, **kwargs))
        z = np.array([f.inlet_pa_s_m3 for f in fields])/ZC
        pressure = np.array([f.microphone_pa for f in fields])
        require(np.isfinite(z).all() and np.isfinite(pressure).all(), "Invalid pressure or impedance")
        return z, pressure

    def recover_boundary(self, *, mode: str):
        free = -np.exp(-.5*X**2-2j*.6133*X)
        loads = {
            "NONE": ("release", 0., 0., np.zeros_like(X)),
            "UNFLANGED": ("unflanged", .25, .6133, (1+free)/(1-free)),
            "BUFFLE": ("baffled", .5, 8/(3*np.pi), 1-j1(2*X)/X+1j*struve(1, 2*X)/X),
        }
        name, a, b, load = loads[mode]
        paired = _prior()
        control = paired["controls"][name]
        old = next(row["after"] for row in paired["cases"] if row["kind"] == name)
        z, _ = self._response(mode)
        reflection = (z-1)/(z+1)
        outgoing = reflection*np.exp(2j*K*TUBE.length_m)
        recovered = (1+outgoing)/(1-outgoing)
        resistance = np.max(abs(recovered.real/X**2-a))
        reactance = np.max(abs(recovered.imag/X-b))
        c, s = np.cos(K*TUBE.length_m), 1j*np.sin(K*TUBE.length_m)
        residual = (c*z-s)/(c-s*z)-load
        return dict(prior_decrease=all(old[k] < control[k] for k in ("resistance_error", "reactance_error")),
                    resistance_error=resistance, reactance_error=reactance,
                    inversion_error=np.max([abs(residual.real/X**2), abs(residual.imag/X)]),
                    reflection=np.max(abs(reflection)),
                    resistance_gain=control["resistance_error"]-resistance,
                    reactance_gain=control["reactance_error"]-reactance,
                    null_error=max(control["reactance_error"], old["reactance_error"], reactance),
                    ideal_error=np.max(abs(z/(1j*np.tan(K*TUBE.length_m))-1)))

    def move_receiver(self, *, far_m: float, resonance_hz: float, quality: float):
        def pulse(z):
            bins = np.zeros(4801, complex)
            bins[np.rint(HZ/2.5).astype(int)] = (z-1)/(z+1)
            return np.fft.irfft(bins)

        rows = [self._response(mode) for mode in ("NONE", "UNFLANGED", "BUFFLE")]
        pulses = [pulse(z) for z, _ in rows]
        changes = [np.linalg.norm(a-b)/np.linalg.norm(a) for a, b in combinations(pulses, 2)]
        z, near = rows[-1]
        moved, far = self._response("BUFFLE", far_m)
        coloured, filtered = self._response("BUFFLE", resonance_hz=resonance_hz, quality=quality)
        # Recover exit flow by propagating the inlet pressure and flow to the foot.
        reflected = (z-1)/(z+1)
        flow = (np.cos(K*TUBE.length_m)*(1-reflected)-1j*np.sin(K*TUBE.length_m)*(1+reflected))/ZC
        target = 1j*1.2*HZ*flow*np.exp(-1j*K)
        ratio = HZ/resonance_hz
        return dict(distinct=len({v.tobytes() for v, _ in rows}), minimum_change=min(changes),
                    fixed_inlet=np.array_equal(z, moved) and np.array_equal(z, coloured),
                    pressure_error=np.max([abs(near/target-1), abs(filtered*(1-ratio**2+1j*ratio/quality)/target-1)]),
                    propagation_error=np.max(abs(far_m*far*np.exp(1j*K*(far_m-1))/near-1)),
                    contrast_db=np.ptp(20*np.log10(abs(filtered/near))))

    def couple_apertures(self, *, spacing_radii: float, orders: list, intervals: list):
        fixtures = [np.array([[1., a], [b, 1.]]) for a, b in ((.4j, .4j), (1.2, 1.2), (.4j, .1j))]
        kd = np.linspace(1., 4., 257)
        exact = 1j*np.exp(-1j*kd)/kd
        mutual = self.radiation.mutual
        angular = [np.max(abs(mutual(kd, n)-exact)) for n in orders]
        grid = []
        for n in intervals:
            points = np.linspace(1., 4., n+1)
            grid.append(np.max(abs(np.interp(kd, points, mutual(points, orders[-1]))-exact)))
        diagonal = 1+1j*16*spacing_radii/(3*np.pi*kd)
        matrices = [np.array([[d, m], [m, d]]) for d, m in zip(diagonal, mutual(kd, orders[-1]), strict=True)]
        check = self.radiation.reciprocal_passive
        return dict(diagonal=sum(bool((z.diagonal().real >= 0).all()) for z in fixtures),
                    decisions="".join(str(int(check(z, 1e-12))) for z in fixtures),
                    admissible=sum(check(z, 1e-12) for z in matrices),
                    angular_decreases=bool((np.diff(angular) < 0).all()),
                    grid_decreases=bool((np.diff(grid) < 0).all()),
                    angular_error=angular[-1], grid_error=grid[-1])
