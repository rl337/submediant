"""Offline spatial motion probes. See the bow spatial study for NESS and violino credit."""
from dataclasses import dataclass
from math import floor, pi, sqrt

import numpy as np
from pyiv import Config
from scipy.fft import dst
from scipy.optimize import brentq

from .component_model import require
from .luthier_ribbon import FlexibleRibbon
from .tine_response import FeedbackDelay


def _positive(*values):
    require(all(0 < value < np.inf for value in values), 'Invalid physical scale')


@dataclass(frozen=True)
class PinnedPair:
    length_m: float
    tension_n: float
    density_kg_m: float
    rigidity_nm2: float
    junction_fraction: float
    coupling_n_m: float

    def __post_init__(self):
        _positive(self.length_m, self.tension_n, self.density_kg_m, self.rigidity_nm2)
        require(0 < self.junction_fraction < 1 and 0 <= self.coupling_n_m < np.inf,
                'Invalid junction')


class MovingStop:
    """Lossless pinned strings with a sliding, unilateral linear spring and a finger mass."""

    @staticmethod
    def _contact(overlap, free_change, mobility, stiffness):
        # Discrete gradient of the unilateral spring energy across two time steps.
        def residual(change):
            end = overlap+change
            if min(overlap, end) >= 0:
                average = .5*(overlap+end)
            elif max(overlap, end) <= 0:
                average = 0.
            else:
                average = .5*(max(0., end)**2-max(0., overlap)**2)/change
            return change+mobility*stiffness*average-free_change

        limit = max(0., overlap, overlap+free_change)*stiffness
        if limit == 0:
            return 0.
        return brentq(lambda f: -residual(free_change-mobility*f), 0., 2*limit)

    def pair(self, pair: PinnedPair, mass_kg: float, stiffness_n_m: float,
             rate_hz: float, positions, forces_n):
        _positive(mass_kg, stiffness_n_m, rate_hz)
        x, loads = np.asarray(positions), np.asarray(forces_n)
        require(x.ndim == 1 and x.size and x.shape == loads.shape and np.isfinite(loads).all()
                and np.all((0 < x) & (x < 1)), 'Invalid stop trajectory')
        dt2 = rate_hz**-2
        tension = dt2*pair.tension_n/pair.density_kg_m
        bend = dt2*pair.rigidity_nm2/pair.density_kg_m
        step = sqrt(.5*(tension+sqrt(tension**2+16*bend)))
        cells = floor(pair.length_m/step)
        require(cells >= 3, 'Insufficient wire resolution')
        spacing = pair.length_m/cells
        junction = floor((cells-1)*pair.junction_fraction)
        wire = dt2/(spacing*pair.density_kg_m)
        finger = dt2/mass_kg
        previous = np.zeros((2, cells-1))
        current = previous.copy()
        first = last = overlap = 0.
        result = np.empty((len(x), 3))

        def laplace(y):
            return np.diff(np.pad(y, ((0, 0), (1, 1))), n=2, axis=1)/spacing**2

        for i, (position, load) in enumerate(zip(x, loads)):
            curve = laplace(current)
            new = 2*current-previous+tension*curve-bend*laplace(curve)
            weights = np.maximum(0., 1-abs(np.arange(1, cells)-position*cells))
            trial = 2*last-first-load*finger
            free_change = weights@(new[0]-previous[0])-(trial-first)
            reaction = self._contact(overlap, free_change, finger+wire*(weights@weights), stiffness_n_m)
            overlap = weights@current[0]-last
            new[0] -= wire*reaction*weights
            first, last = last, trial+finger*reaction
            delta = new[:, junction]+previous[:, junction]
            transfer = .5*pair.coupling_n_m*wire*(delta[0]-delta[1])/(1+pair.coupling_n_m*wire)
            new[0, junction] -= transfer
            new[1, junction] += transfer
            previous, current = current, new
            result[i] = *new[:, (cells-1)//2], last
        return result


class BowLoop:
    def __init__(self, phase: FeedbackDelay):
        self.phase = phase

    def pitch(self, rate, requested_hz, position, correction, minimum, pole):
        _positive(rate, requested_hz)
        require(0 < position < 1 and 0 <= minimum < np.inf and 0 <= correction < np.inf
                and 0 <= pole < 1 and requested_hz < rate/4, 'Invalid loop geometry')
        budget = max(2*minimum, rate/requested_hz-correction)
        bridge, neck = (max(minimum, budget*f) for f in (position, 1-position))

        def difference(hz):
            a, loss = self.phase.stages(rate, hz, bridge, pole)
            b, _ = self.phase.stages(rate, hz, neck, 0.)
            return 2+a.delay_samples+b.delay_samples+loss.delay_samples-rate/hz

        return brentq(difference, rate/(bridge+neck+4+1/(1-pole)), rate/(bridge+neck+1.5))


class StickCrossing:
    """Damped normal stick motion with two symmetric flexible ribbon contacts."""
    def __init__(self, ribbon: FlexibleRibbon):
        self.ribbon = ribbon

    def sweep(self, load_n, support_n_m, mass_kg, drag_ns_m, rate, tilt_m, substeps):
        _positive(load_n, support_n_m, mass_kg, drag_ns_m, rate)
        gaps = np.asarray(tilt_m)
        require(gaps.ndim == 1 and gaps.size and gaps[0] == 0 and np.isfinite(gaps).all()
                and type(substeps) is int and substeps > 0, 'Invalid tilt or clock')
        step = 1/(substeps*rate)
        c = self.ribbon.compliance
        common = 1/support_n_m+1/c.local_n_m
        differential = 1/support_n_m+1/(c.local_n_m+2*c.neighbor_n_m)
        first = self.ribbon.distribute(load_n, [0., 0.], [support_n_m]*2)
        height, speed = common*first[0], 0.
        traces = np.empty((len(gaps), 2))
        for i, tilt in enumerate(gaps):
            slope = (gaps[min(i+1, len(gaps)-1)]-tilt)/substeps
            for j in range(substeps):
                gap = tilt+j*slope
                a, b = height/common-gap/differential, height/common+gap/differential
                if min(a, b) < 0:
                    single = max(0., 2*(height+abs(gap))/(common+differential))
                    a, b = (single, 0.) if gap < 0 else (0., single)
                if j == 0:
                    traces[i] = a, b
                speed += step*(load_n-a-b-drag_ns_m*speed)/mass_kg
                height += step*speed
        return traces


def _basis(size):
    require(type(size) is int and size > 1, 'Invalid grid')
    return dst(np.eye(size), type=1, norm='ortho'), 4*np.sin(np.arange(1, size+1)*pi/(2*size+2))**2


class ModalGrid:
    """All sine modes of pinned and simply supported grids, no truncation."""

    def bow(self, size, contact, receiver, courant, node_kg, rate, normal_n, speed, slip_scale, friction):
        _positive(courant, node_kg, rate, slip_scale)
        normal = np.asarray(normal_n)
        require(0 <= contact < size and 0 <= receiver < size and courant < 1
                and 0 <= friction < np.inf and np.isfinite(speed) and normal.ndim == 1
                and np.all((0 <= normal) & (normal < np.inf)), 'Invalid wire drive')
        basis, spectrum = _basis(size)
        old = np.zeros((size, 2))
        state = old.copy()
        traces = np.empty((len(normal), 2))
        for i, force in enumerate(normal):
            slip = speed-rate*(basis[contact]@(state[:, 1]-old[:, 1]))
            drive = force*np.array([1., friction*np.tanh(slip/slip_scale)])/(node_kg*rate**2)
            update = basis[contact, :, None]*drive - courant**2*spectrum[:, None]*state
            old, state = state, 2*state-old+update
            traces[i] = basis[receiver]@state
        return traces

    def plate(self, size, launch, receiver, speed, rate, frames, bending, stretch_m2_inv, air):
        """Step-scaled bending and global stretching with uniform cavity pressure."""
        _positive(rate, bending)
        require(all(0 <= i < size for i in (*launch, *receiver)) and np.isfinite(speed)
                and type(frames) is int and frames > 0 and 0 <= stretch_m2_inv < np.inf
                and 0 <= air < np.inf, 'Invalid plate controls')
        basis, axis = _basis(size)
        grid = axis[:, None]+axis
        volume = np.outer(basis.sum(0), basis.sum(0))
        observe = np.outer(basis[receiver[0]], basis[receiver[1]])
        old = -speed/rate*np.outer(basis[launch[0]], basis[launch[1]])
        state = np.zeros_like(old)
        trace = np.empty(frames)
        for i in range(frames):
            tension = stretch_m2_inv*np.sum(grid*state**2)
            pressure = air*np.mean(volume*state)
            old, state = state, 2*state-old-grid*(bending*grid+tension)*state-pressure*volume
            trace[i] = np.sum(state*observe)
        return trace


class BowSpatialConfig(Config):
    def get_stick_crossing_class(self): return StickCrossing
    def get_bow_loop_class(self): return BowLoop
    def get_moving_stop_class(self): return MovingStop
    def get_modal_grid_class(self): return ModalGrid

    def configure(self):
        super().configure()
        self.register(StickCrossing, self.get_stick_crossing_class(), singleton=True)
        self.register(BowLoop, self.get_bow_loop_class(), singleton=True)
        self.register(MovingStop, self.get_moving_stop_class(), singleton=True)
        self.register(ModalGrid, self.get_modal_grid_class(), singleton=True)
