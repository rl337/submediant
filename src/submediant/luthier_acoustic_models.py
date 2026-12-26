"""Opt-in mechanical and observation models for Luthier.

The split string follows Cook and Scavone's STK Bowed waveguide. Pipe radiation
uses Yoshinobu Ishizaki's calcimp-R boundary convention. See the pinned sources
in docs/inspiration/luthier2-reference-controls.md for the limits of each model.
"""
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.special import j1, jn_zeros, jv, struve

from .component_model import RATE, integer, number, require
from .board_contact import BoardContact
from .wind_locking import TravelingBore
from .wind_valve import ResonancePeaks, ValveScattering
from .wind_radiation import WindRadiation
from .wind_acoustics import AirProperties, WindAcousticsConfig


class StationaryEnvelope:
    """Smooth a log magnitude ratio on a uniform frequency grid, in dB."""

    def estimate(self, ratio_db, *, median_bins=41, sigma_bins=8.):
        values = np.asarray(ratio_db, dtype=float)
        require(values.ndim == 1 and values.size and np.isfinite(values).all(),
                'Expected finite log magnitude bins')
        integer(median_bins, 1, 8191, 'median width')
        require(median_bins % 2, 'Expected odd median width')
        number(sigma_bins, 0.001, 1024., 'Gaussian width')
        smoothed = median_filter(values, size=median_bins, mode='reflect')
        return gaussian_filter1d(smoothed, sigma_bins, mode='reflect')


@dataclass(frozen=True)
class BowProbe:
    """Constant gesture with normalized speed and bow position from the bridge."""

    pressure_cc: int
    frequency_hz: float = 240.
    position: float = .125
    speed: float = .13

    def __post_init__(self):
        integer(self.pressure_cc, 1, 128, 'bow pressure control')
        number(self.frequency_hz, 1., RATE/6, 'string frequency')
        number(self.position, 0., 1., 'bow position')
        number(self.speed, -1., 1., 'bow speed')


class SplitBow:
    """Return incident bridge velocity with integral travel times and no body."""

    def render(self, event: BowProbe, frames: int = RATE//10):
        integer(frames, 1, RATE*60, 'bow duration')
        delay = RATE/event.frequency_hz-4
        short = delay*event.position
        require(0 < short < delay and short.is_integer() and delay.is_integer(),
                'Unsupported split delay')
        to_bridge, to_nut = int(short), int(delay-short)
        neck, bridge = np.zeros(frames), np.zeros(frames)
        pole = .75-.2*22050/RATE
        memory = 0.
        slope = 5-event.pressure_cc/32
        # Both reflections read the previous tick. Store future arrivals directly.
        for i in range(frames):
            memory = pole*memory+(1-pole)*(.95*bridge[i-1] if i else 0.)
            nut = -neck[i-1] if i else 0.
            slip = event.speed-(nut-memory)
            friction = (.75+abs(slope*(slip+.001)))**-4
            increment = slip*min(.98,max(.01,friction))
            if i+to_bridge < frames:
                bridge[i+to_bridge] = nut+increment
            if i+to_nut < frames:
                neck[i+to_nut] = increment-memory
        return bridge


class PipeBoundary:
    """Pressure reflection at an open pipe's exit plane under exp(+iωt).

    NONE releases pressure. BUFFLE uses the baffled piston result. PIPE uses
    the source's approximate unflanged resistance and reactance scales.
    UNFLANGED applies the low-frequency end correction of 0.6133 radii.
    """

    def __init__(self, air: AirProperties):
        self.air = air

    def reflection(self, mode, hz, *, radius_m=.01):
        require(mode in ('NONE','PIPE','BUFFLE','UNFLANGED'), 'Unknown boundary')
        number(hz, 0., RATE/2, 'boundary frequency')
        number(radius_m, 1e-6, 10., 'bore radius')
        if mode == 'NONE' or hz == 0:
            return -1.+0j
        x = 2*np.pi*hz*radius_m/self.air.speed_m_s
        if mode == 'UNFLANGED':
            return -np.exp(-.5*x*x-2j*.6133*x)
        resistance = 1-j1(2*x)/x
        reactance = struve(1,2*x)/x
        if mode == 'PIPE':
            resistance *= .5
            reactance *= .7
        impedance = complex(resistance, reactance)
        return (impedance-1)/(impedance+1)


class MembraneProjection:
    """Signed modal weights for a uniform impulse on a fixed unit disk.

    Mass per unit area is one. Each row contains the cosine and sine
    coefficients for one angular order and one positive radial root.
    A zero patch radius gives the point limit.
    """
    implementation_id = "submediant.circular-membrane-projection-v1"

    def project(self, *, distance: float, angle_rad: float, radius: float,
                angular_order: int, radial_count: int):
        number(distance, 0., 1., "strike distance")
        number(radius, 0., 1., "patch radius")
        require(distance+radius <= 1, "Strike crosses the rim")
        number(angle_rad, -2*np.pi, 2*np.pi, "strike angle")
        integer(angular_order, 0, 64, "angular order")
        integer(radial_count, 1, 128, "radial count")
        m = angular_order
        roots = jn_zeros(m, radial_count)
        norm = np.sqrt((2 if m else 1)/np.pi)/abs(jv(m+1, roots))
        weights = norm*jv(m, roots*distance)
        if radius:
            x = roots*radius
            weights *= 2*j1(x)/x
        return np.outer(weights, [np.cos(m*angle_rad), np.sin(m*angle_rad)])


@dataclass(frozen=True)
class SurfaceMark:
    """One periodic mark in integral surface coordinates, measured in micrometres."""
    spacing_um: int
    offset_um: int

    def __post_init__(self):
        integer(self.spacing_um, 1, 10**12, "mark spacing")
        integer(self.offset_um, 0, self.spacing_um-1, "mark offset")


class SurfaceTravel:
    """Positions crossed in travel order, excluding departure and including arrival."""
    implementation_id = "submediant.periodic-surface-travel-v1"

    def engaged(self, mark: SurfaceMark, blocks, press: float, release: float):
        """Accumulate signed travel even while disengaged. Update contact before each move."""
        require(0 <= release < press <= 1, "Invalid engagement thresholds")
        position = frame = 0
        down = False
        toggles, marks = [], []
        for block in blocks:
            for velocity, pressure in block:
                require(type(velocity) is int and 0 <= pressure <= 1, "Invalid surface motion")
                frame += 1
                if (not down and pressure >= press) or (down and pressure <= release):
                    down = not down
                    toggles.append(frame)
                end = position+velocity
                if down:
                    marks.extend((frame, point, 1 if velocity > 0 else -1)
                                 for point in self.crossings(mark, position, end))
                position = end
        return toggles, marks

    def crossings(self, mark: SurfaceMark, start_um: int, end_um: int) -> range:
        require(type(start_um) is int and type(end_um) is int, "Expected integral travel")
        step = mark.spacing_um if end_um >= start_um else -mark.spacing_um
        first = start_um + step - (start_um-mark.offset_um) % step
        return range(first, end_um + (1 if step > 0 else -1), step)


class AcousticModelConfig(WindAcousticsConfig):
    """Bind standalone models without changing equipment playback defaults."""

    def get_board_contact_class(self): return BoardContact
    def get_traveling_bore_class(self): return TravelingBore
    def get_membrane_projection_class(self): return MembraneProjection
    def get_surface_travel_class(self): return SurfaceTravel
    def get_stationary_envelope_class(self): return StationaryEnvelope
    def get_split_bow_class(self): return SplitBow
    def get_valve_scattering_class(self): return ValveScattering
    def get_resonance_peaks_class(self): return ResonancePeaks
    def get_wind_radiation_class(self): return WindRadiation
    def get_pipe_boundary_class(self): return PipeBoundary

    def configure(self):
        super().configure()
        self.register(BoardContact, self.get_board_contact_class(), singleton=True)
        self.register(TravelingBore, self.get_traveling_bore_class(), singleton=True)
        self.register(MembraneProjection, self.get_membrane_projection_class(), singleton=True)
        self.register(SurfaceTravel, self.get_surface_travel_class(), singleton=True)
        self.register(StationaryEnvelope, self.get_stationary_envelope_class(), singleton=True)
        self.register(SplitBow, self.get_split_bow_class(), singleton=True)
        self.register(ValveScattering, self.get_valve_scattering_class(), singleton=True)
        self.register(ResonancePeaks, self.get_resonance_peaks_class(), singleton=True)
        self.register(WindRadiation, self.get_wind_radiation_class(), singleton=True)
        self.register(PipeBoundary, self.get_pipe_boundary_class(), singleton=True)
