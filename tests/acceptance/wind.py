"""Measure passive wind components, independent of the archived research drivers."""
import re
from math import cos, pi, sin, tau

import numpy as np

from .catalog import number
from submediant.component_model import require
from submediant.wind_acoustics import (
    BoreSection, BoreSolver, Cylinder, ImpedanceReader, JetAperture, JetQuadrature, ReedSolver, SidePort,
)


OBSERVATIONS = {
    "bore_peaks": ("peak_count", "peak_match", "complex_error", "phase_error", "area_error",
                   "ambiguous_rejected", "nodal_l2", "first_cost_cents", "upper_gain_cents",
                   "ideal_error", "plain_error", re.compile(r"peak_[1-9][0-9]*_(hz|rounded_pa_s_m3)")),
    "reed_flow": ("forward_m3_s", "reverse_m3_s", "symmetry_error_m3_s"),
    "jet_deflection": ("idle", "even", "offset_error"),
    "jet_projection": ("frames", "cosine_error_m_s", "sine_error_m_s"),
}


def _peaks(hz, impedance, count=None):
    level = abs(impedance)
    require(level.shape == hz.shape and np.isfinite(level).all(), "Invalid inlet response")
    peaks = hz[1:-1][(level[1:-1] > level[:-2]) & (level[1:-1] > level[2:])]
    require(count is None or len(peaks) >= count, "Missing inlet peaks")
    return peaks[:count]


def _wave(hz, length, radius):
    reflection = -.8*np.exp(-4j*pi*hz*length/344)
    return 1.2*344/(pi*radius**2)*(1+reflection)/(1-reflection)


def _nodal(hz, lengths, radius, opened, chimney, side_radius):
    # Solve all junction pressures simultaneously, using unit inlet volume flow.
    k = tau*hz/344
    size = len(lengths)+1
    matrix = np.zeros((len(hz), size, size), complex)
    for i, length in enumerate(lengths):
        angle = k*length
        matrix[:, i, i] -= 1j/np.tan(angle)
        matrix[:, i+1, i+1] -= 1j/np.tan(angle)
        matrix[:, i, i+1] = matrix[:, i+1, i] = 1j/np.sin(angle)
    for i, state in enumerate(opened, 1):
        tangent = np.tan(k*chimney)
        matrix[:, i, i] += 1j*(side_radius/radius)**2*(-1/tangent if state else tangent)
    matrix[:, -1, -1] += 9.
    flow = np.zeros((len(hz), size, 1))
    flow[:, 0, 0] = 1.2*344/(pi*radius**2)
    return np.linalg.solve(matrix, flow)[:, 0, 0]


class WindActions:
    def __init__(self, bore: BoreSolver, reed: ReedSolver, quadrature: JetQuadrature,
                 reader: ImpedanceReader):
        self.reader = reader
        self.bore = bore
        self.reed = reed
        self.quadrature = quadrature

    def bore_peaks(self, *, lengths_m: list[float], radius_m: float, opened: list[bool],
                   load_fraction: float, start_hz: float, step_hz: float, bins: int,
                   chimney_m: float = 0., hole_radius_m: float = 0.,
                   check_columns: bool = False, check_fingering: bool = False) -> dict:
        """Sweep a tube with one side port at each internal section boundary."""
        if not isinstance(lengths_m, list) or not all(number(length) for length in lengths_m):
            raise ValueError("Expected a list of section lengths in metres")
        if not isinstance(opened, list) or not all(type(state) is bool for state in opened):
            raise ValueError("Expected a list of open or closed ports")
        if len(lengths_m) != len(opened) + 1 or step_hz <= 0 or bins < 3:
            raise ValueError("Expected a port per junction and an ascending frequency grid")
        sections = [BoreSection(Cylinder(lengths_m[0], radius_m))]
        for length, state in zip(lengths_m[1:], opened):
            port = SidePort(Cylinder(chimney_m, hole_radius_m), state)
            sections.append(BoreSection(Cylinder(length, radius_m), port))
        load = self.bore.characteristic(sections[-1].tube) * load_fraction
        hz = start_hz+step_hz*np.arange(bins, dtype=float)
        z = np.array([self.bore.impedance(sections, float(f), load) for f in hz])
        values = abs(z)
        peaks = [i for i in range(1, bins - 1) if values[i-1] < values[i] > values[i+1]]
        result = {"peak_count": len(peaks)}
        for rank, index in enumerate(peaks, 1):
            result[f"peak_{rank}_hz"] = start_hz + index * step_hz
            result[f"peak_{rank}_rounded_pa_s_m3"] = round(values[index])
        if check_columns:
            require(not opened, "Expected a plain cylinder")
            target = _wave(hz, lengths_m[0], radius_m)
            responses = [z]
            for columns, a, b in (("real-imag", z.real, z.imag),
                                  ("magnitude-deg", abs(z), np.angle(z, deg=True)),
                                  ("magnitude-rad", abs(z), np.angle(z))):
                text = "\n".join(f"{f:.17g} {x:.17g} {y:.17g}" for f,x,y in zip(hz,a,b))
                grid, decoded = zip(*self.reader.read(text, columns))
                require(np.array_equal(grid, hz), "Changed frequency grid")
                responses.append(np.array(decoded))
            try:
                self.reader.read("200 1 0", "")
            except ValueError:
                rejected = True
            else:
                rejected = False
            wide = [BoreSection(Cylinder(lengths_m[0], radius_m*2))]
            doubled = np.array([self.bore.impedance(wide, float(f), load/4) for f in hz])
            result.update(ambiguous_rejected=rejected,
                          area_error=np.max(abs((doubled-z/4)/z)),
                          peak_match=all(np.array_equal(_peaks(hz, r), _peaks(hz, target))
                                         for r in responses),
                          complex_error=np.max(abs(responses-target)),
                          phase_error=np.max(abs(np.angle(responses*target.conj()))))
        if check_fingering:
            target = _nodal(hz, lengths_m, radius_m, opened, chimney_m, hole_radius_m)
            expected = _peaks(hz, target, 5)
            fitted = _wave(hz, 344/(4*expected[0]), radius_m)
            before = abs(1200*np.log2(_peaks(hz, fitted, 5)/expected))
            after = abs(1200*np.log2(_peaks(hz, z, 5)/expected))
            # Remove side branches and compare impedance and admittance peaks at zero foot load.
            length = sum(lengths_m)
            tube = [BoreSection(Cylinder(length, radius_m))]
            ideal_hz = np.arange(20.05, 1300, .25)
            plain = np.array([self.bore.impedance(tube, float(f), 0.) for f in ideal_hz])
            observed = np.array([_peaks(ideal_hz, response, 3) for response in (plain, 1/plain)])
            modes = 344*np.array([[1, 3, 5], [2, 4, 6]])/(4*length)
            reflected = _wave(hz, length, radius_m)
            unbranched = _nodal(hz, lengths_m, radius_m, [], 0, 0)
            result.update(ideal_error=np.max(abs(observed/modes-1)),
                          plain_error=np.linalg.norm(unbranched-reflected)/np.linalg.norm(reflected),
                          nodal_l2=np.linalg.norm(z-target)/np.linalg.norm(target),
                          first_cost_cents=after[0]-before[0],
                          upper_gain_cents=np.mean(before[1:])-np.mean(after[1:]))
        return result

    def reed_flow(self, *, area_m2: float, drop_pa: float, loss_per_m4: float) -> dict:
        forward = self.reed.flow(area_m2, drop_pa, loss_per_m4)
        reverse = self.reed.flow(area_m2, -drop_pa, loss_per_m4)
        return {"forward_m3_s": forward, "reverse_m3_s": reverse,
                "symmetry_error_m3_s": abs(forward + reverse)}

    def jet_deflection(self, *, scale: float, offset: float, displacement: float, gain: float) -> dict:
        aperture = JetAperture(scale, offset)
        positive = gain * aperture.transfer(displacement)
        negative = gain * aperture.transfer(-displacement)
        inferred = JetAperture(scale).offset_from_pair(displacement, positive, negative)
        return {"idle": aperture.transfer(0.), "even": (positive + negative) / 2,
                "offset_error": abs(inferred - offset)}

    def jet_projection(self, *, rate_hz: int, frequency_hz: float, phase_deg: float,
                       frames: int, block_frames: int) -> dict:
        """Recover the coefficients of a unit cosine with known starting phase."""
        phase = phase_deg * pi / 180
        signal = [cos(tau * frequency_hz * i / rate_hz + phase) for i in range(frames)]
        blocks = (signal[i:i+block_frames] for i in range(0, frames, block_frames))
        measured = self.quadrature.measure(blocks, rate_hz, frequency_hz)
        return {"frames": measured.frames,
                "cosine_error_m_s": abs(measured.cosine_m_s - cos(phase)),
                "sine_error_m_s": abs(measured.sine_m_s + sin(phase))}
