"""Measure passive wind components, independent of the archived research drivers."""
import re
from math import cos, pi, sin, tau

from .catalog import number
from submediant.wind_acoustics import (
    BoreSection, BoreSolver, Cylinder, JetAperture, JetQuadrature, ReedSolver, SidePort,
)


OBSERVATIONS = {
    "bore_peaks": ("peak_count", re.compile(r"peak_[1-9][0-9]*_(hz|rounded_pa_s_m3)")),
    "reed_flow": ("forward_m3_s", "reverse_m3_s", "symmetry_error_m3_s"),
    "jet_deflection": ("idle", "even", "offset_error"),
    "jet_projection": ("frames", "cosine_error_m_s", "sine_error_m_s"),
}


class WindActions:
    def __init__(self, bore: BoreSolver, reed: ReedSolver, quadrature: JetQuadrature):
        self.bore = bore
        self.reed = reed
        self.quadrature = quadrature

    def bore_peaks(self, *, lengths_m: list[float], radius_m: float, opened: list[bool],
                   load_fraction: float, start_hz: float, step_hz: float, bins: int,
                   chimney_m: float = 0., hole_radius_m: float = 0.) -> dict:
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
        values = [abs(self.bore.impedance(sections, start_hz + i * step_hz, load))
                  for i in range(bins)]
        peaks = [i for i in range(1, bins - 1) if values[i-1] < values[i] > values[i+1]]
        result = {"peak_count": len(peaks)}
        for rank, index in enumerate(peaks, 1):
            result[f"peak_{rank}_hz"] = start_hz + index * step_hz
            result[f"peak_{rank}_rounded_pa_s_m3"] = round(values[index])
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
