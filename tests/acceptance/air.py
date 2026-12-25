"""Passive air-column observations and prescribed reed measurements in SI units."""
from cmath import exp
from math import pi, tan, tau

import numpy as np

from submediant.component_model import require
from submediant.luthier_acoustic_models import PipeBoundary
from submediant.wind_acoustics import BoreSection, BoreSolver, Cylinder, ReedLoading, ReedSolver, SidePort


OBSERVATIONS = {
    "terminal_sweep": ("resistance_error", "reactance_error", "inversion_error",
                       "release_error", "max_reflection"),
    "vent_extrema": ("frequency_error_hz", "complex_error"),
    "single_route": ("relative_error", "peak_magnitude"),
    "area_step": ("reflection_error", "transmission_error", "power_error_w"),
    "aperture_flow": ("flow_nl_s", "parallel_error_m3_s", "main_nl_s"),
    "blade_loading": ("normalized_error", "static_error", "separation"),
}


class AirActions:
    def __init__(self, boundary: PipeBoundary, reed: ReedSolver, bore: BoreSolver):
        self.boundary, self.reed, self.bore = boundary, reed, bore

    def terminal_sweep(self, *, mode: str, length_m: float, radius_m: float,
                       start_hz: float, step_hz: float, bins: int,
                       resistance: float, end_correction: float, bias: float):
        """De-embed the round trip and evaluate the compact-load coefficients."""
        tube = Cylinder(length_m, radius_m)
        zc = self.bore.characteristic(tube)
        errors = []
        for i in range(bins):
            hz = start_hz + i*step_hz
            k = tau * hz / self.bore.air.speed_m_s
            x = k * radius_m
            r = self.boundary.reflection(mode, hz, radius_m=radius_m)
            load = (1+r)/(1-r) + 1j*bias*x
            inlet = self.bore.impedance([BoreSection(tube)], hz, zc*load) / zc
            reflected = (inlet-1)/(inlet+1) * exp(2j*k*length_m)
            recovered = (1+reflected)/(1-reflected)
            difference = recovered - load
            ideal = 1j*tan(k*length_m)
            errors.append((abs(recovered.real/x**2 - resistance),
                           abs(recovered.imag/x - end_correction),
                           max(abs(difference.real/x**2), abs(difference.imag/x)),
                           abs(inlet/ideal-1), abs(r)))
        resistance_error, reactance_error, inversion, release, magnitude = np.max(errors, axis=0)
        return {"resistance_error": resistance_error, "reactance_error": reactance_error,
                "inversion_error": inversion, "release_error": release, "max_reflection": magnitude}

    def vent_extrema(self, *, lengths_m: list, radii_m: list, ports: list, chimney_m: float,
                     hole_radius_m: float, start_hz: float, step_hz: float, bins: int,
                     loading_m3_pa: float, reference: list):
        require(len(lengths_m) == len(ports)+1, "Each junction needs a vent state")
        sections = []
        for i, (length, radius) in enumerate(zip(lengths_m, radii_m, strict=True)):
            side = SidePort(Cylinder(chimney_m, hole_radius_m), ports[i-1]) if i else None
            sections.append(BoreSection(Cylinder(length, radius), side))
        foot = self.bore.characteristic(sections[-1].tube)/9
        loading = ReedLoading(loading_m3_pa*self.reed.air.density_kg_m3*self.reed.air.speed_m_s**2,
                              0., 900., .12)
        hz = start_hz + step_hz*np.arange(bins)
        y = np.array([1/self.bore.impedance(sections, f, foot) +
                      self.reed.admittance(loading, f) for f in hz])
        z = 1/y
        indices = []
        for sign in (1, -1):
            a = sign*abs(z)
            peaks = np.flatnonzero((a[1:-1] > a[:-2]) & (a[1:-1] > a[2:]))[:2]+1
            require(len(peaks) == 2, "Missing bore extremum")
            indices.extend(peaks)
        require(len(reference) == len(indices), "Missing reference extremum")
        target = np.asarray([complex(real, imag) for _, real, imag in reference])
        return {"frequency_error_hz": max(abs(hz[indices]-np.asarray(reference)[:, 0])),
                "complex_error": max(abs(z[indices]/target-1))}

    def single_route(self, *, lengths_m: list, radius_m: float, start_hz: float, bins: int,
                     step_hz: float, reflection: float, speed_m_s: float):
        """Compare the segmented path to the analytical reflected wave of one cylinder."""
        path = [BoreSection(Cylinder(d, radius_m)) for d in lengths_m]
        zc = self.bore.characteristic(path[0].tube)
        hz = start_hz + step_hz*np.arange(bins)
        z = np.array([self.bore.impedance(path, f, zc/9)/zc for f in hz])
        r = reflection*np.exp(-2j*tau*hz*sum(lengths_m)/speed_m_s)
        target = (1+r)/(1-r)
        mag = abs(z)
        return {"relative_error": np.linalg.norm(z-target)/np.linalg.norm(target),
                "peak_magnitude": max(mag)}

    def area_step(self, *, radius_m: float, outlet_m: float, hz: float, length_m: float,
                  reflected: float, transmitted: float):
        """At the change of area send a single 1 Pa RMS wave into a matched outlet."""
        lead = Cylinder(length_m, radius_m)
        inlet = self.bore.characteristic(lead)
        tube = Cylinder(length_m, outlet_m)
        outlet = self.bore.characteristic(tube)
        load = self.bore.impedance([BoreSection(lead), BoreSection(tube)], hz, outlet)
        k = tau * hz / self.bore.air.speed_m_s
        r = (load-inlet)/(load+inlet) * exp(2j*k*length_m)
        t = 1+r
        return {"reflection_error": abs(r-reflected), "transmission_error": abs(t-transmitted),
                "power_error_w": abs((1-abs(r)**2)/inlet - abs(t)**2/outlet)}

    def aperture_flow(self, *, pressure_pa: float, area_m2: float, extra_m2: float):
        main = self.reed.flow(area_m2, pressure_pa)
        extra = self.reed.flow(extra_m2, pressure_pa)
        total = self.reed.flow(area_m2 + extra_m2, pressure_pa)
        return {"flow_nl_s": round(total*1e12), "main_nl_s": round(main*1e12),
                "parallel_error_m3_s": abs(total-main-extra)}

    def blade_loading(self, *, hz: float, resonance_hz: float, damping: float,
                      tip_m3: float, blade_m3_pa: float, reference: list, scale_m3_pa: float):
        load = ReedLoading(tip_m3, blade_m3_pa, resonance_hz, damping)
        normalized = self.reed.admittance(load, hz)/(tau*hz*scale_m3_pa)
        volume = tip_m3 + blade_m3_pa*self.reed.air.density_kg_m3*self.reed.air.speed_m_s**2
        rigid = ReedLoading(volume, 0., resonance_hz, damping)
        static = self.reed.admittance(rigid, hz)/(tau*hz*scale_m3_pa)
        target = complex(*reference)
        return {"normalized_error": abs(normalized-target), "static_error": abs(static-target),
                "separation": abs(normalized-static)}
