"""Separate measured turbulence, passive tuning and imposed jet displacement."""
from itertools import product
from math import log2, pi

import numpy as np
from scipy.optimize import brentq

from submediant.component_model import require
from submediant.flute_boundary import FluteMouth, FluteResponse
from submediant.luthier_acoustic_models import PipeBoundary
from submediant.wind_acoustics import (
    BoreSection, BoreSolver, Cylinder, JetAperture, JetQuadrature, SidePort,
)
from submediant.wind_radiation import WindRadiation

from .captures import capture
from .radiation import HZ, K, TUBE, ZC
from .turbulence import TurbulenceActions


OBSERVATIONS = {
    'prefix_phase': ('pairs', 'margin_frames', 'known_error', 'prior_error', 'error_m_s',
                     'minimum_gain', 'swapped_error'),
    'cork_depth': ('cases', 'relative_error', 'minimum_gain'),
    'foot_extension': ('samples', 'radii_error', 'flagged', 'wrong'),
    'mouth_opening': ('cases', 'tuning_error_hz', 'ratio_error', 'cent_drop', 'tuning_gain_hz',
                      'ratio_gain', 'fixed_error_hz', 'centered', 'biased_second', 'reversal'),
}


def closure(area_mm2, offset, drive_hz):
    """Reference via phase closure and sampled logistic cosine integrals."""
    d = .006*pi*.009**2/(area_mm2*1e-6)
    root = brentq(lambda k: k*.54 + np.arctan(k*d) - pi, 0., pi/.54)
    theta = 2*pi*np.arange(2048)/2048
    jet = 2/(1+np.exp(-2*(.8*np.cos(theta)+offset))) - 2/(1+np.exp(-2*offset))

    def flow(order):
        k = 2*pi*drive_hz*order/344
        return np.mean(jet*np.cos(order*theta))/(np.cos(k*.54) + np.sin(k*.54)/(k*d))

    return root*344/(2*pi), np.array([flow(2), flow(4)])/flow(1)


class ApertureActions:
    def __init__(self, prefixes: TurbulenceActions, meter: JetQuadrature, bore: BoreSolver,
                 boundary: PipeBoundary, radiation: WindRadiation, flute: FluteResponse):
        self.prefixes, self.meter, self.bore = prefixes, meter, bore
        self.boundary, self.radiation, self.flute = boundary, radiation, flute

    def prefix_phase(self, *, aims_um: list, seeds: list, ramps_ms: list):
        keys = sorted(product(aims_um, seeds, ramps_ms))
        prefixes = {(p.aim_um, p.seed, p.ramp_ms): p for p in self.prefixes.observations()
                    if p.grid == 'xa20'}
        require(sorted(prefixes) == keys and len(seeds) == 2, 'Incomplete onset grid')
        # XA20 rows lead the XA23 file. Verify both keys and the two original moments.
        source = capture('xa23')[:len(keys)]
        phase = 2*pi*1310*np.arange(288)/48000
        basis = np.column_stack((np.cos(phase), np.sin(phase)))
        known = []
        for angle in (0., pi/2, pi, -pi/3):
            windows = np.cos(phase+angle).reshape(6, 48)
            resolved = self.meter.resolve(windows@basis[:48], 48, 48000, 1310)
            known.append(abs(np.asarray(resolved)-[np.cos(angle), -np.sin(angle)]))

        results, targets, prior = {}, {}, []
        for key, previous, row in zip(keys, source, capture('xa24'), strict=True):
            aim, seed, ramp, bins, target = row
            require((aim, seed, ramp) == key == tuple(previous[:3]) and
                    [b[:2] for b in bins] == [b[:2] for b in previous[3:]] and
                    np.shape(bins) == (6, 4) and np.shape(target) == (2,),
                    'Unmatched prefix')
            means = prefixes[key].signature[:, 0]
            require(np.array_equal(means, np.asarray(bins)[:, 0]/48), 'Invalid signed mean')
            coarse = np.linalg.lstsq(basis, np.repeat(means, 48), rcond=None)[0]
            prior.append(np.max(abs(coarse-target)))
            targets[key] = np.array(target)
            projected = self.meter.resolve([b[2:] for b in bins], 48, 48000, 1310)
            require(np.shape(projected) == (2,), 'Incomplete projection')
            results[key] = np.asarray(projected)
        errors, swapped = [], []
        for key, result in results.items():
            aim, seed, ramp = key
            other = seeds[1] if seed == seeds[0] else seeds[0]
            errors.append(np.max(abs(result-targets[key])))
            swapped.append(np.max(abs(result-targets[aim, other, ramp])))
        return dict(pairs=len(results), margin_frames=min(p.margin for p in prefixes.values()),
                    known_error=np.max(known), prior_error=np.max(prior), error_m_s=np.max(errors),
                    minimum_gain=np.min(np.subtract(prior, errors)), swapped_error=np.min(swapped))

    def cork_depth(self, *, depths_mm: list, probes_hz: list):
        errors, gains = [], []
        for mm, hz in product(depths_mm, probes_hz):
            phase = 2*pi*hz/344*mm*.001
            reflection = np.exp(-2j*phase)
            target = (1-reflection)/(1+reflection)
            port = SidePort(Cylinder(mm*.001, TUBE.radius_m), False)
            impedance = self.bore.impedance((BoreSection(TUBE, port),), hz, ZC)
            branch = ZC/impedance - 1
            error = abs(branch/target-1)
            errors.append(error)
            gains.append(abs(1j*phase/target-1)-error)
        return dict(cases=len(errors), relative_error=np.max(errors), minimum_gain=np.min(gains))

    def foot_extension(self, *, threshold_radii: float):
        errors, flagged, wrong = [], 0, 0
        for copies, mode in enumerate(('NONE', 'UNFLANGED', 'UNFLANGED')):
            readings = []
            for hz in HZ:
                r = self.boundary.reflection(mode, float(hz), radius_m=TUBE.radius_m)
                readings.append(self.radiation.observe(TUBE, hz, r, 1.).inlet_pa_s_m3)
            inlet = np.array(readings)
            if copies == 2:
                # Simulate counting the same propagation correction twice.
                reflection = (inlet-ZC)/(inlet+ZC)*np.exp(-2j*K*TUBE.radius_m*.6133)
                inlet = ZC*(1+reflection)/(1-reflection)
            estimate = self.flute.correction_radii(TUBE, HZ.copy(), inlet)
            errors.append(abs(estimate-copies*.6133))
            flagged += int(estimate > threshold_radii)
            wrong += int((estimate > threshold_radii) != (copies == 2))
        return dict(samples=3*len(HZ), radii_error=np.max(errors), flagged=flagged, wrong=wrong)

    def mouth_opening(self, *, areas_mm2: list, offsets: list, drives_hz: list):
        wide, narrow = areas_mm2
        observed = {}
        for area, offset, drive in product(areas_mm2, offsets, drives_hz):
            mouth = FluteMouth(Cylinder(.54, .009), area*1e-6, .006)
            flow = self.flute.foot_harmonics(mouth, JetAperture(1., offset), drive, .8, 256, (1, 2, 4))
            require(flow.shape == (3,) and np.isfinite(flow).all() and flow[0] != 0, 'Invalid foot flow')
            observed[area, offset, drive] = self.flute.first_mode_hz(mouth), flow[1:]/flow[0]
        tuning, ratios, invariant, reversal = [], [], [], []
        centered, biased, shift, tune_gain, ratio_gain = [], [], [], [], []
        for (area, offset, drive), (hz, pair) in observed.items():
            target_hz, target = closure(area, offset, drive)
            tuning.append(abs(hz-target_hz))
            ratios.append(np.max(abs(pair-target)))
            invariant.append(abs(hz-observed[area, 0, drive][0]))
            reversal.append(np.max(abs(pair+observed[area, -offset, drive][1])))
            if offset:
                biased.append(abs(pair[0]))
            else:
                centered.append(np.max(abs(pair)))
            if area == narrow:
                fixed_hz, fixed = observed[wide, offset, drive]
                shift.append(1200*log2(fixed_hz/hz))
                tune_gain.append(abs(fixed_hz-target_hz)-tuning[-1])
                if offset:
                    ratio_gain.append(np.max(abs(fixed-target))-ratios[-1])
        return dict(cases=len(observed), tuning_error_hz=np.max(tuning), ratio_error=np.max(ratios),
                    cent_drop=min(shift), tuning_gain_hz=min(tune_gain), ratio_gain=np.min(ratio_gain),
                    fixed_error_hz=max(invariant), centered=np.max(centered),
                    biased_second=np.min(biased), reversal=np.max(reversal))
