"""Observe passive wind resonances and flow under prescribed excitation."""
from hashlib import sha256
import json
from math import pi, tau
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

from submediant.component_model import require
from submediant.wind_valve import ResonancePeaks, ValvePath, ValveScattering
from submediant.wind_acoustics import BoreSection, BoreSolver, Cylinder, ReedSolver, SideCavity, SidePort


OBSERVATIONS = {
    "valve_sweep": ("power_error", "control_loss", "differential_error", "complex_error",
                    "endpoint_l2", "interior_strict", "archived_failures", "control_mae",
                    "matched_hashes", "preserved", "pair_error", "endpoint_error", "improved", "offset_error"),
    "endpoint_modes": ("error_hz", "bin_error_hz", "tied_pairs", "peak_gain"),
    "cavity_flow": ("complex_error", "closed_error", "notch_error_hz", "notches_millihz",
                    "min_gain_hz", "rising", "interior"),
    "side_transmission": ("minimum_hz", "minimum_gain", "mid_ppm", "power_error", "peak_gain"),
    "gate_spectrum": ("closed_count", "mean_nl_s", "fundamental_nl_s", "upper_ppm", "floor_nl_s"),
    "outlet_loss": ("baseline_ml_s", "lost_ul_s", "balance_ul_s", "extra_ul_s"),
}


class PipeActions:
    def __init__(self, bore: BoreSolver, reed: ReedSolver, valve: ValveScattering, peaks: ResonancePeaks):
        self.valve, self.peaks = valve, peaks
        self.bore, self.reed = bore, reed

    def cavity_flow(self, *, inlet_m: float, outlet_m: float, areas_mm2: list,
                    volume_m3: float, neck_m: float, radius_m: float):
        hz = np.arange(150.125, 820., .25)
        omega = tau*hz
        z = 1.2*344/(pi*radius_m**2)
        inlet, outlet = Cylinder(inlet_m, radius_m), Cylinder(outlet_m, radius_m)
        theta = omega*(inlet_m+outlet_m)/344
        closed = 1/(np.cos(theta)+1j*np.sin(theta)/3)
        baseline = hz[np.argmin(abs(closed))]
        # Unit flow at the inlet. Solve pressures at all four nodes simultaneously.
        network = np.zeros((len(hz), 4, 4), complex)
        for i, length in enumerate((inlet_m, outlet_m)):
            phase = omega*length/344
            network[:, i, i] -= 1j/(z*np.tan(phase))
            network[:, i+1, i+1] -= 1j/(z*np.tan(phase))
            network[:, i+1, i] = network[:, i, i+1] = 1j/(z*np.sin(phase))
        network[:, 2, 2] += 3/z
        network[:, 3, 3] = 1j*omega*volume_m3/(1.2*344**2)
        errors, indices, shifts, gains = [], [], [], []
        for area in [0, *areas_mm2]:
            matrix = network.copy()
            if area:
                admittance = 1/(z/200+1j*omega*1.2*neck_m/(area*1e-6))
                matrix[:, 1, 1] += admittance
                matrix[:, 3, 3] += admittance
                matrix[:, 1, 3] = matrix[:, 3, 1] = -admittance
            target = np.linalg.solve(matrix, np.eye(4, 1)[None, :, :])[:, 2, 0]*3/z
            branch = SideCavity(volume_m3, neck_m, area*1e-6, z/200)
            flow = np.array([self.bore.outlet_flow(inlet, outlet, branch, f, z/3) for f in hz])
            errors.append(np.linalg.norm(flow-target)/np.linalg.norm(target))
            if not area:
                closed_error = np.linalg.norm(flow-closed)/np.linalg.norm(closed)
                continue
            index = np.argmin(abs(flow))
            expected = hz[np.argmin(abs(target))]
            indices.append(index)
            shifts.append(abs(hz[index]-expected))
            gains.append(abs(baseline-expected)-shifts[-1])
        return dict(complex_error=np.max(errors), closed_error=closed_error,
                    notch_error_hz=np.max(shifts), min_gain_hz=np.min(gains),
                    notches_millihz=','.join(str(round(hz[i]*1000)) for i in indices),
                    rising=bool(np.all(np.diff(indices) > 0)),
                    interior=all(0 < i < len(hz)-1 for i in indices))

    def endpoint_modes(self, *, lengths_m: list, radius_m: float, grid_hz: list,
                       reference_hz: list, offset_hz: float):
        sections = [BoreSection(Cylinder(length, radius_m)) for length in lengths_m]
        z = self.bore.characteristic(sections[-1].tube)
        hz = np.arange(*grid_hz)
        gain = np.asarray([abs(self.bore.impedance(sections, f, z/9))/z for f in hz])
        indices = find_peaks(gain)[0][:len(reference_hz)]
        require(len(indices) == len(reference_hz), "Missing resonances")
        left, center, right = gain[indices-1], gain[indices], gain[indices+1]
        bins = hz[indices]
        refined = self.peaks.estimate(gain, grid_hz[0], grid_hz[2], len(indices)) + offset_hz
        return dict(error_hz=max(abs(refined-reference_hz)), bin_error_hz=max(abs(bins-reference_hz)),
                    tied_pairs=int(sum(abs(center-np.maximum(left, right)) < 1e-10)), peak_gain=min(center))

    def side_transmission(self, *, lead_m: float, outlet_m: float, radius_m: float,
                          branch_m: float, branch_radius_m: float, grid_hz: list):
        lead = Cylinder(lead_m, radius_m)
        side = SidePort(Cylinder(branch_m, branch_radius_m), False) if branch_m else None
        path = [BoreSection(lead), BoreSection(Cylinder(outlet_m, radius_m), side)]
        hz = np.arange(*grid_hz)
        z = self.bore.characteristic(lead)
        inlet = np.array([self.bore.impedance(path, f, z) for f in hz])
        # Propagate to the junction. Pressure continuity gives transmitted wave 1 + r.
        reflected = (inlet-z)/(inlet+z)*np.exp(2j*tau*hz*lead_m/self.bore.air.speed_m_s)
        gain = abs(1+reflected)
        return dict(minimum_hz=hz[np.argmin(gain)], minimum_gain=min(gain), peak_gain=max(gain),
                    mid_ppm=round(1e6*gain[len(hz)//2]), power_error=max(abs(gain**2+abs(reflected)**2-1)))

    def gate_spectrum(self, *, samples: int, excursion_mm2: float, rest_mm2: float,
                      leak_mm2: float, pressure_pa: float):
        # Midpoint grid avoids classifying a floating-point cosine zero as open.
        area = np.maximum(0., rest_mm2 + excursion_mm2*np.cos(tau*(np.arange(samples)+.5)/samples))
        flow = np.asarray([self.reed.flow((x+leak_mm2)*1e-6, pressure_pa) for x in area])
        spectrum = abs(np.fft.rfft(flow))/samples
        return dict(closed_count=int(sum(area == 0)), mean_nl_s=round(spectrum[0]*1e12),
                    floor_nl_s=round(min(flow)*1e12), fundamental_nl_s=round(spectrum[1]*1e12),
                    upper_ppm=round(1e6*np.linalg.norm(spectrum[6:11])/spectrum[1]))

    def outlet_loss(self, *, pressure_pa: float, sag_pa: float, main_mm2: float, extra_mm2: float):
        initial = self.reed.flow(main_mm2*1e-6, pressure_pa)
        pressure = pressure_pa-sag_pa
        main = self.reed.flow(main_mm2*1e-6, pressure)
        other = self.reed.flow(extra_mm2*1e-6, pressure)
        combined = self.reed.flow((main_mm2+extra_mm2)*1e-6, pressure)
        return dict(baseline_ml_s=round(initial*1e6), lost_ul_s=round((initial-main)*1e9),
                    extra_ul_s=round(other*1e9), balance_ul_s=abs(combined-main-other)*1e9)

    def valve_sweep(self, *, refined: bool):
        original = _cases("air04-after", "b6e92df29581eff4403c515f386f7e8e3c1c1cb28ab0a988e5e43d02ce2f72cd")
        baseline = _cases("re03-before", "eb0ee632cbada5eb2292c5ebf23d375791952d3ea3fa10d8e815886a2e219ef1")
        hz = np.arange(20.25, 1000., .5)
        path = ValvePath(.31, .2, .4, .49, .006)
        zc = 1.2*344/(pi*.006**2)
        straight = []
        for length in (1., 1.2):
            sections = [BoreSection(Cylinder(length, .006))]
            straight.append(np.array([self.bore.impedance(sections, f, zc/9) for f in hz]))

        def strict(z):
            mag = abs(z)
            return hz[1:-1][(mag[1:-1] > mag[:-2]) & (mag[1:-1] > mag[2:])][:3]

        def relative(actual, target):
            return np.linalg.norm(actual-target)/np.linalg.norm(target)

        power, differential, errors, pairs, endpoints, offsets = [], [], [], [], [], []
        l2, controls, loss = [], [], []
        strict_matches = hashes = preserved = improvements = 0
        pressures = np.array([[1., 1.], [1., -1.], [1., .5], [1., -.5]])
        for percent, (old, before) in enumerate(zip(original, baseline, strict=True)):
            v = percent/100
            incoming = pressures*np.sqrt([(1-v)/zc, v/zc])
            output = incoming @ self.valve.junction(v)[:, 1:].T
            energy = (incoming**2).sum(axis=1)
            power.extend(abs((abs(output)**2).sum(axis=1)/energy-1))
            if percent in (25, 50, 75):
                returned = (abs(output[:, 1:])**2).sum(axis=1)/energy
                differential.extend(abs(returned[:2]-[0., 4*v*(1-v)]))
                loss.append(1-(1-2*v)**2)
            z = self.valve.impedance(path, v, hz, -.8)
            target = _valve_balance(hz, v, zc)
            require(z.shape == hz.shape and np.isfinite(z).all(), "Invalid valve spectrum")
            errors.append(relative(z, target))
            raw = z.tobytes(), target.tobytes()
            hashes += int(old["candidate"]["sha256"] == before["trace"])
            control = (1-v)*straight[0]+v*straight[1]
            if 0 < percent < 100:
                reference = strict(target)
                require(len(reference) == 3 and len(strict(control)) == 3, "Missing control peak")
                strict_matches += int(np.array_equal(strict(z), reference))
                controls.append(np.mean(abs(strict(control)-reference)))
            else:
                l2.append(relative(control, target))
            if refined:
                actual, other = (self.peaks.estimate(row, 20.25, .5, 3) for row in (z, target))
                for estimates, signal in ((actual, z), (other, target)):
                    require(np.shape(estimates) == (3,) and np.isfinite(estimates).all()
                            and np.all(np.diff(estimates) > 0), "Expected three ordered valve peaks")
                    if 0 < percent < 100:
                        bins = np.searchsorted(hz, strict(signal))
                        require(len(bins) == 3, "Missing strict peak")
                        # Fit each local parabola independently via its three samples.
                        left, mid, right = (abs(signal[bins+i]) for i in (-1, 0, 1))
                        curvature = (left+right)/2-mid
                        vertex = hz[bins]-.5*(right-left)/(4*curvature)
                        require(np.all(abs(estimates-vertex) < 1e-8), "Incorrect valve peak refinement")
                pairs.append(np.max(abs(actual-other)))
                if percent in (0, 100):
                    ideal = 344*np.array([1, 3, 5])/(4*(1+.2*v))
                    error = np.max(abs(actual-ideal))
                    endpoints.append(error)
                    offsets.append(np.min(abs(actual+.02-ideal)))
                    improvements += int(error < np.max(abs(before["bins_hz"]-ideal)))
            preserved += int(raw == (z.tobytes(), target.tobytes()))
        result = dict(power_error=np.max(power), control_loss=max(loss), differential_error=np.max(differential),
                      complex_error=np.max(errors), endpoint_l2=max(l2), interior_strict=strict_matches,
                      archived_failures=",".join(str(i) for i, row in enumerate(original)
                                                 if row["candidate"]["peaks_hz"] != row["before"]["reference_hz"]),
                      control_mae=np.mean(controls), matched_hashes=hashes, preserved=preserved)
        if refined:
            result.update(pair_error=np.max(pairs), endpoint_error=np.max(endpoints),
                          improved=improvements, offset_error=np.min(offsets))
        return result


def _cases(name, digest):
    raw = (Path(__file__).resolve().parents[1]/"fixtures/wind"/(name+".json")).read_bytes()
    require(sha256(raw).hexdigest() == digest, "Changed historical valve evidence")
    return json.loads(raw)["cases"]


def _valve_balance(hz, opening, zc):
    """Independent conservation equations for inlet, split, merge and foot pressures."""
    k = tau*hz/344
    y = np.zeros((len(k), 4, 4), complex)
    for i, length, area in ((0, .31, 1.), (1, .20, 1-opening), (1, .40, opening), (2, .49, 1.)):
        y[:, i, i] -= 1j*area/np.tan(k*length)
        y[:, i+1, i+1] -= 1j*area/np.tan(k*length)
        y[:, i, i+1] += 1j*area/np.sin(k*length)
        y[:, i+1, i] += 1j*area/np.sin(k*length)
    y[:, 3, 3] += 9
    drive = np.zeros((len(k), 4, 1))
    drive[:, 0, 0] = zc
    return np.linalg.solve(y, drive)[:, 0, 0]
