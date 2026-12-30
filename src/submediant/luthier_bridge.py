"""Reciprocal shared bodies. See docs/inspiration/luthier2-experiments.md for credits.

FrankenSim motivates bilateral attachment, Pajupilli directional projections,
and Resonant Grand sparse physical ports. Equations and code are local.
"""
from dataclasses import dataclass
import numpy as np
from scipy.linalg import eigh, expm

from .component_model import RATE, integer, number, require
from .luthier_geometry_body import PlateGeometry
from .guitar_scale import BridgeMode


@dataclass(frozen=True)
class BridgeString:
    """One retained transverse pair and optional axial coordinate per string."""
    hz: float
    position: float
    mass_kg: float = .003
    loss_per_s: float = 6.
    angle_rad: float = 0.
    spring_n_m: float = 120.
    axial_hz: float | None = None

    def __post_init__(self):
        number(self.hz, 20, 5000, 'string frequency')
        number(self.position, 0, 1, 'bridge position')
        number(self.mass_kg, .0001, .2, 'modal mass')
        number(self.loss_per_s, 0, 500, 'string loss')
        number(self.angle_rad, -np.pi, np.pi, 'rotation')
        number(self.spring_n_m, 0, 5000, 'spring')
        if self.axial_hz is not None:
            number(self.axial_hz, self.hz, 10000, 'axial mode')


@dataclass(frozen=True)
class Soundboard:
    """Orthotropic panel with one longitudinal rectangular rib and vented cavity."""
    plate: PlateGeometry = PlateGeometry(arch_height_m=0.)
    length_m: float = .48
    width_m: float = .32
    rib_height_m: float = .007
    rib_width_m: float = .009
    rib_station: float = .36
    cavity_m3: float = .013
    opening_m2: float = .005
    neck_m: float = .075
    bridge_kg: float = .026
    pins: int = 9

    def __post_init__(self):
        require(type(self.plate) is PlateGeometry, 'Expected native plate')
        for field, low, high in (
            ('length_m', .25, 2.), ('width_m', .12, 1.5), ('rib_height_m', 0, .04),
            ('rib_width_m', .001, .06), ('rib_station', 0, 1), ('cavity_m3', .002, .5),
            ('opening_m2', .0001, .03), ('neck_m', .01, .3), ('bridge_kg', 0, .3)):
            number(getattr(self, field), low, high, field)
        integer(self.pins, 2, 64, 'bridge samples')


def frozen(array):
    data = np.asarray(array, dtype=float)
    require(np.isfinite(data).all(), 'Nonfinite mechanical coefficients')
    return np.frombuffer(data.tobytes(), dtype=float).reshape(data.shape)


@dataclass(frozen=True)
class MechanicalSystem:
    """M q'' + C q' + K q = B f. B.T q' is the conjugate port velocity."""
    mass: np.ndarray
    stiffness: np.ndarray
    damping: np.ndarray
    ports: np.ndarray

    def __post_init__(self):
        for name in ('mass','stiffness','damping','ports'):
            object.__setattr__(self, name, frozen(getattr(self, name)))
        n = len(self.mass)
        require(1 <= n <= 96 and self.ports.ndim == 2 and self.ports.shape[0] == n
                and 1 <= self.ports.shape[1] <= 64, 'Mechanical port dimensions')
        for matrix in (self.mass, self.stiffness, self.damping):
            require(matrix.shape == (n,n) and np.allclose(matrix, matrix.T, rtol=1e-12, atol=1e-12),
                    'Expected symmetric mechanical matrix')
        for matrix in (self.mass, self.stiffness):
            np.linalg.cholesky(matrix)
        require(np.linalg.eigvalsh(self.damping).min() >= -1e-10, 'Active loss')

    def mobility(self, hz):
        number(hz, .01, RATE/2, 'mobility frequency')
        s = 2j*np.pi*hz
        return s*self.ports.T@np.linalg.solve(self.stiffness+s*self.damping+s*s*self.mass, self.ports)

    def energy(self, state):
        q, v = np.split(state, 2)
        return float((q@self.stiffness@q+v@self.mass@v)/2)


@dataclass(frozen=True)
class BridgeStep:
    """Exact zero-order-hold update. The caller owns displacement and velocity."""
    transition: np.ndarray
    drive: np.ndarray

    def advance(self, state, forces):
        require(np.shape(state) == (len(self.transition),) and
                np.shape(forces) == (self.drive.shape[1],), 'Unexpected step dimensions')
        result = self.transition@state+self.drive@forces
        require(np.isfinite(result).all(), 'Nonfinite mechanical step')
        return result


class BridgeSolver:
    implementation_id = 'submediant.bridge-exponential-v2'

    def compile(self, system: MechanicalSystem):
        n, p = system.ports.shape
        augmented = np.zeros((2*n+p, 2*n+p))
        augmented[:n,n:2*n] = np.eye(n)
        rhs = np.column_stack((-system.stiffness, -system.damping, system.ports))
        augmented[n:2*n] = np.linalg.solve(system.mass, rhs)
        step = expm(augmented/RATE)
        return BridgeStep(frozen(step[:2*n,:2*n]), frozen(step[:2*n,2*n:]))

    def basis(self, system: MechanicalSystem, centers_hz, count):
        """Select one common basis before playback using all active registers."""
        integer(count, 1, len(system.mass), 'retained mode count')
        require(0 < len(centers_hz) <= 64, 'Missing or excessive preview targets')
        for f in centers_hz:
            number(f, 1, RATE/2, 'preview target')
        values, basis = eigh(system.stiffness, system.mass)
        distances = abs(np.sqrt(values[:,None])/(2*np.pi)-np.asarray(centers_hz))
        # Round-robin targets prevent one dense register consuming the budget.
        order = dict.fromkeys(np.argsort(distances, axis=0, kind='stable').ravel().tolist())
        return frozen(basis[:,list(order)[:count]])

    def project(self, system: MechanicalSystem, basis):
        """Use a fixed mass-orthonormal basis across stiffness changes."""
        def project_symmetric(matrix):
            reduced = basis.T@matrix@basis
            return (reduced+reduced.T)/2

        require(np.allclose(project_symmetric(system.mass),np.eye(basis.shape[1]),
                            rtol=1e-10,atol=1e-10), 'Changed mass requires a new basis')
        return MechanicalSystem(np.eye(basis.shape[1]),project_symmetric(system.stiffness),
                                project_symmetric(system.damping),basis.T@system.ports)

    def preview(self, system: MechanicalSystem, centers_hz, count):
        return self.project(system, self.basis(system,centers_hz,count))


@dataclass(frozen=True)
class PartialPort:
    """A pinned partial with intrinsic amplitude loss and signed saddle participation."""
    hz: float
    mass_kg: float
    gamma_per_s: float
    length_m: float
    harmonic: int
    participation: float

    def __post_init__(self):
        require(all(np.isfinite(x) and x > 0 for x in (self.hz, self.mass_kg, self.length_m))
                and np.isfinite(self.gamma_per_s) and self.gamma_per_s >= 0
                and type(self.harmonic) is int and self.harmonic > 0
                and abs(self.participation) <= 1, "Invalid partial port")


# Leading coordinates of each assembled soundboard, before the cavity and strings.
PANEL_ORDERS = ((1, 1), (2, 1), (1, 2), (3, 1), (2, 2), (1, 3))


class BridgeAssembler:
    implementation_id = 'submediant.ribbed-bridge-v1'

    def partials(self, ports: tuple[PartialPort, ...], body: BridgeMode) -> MechanicalSystem:
        """Couple modal coordinates to one resonant support by signed end shear."""
        count = len(ports)
        require(1 <= count <= 64, "Invalid partial count")
        mass = np.diag([p.mass_kg for p in ports]+[body.mass_kg])
        omega = 2*np.pi*np.array([p.hz for p in ports]+[body.hz])
        stiffness = mass*omega**2
        for i, port in enumerate(ports):
            # For a pinned wave, end shear per displacement is density times omega²/k.
            density = 2*port.mass_kg/port.length_m
            k = np.pi*port.harmonic/port.length_m
            shear = port.participation*density*omega[i]**2/k
            stiffness[i, -1] = stiffness[-1, i] = -shear
        losses = np.array([2*p.gamma_per_s for p in ports]+[omega[-1]/body.q])
        return MechanicalSystem(mass, stiffness, mass*losses, np.eye(count+1, count))

    def pin_masses(self, board):
        return (board.bridge_kg/board.pins,)*board.pins

    def attachment(self, pins, position):
        t = position*(len(pins)-1)
        a = min(int(t),len(pins)-2)
        return pins[a]+(t-a)*(pins[a+1]-pins[a])

    def rib_weight(self, board, n, k):
        rib = np.sin(n*np.pi*board.rib_station)
        return board.length_m*.5*rib*np.sin(k*np.pi*board.rib_station)*board.rib_width_m

    def _pin_factors(self, board, indices, size):
        grid = np.linspace(.25, .75, board.pins)
        pins = np.zeros((board.pins, 2, size))
        for i,(m,n) in enumerate(indices):
            shape = np.sin(m*np.pi*.61)
            pins[:,0,i] = shape*np.sin(n*np.pi*grid)
            # Effective rocking arm converts transverse slope to lateral motion.
            pins[:,1,i] = .012*shape*n*np.pi/board.width_m*np.cos(n*np.pi*grid)
        return pins, self.pin_masses(board)

    def assemble(self, board: Soundboard, strings: tuple[BridgeString,...]):
        require(type(board) is Soundboard and isinstance(strings, tuple) and 1 <= len(strings) <= 24
                and all(type(s) is BridgeString for s in strings), 'Invalid string assembly')
        indices = PANEL_ORDERS
        length, width, plate = board.length_m, board.width_m, board.plate
        modes = [plate.modal(length, width, m, n) for m,n in indices]
        # Panel, air plug displacement, then individual string coordinates.
        masses = [m for m,k in modes]+[1.2*board.neck_m*board.opening_m2]
        springs = [k for m,k in modes]+[0.]
        rates = [45.]*len(indices)+[65.]
        offsets = []
        for string in strings:
            offsets.append(len(masses))
            for hz in (string.hz, string.hz*1.002, string.axial_hz):
                if hz is not None:
                    masses.append(string.mass_kg)
                    springs.append(string.mass_kg*(2*np.pi*hz)**2)
                    rates.append(string.loss_per_s)
        mass, stiffness = np.diag(masses), np.diag(springs)
        size = len(mass)
        volume = np.zeros(size)
        volume[len(indices)] = -board.opening_m2
        # Integrate rib bending and inertia along the length by sine orthogonality.
        for i,(m,n) in enumerate(indices):
            if m%2 and n%2:
                volume[i] = 4*length*width/(m*n*np.pi**2)
            for j,(other,k) in enumerate(indices):
                if m != other:
                    continue
                weight = self.rib_weight(board,n,k)
                mass[i,j] += weight*plate.density_kg_m3*board.rib_height_m
                stiffness[i,j] += weight*plate.longitudinal_pa*board.rib_height_m**3/12*(m*np.pi/length)**4
        stiffness += 1.2*343**2/board.cavity_m3*np.outer(volume, volume)
        pins, pin_masses = self._pin_factors(board, indices, size)
        for pin, kg in zip(pins,pin_masses,strict=True):
            mass += kg*pin.T@pin
        ports = np.zeros((size, 2*len(strings)))
        for j,(string, start) in enumerate(zip(strings, offsets)):
            attachment = self.attachment(pins,string.position)
            c, s = np.cos(string.angle_rad), np.sin(string.angle_rad)
            axes = np.array([[c,s],[-s,c]])@attachment
            for direction in range(2+int(string.axial_hz is not None)):
                delta = -axes[direction] if direction < 2 else -.15*attachment[1]
                delta[start+direction] += 1
                stiffness += string.spring_n_m*np.outer(delta, delta)
                if direction < 2:
                    ports[start+direction,2*j+direction] = 1
        return MechanicalSystem(mass, stiffness, np.diag(np.multiply(masses,rates)), ports)
