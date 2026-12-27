"""Woodwind pressure and volume flow at subcell junctions and interacting vents."""
from dataclasses import dataclass
from math import pi, sqrt

import numpy as np
from pyiv import Config

from .component_model import require
from .wind_acoustics import AirProperties, BoreSection, BoreSolver, Cylinder, SidePort, SplitPort


def _grid(frequencies_hz):
    hz = np.asarray(frequencies_hz, float)
    require(hz.ndim == 1 and hz.size and np.isfinite(hz).all() and (hz > 0).all(),
            'Expected positive frequencies')
    return hz


def _transform(load, distance, gamma):
    value = np.tanh(distance*gamma)
    return (load+value)/(1+load*value)


class GridJunction:
    """Exact subcell lengths with the second-difference spatial dispersion relation."""
    def __init__(self, bore: BoreSolver):
        self.bore = bore

    def impedance(self, tube: Cylinder, port: SplitPort, position_m: float, cell_m: float,
                  frequencies_hz, load_pa_s_m3: complex):
        hz = _grid(frequencies_hz)
        ratio = pi*hz*cell_m/self.bore.air.speed_m_s
        require(0 < position_m < tube.length_m and cell_m > 0 and (ratio < 1).all(),
                'Invalid junction or grid beyond cutoff')
        effective = np.arcsin(ratio)*self.bore.air.speed_m_s/(pi*cell_m)
        sections = (BoreSection(Cylinder(position_m, tube.radius_m)),
                    BoreSection(Cylinder(tube.length_m-position_m, tube.radius_m), port))
        return np.array([self.bore.impedance(sections, f, load_pa_s_m3) for f in effective])


@dataclass(frozen=True)
class ThermalState:
    air: AirProperties
    heat_ratio: float
    viscous_length_m: float
    prandtl: float

    def __post_init__(self):
        require(isinstance(self.air, AirProperties) and self.heat_ratio > 1
                and self.viscous_length_m > 0 and self.prandtl > 0
                and np.isfinite([self.heat_ratio, self.viscous_length_m, self.prandtl]).all(),
                'Invalid air transport parameters')


class WallPropagation:
    """Normalized inlet response of a cylinder with calibrated gas absorption."""
    def impedance(self, tube: Cylinder, state: ThermalState, frequencies_hz, gas_np_m,
                  foot_ratio: complex, *, walls: bool):
        k = 2*pi*_grid(frequencies_hz)/state.air.speed_m_s
        gas = np.asarray(gas_np_m, float)
        require(gas.shape == k.shape and np.isfinite(gas).all() and (gas >= 0).all()
                and np.isfinite(foot_ratio), 'Invalid gas attenuation or load')
        gamma = gas + 1j*k
        if walls:
            thickness = np.sqrt(state.viscous_length_m/(2*k))
            require((thickness < tube.radius_m/10).all(), 'Expected a thin boundary layer')
            correction = (1+(state.heat_ratio-1)/sqrt(state.prandtl))*thickness/tube.radius_m
            gamma += (1+1j)*k*correction
        return _transform(foot_ratio, tube.length_m, gamma)


@dataclass(frozen=True)
class OpenJunction:
    """An open shunt with normalized series and upstream transfer coefficients."""
    position_m: float
    shunt: np.ndarray
    series: np.ndarray
    upstream: np.ndarray

    def __post_init__(self):
        require(np.isfinite(self.position_m) and self.position_m > 0, 'Invalid opening location')
        for name in ('shunt', 'series', 'upstream'):
            data = np.array(getattr(self, name), complex, copy=True)
            require(data.ndim == 1 and np.isfinite(data).all(), 'Invalid port spectra')
            data.flags.writeable = False
            object.__setattr__(self, name, data)


class ExteriorNetwork:
    """Normalized cylindrical response from a loaded multiport flow solve."""
    def mutual(self, tube: Cylinder, air: AirProperties, frequencies_hz, distances_m):
        k = 2*pi*_grid(frequencies_hz)/air.speed_m_s
        distance = np.asarray(distances_m, float)
        require(np.isfinite(distance).all() and (distance > 0).all(), 'Overlapping openings')
        return .5j*k*tube.radius_m**2*np.exp(-1j*k*distance)/distance

    def impedance(self, tube: Cylinder, air: AirProperties, frequencies_hz,
                  ports: tuple[OpenJunction, ...], foot_ratio: complex, *,
                  coupled: bool, reciprocal: bool = True):
        hz = _grid(frequencies_hz)
        gamma = 2j*pi*hz/air.speed_m_s
        require(np.isfinite(foot_ratio), 'Invalid foot load')
        if not ports:
            return _transform(foot_ratio, tube.length_m, gamma)

        sites = [p.position_m for p in ports]+[tube.length_m]
        require(sites[0] > 0 and np.all(np.diff(sites) > 0), 'Expected ordered interior ports')
        count = len(sites)
        # Express pressure at each vent as a row acting on all exterior flows.
        loads = np.zeros((len(hz), count, count), complex)
        loads[:, -1, -1] = foot_ratio
        for i, port in enumerate(ports):
            require(all(v.shape == hz.shape
                        for v in (port.shunt, port.series, port.upstream)), 'Invalid port spectra')
            loads[:, i, i] = port.shunt
            if coupled:
                for j in range(i+1, count):
                    interaction = self.mutual(tube, air, hz, sites[j]-sites[i])
                    if j == count-1:
                        interaction *= .5
                    loads[:, j, i] = interaction
                    if reciprocal or j < count-1:
                        loads[:, i, j] = interaction

        # Work back from the foot. At each site enforce equal pressure on
        # the two paths and add the vent discharge to axial flow.
        basis = np.eye(count)
        flow = basis[-1]
        system = np.empty_like(loads)
        for i in reversed(range(count-1)):
            downstream = loads[:, i+1, :]
            if i+1 < len(ports):
                downstream = downstream + ports[i+1].series[:, None]*flow/2
            angle = (sites[i+1]-sites[i])*gamma[:, None]
            c, s = np.cosh(angle), np.sinh(angle)
            pressure, flow = c*downstream+s*flow, s*downstream+c*flow
            system[:, i, :] = pressure+ports[i].series[:, None]*flow/2-loads[:, i, :]
            flow += basis[i]
        system[:, -1, :] = flow
        drive = np.broadcast_to(basis[-1, :, None], (len(hz), count, 1))
        currents = np.linalg.solve(system, drive)[..., 0]
        pressure = np.sum(loads[:, 0, :]*currents, axis=1)
        first = ports[0]
        require((abs(first.upstream) > 0).all(), 'Singular upstream correction')
        inlet = (pressure+first.series)/first.upstream
        return _transform(inlet, first.position_m, gamma)


class VentedBore:
    """Uniform, lossless bore with radiating or sealed cylindrical chimneys.

    Short-junction masses follow the Chaigne/Dubos convention documented
    by OpenWInD. See the vent sweep study for the air and load conventions.
    """

    def termination(self, radius_m: float, wavenumber):
        """Unflanged end impedance relative to the local characteristic load."""
        phase = .6133j*radius_m*wavenumber
        return phase/(1+(.25/.6133**2)*phase)

    def impedance(self, tube: Cylinder, air: AirProperties, frequencies_hz,
                  holes: tuple[tuple[float, SidePort], ...]):
        """Pressure/flow at inlet in Pa s/m³, with positions from the inlet."""
        k = 2*pi*_grid(frequencies_hz)/air.speed_m_s
        radius = tube.radius_m
        load = self.termination(radius, k)
        end = tube.length_m
        for position, port in reversed(holes):
            require(0 < position < end and isinstance(port, SidePort)
                    and port.chimney.radius_m <= radius, 'Invalid tone hole or position')
            hole = port.chimney
            ratio = hole.radius_m/radius
            # Equivalent T: half of the antisymmetric correction on each
            # axial leg. Remove its common-mode contribution from the shunt.
            length = hole.radius_m*(.82-.193*ratio-1.09*ratio**2+1.27*ratio**3-.71*ratio**4)
            leg = .5j*k*hole.radius_m*ratio**2*(.087*ratio-.37)
            t = 1j*np.tan(k*hole.length_m)
            # Work in admittance to include the sealed cap without infinities.
            y = t
            if port.opened:
                radiation = self.termination(hole.radius_m, k)
                y = (1+radiation*t)/(radiation+t)
            branch = y*ratio**2/(1+y*(1j*k*length-leg*ratio**2/2))
            axial = _transform(load, end-position, 1j*k)+leg
            load = leg+axial/(1+axial*branch)
            end = position
        return air.density_kg_m3*air.speed_m_s/(pi*radius**2)*_transform(load, end, 1j*k)


class HoleNetworkConfig(Config):
    def get_vented_bore_class(self): return VentedBore
    def get_grid_junction_class(self): return GridJunction
    def get_wall_propagation_class(self): return WallPropagation
    def get_exterior_network_class(self): return ExteriorNetwork

    def configure(self):
        super().configure()
        self.register(VentedBore, self.get_vented_bore_class(), singleton=True)
        self.register(GridJunction, self.get_grid_junction_class(), singleton=True)
        self.register(WallPropagation, self.get_wall_propagation_class(), singleton=True)
        self.register(ExteriorNetwork, self.get_exterior_network_class(), singleton=True)
