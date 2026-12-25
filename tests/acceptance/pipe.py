"""Observe passive wind resonances and flow under prescribed excitation."""
from math import pi, tau

import numpy as np
from scipy.signal import find_peaks

from submediant.component_model import require
from submediant.wind_acoustics import BoreSection, BoreSolver, Cylinder, ReedSolver, SidePort


OBSERVATIONS = {
    "endpoint_modes": ("error_hz", "bin_error_hz", "tied_pairs", "peak_gain"),
    "side_transmission": ("minimum_hz", "minimum_gain", "mid_ppm", "power_error", "peak_gain"),
    "gate_spectrum": ("closed_count", "mean_nl_s", "fundamental_nl_s", "upper_ppm", "floor_nl_s"),
    "outlet_loss": ("baseline_ml_s", "lost_ul_s", "balance_ul_s", "extra_ul_s"),
}


class PipeActions:
    def __init__(self, bore: BoreSolver, reed: ReedSolver):
        self.bore, self.reed = bore, reed

    def endpoint_modes(self, *, lengths_m: list, radius_m: float, grid_hz: list,
                       reference_hz: list, offset_hz: float):
        sections = [BoreSection(Cylinder(length, radius_m)) for length in lengths_m]
        z = self.bore.characteristic(sections[-1].tube)
        hz = np.arange(*grid_hz)
        gain = np.asarray([abs(self.bore.impedance(sections, f, z/9))/z for f in hz])
        indices = find_peaks(gain)[0][:len(reference_hz)]
        require(len(indices) == len(reference_hz), "Missing resonances")
        left, center, right = gain[indices-1], gain[indices], gain[indices+1]
        shift = .5*(left-right)/(left-2*center+right)
        bins = hz[indices]
        refined = bins + grid_hz[2]*shift + offset_hz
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
