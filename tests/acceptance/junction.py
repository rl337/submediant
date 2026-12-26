"""Compare paired local moments with continuous-clock pressure-balance references."""
from itertools import product
from math import atan2, cos, hypot, isfinite, pi, sin

import numpy as np

from submediant.component_model import require
from submediant.wind_feedback import FeedbackMeter, ModeWindow

from .captures import capture
from .turbulence import TurbulenceActions


OBSERVATIONS = {
    'junction_clock': ('lag_error_rad', 'growth_error', 'silent', 'tone_error'),
    'bore_contribution': ('cases', 'margin_frames', 'balance_pa', 'jet_error_m_s',
                          'pressure_error_pa', 'phase_error_rad', 'growth_error',
                          'intact_phases', 'early_controls', 'min_feedback_change_pa',
                          'min_uncut_pa'),
}


def windows(rows):
    require(np.shape(rows) == (6, 3), 'Incomplete prefix')
    return tuple(ModeWindow(48*i, 48, 48000, 1310, *row) for i, row in enumerate(rows))


def compare_band(band, target):
    a, b, rms, growth = target
    values = (band.phasor.real, -band.phasor.imag, band.rms)
    require(all(map(isfinite, values)), 'Nonfinite measurement')
    require((growth is None) == (band.growth is None), 'Incorrect growth availability')
    error = 0. if growth is None else abs(band.growth-growth)/max(1., growth)
    require(isfinite(error), 'Nonfinite growth')
    return max(abs(values[0]-a), abs(values[1]-b), abs(values[2]-rms)), error


class JunctionActions:
    def __init__(self, meter: FeedbackMeter, prefixes: TurbulenceActions):
        self.meter, self.prefixes = meter, prefixes

    def read(self, pressure, jet):
        return self.meter.compare(pressure, jet, 48000, 1310, floor_pa=1e-12, floor_m_s=1e-12)

    def junction_clock(self, *, lag_frames: int):
        def tone(lag, gain, growth=1.):
            wave = np.cos(2*pi*1310*(np.arange(288)-lag)/48000)*gain
            wave[144:] *= growth
            return [self.meter.project(x, i*48, 48000, 1310)
                    for i, x in enumerate(wave.reshape(6, 48))]

        jet = tone(0, .1)
        reading = self.read(tone(lag_frames, 2.), jet)
        doubled = self.read(tone(0, 2., 2.), tone(0, .1, 2.))
        empty = self.read(tone(0, 0.), jet)
        errors = []
        for band, lag, gain in ((reading.pressure_pa, lag_frames, 2.), (reading.jet_m_s, 0, .1)):
            angle = 2*pi*1310*lag/48000
            samples = gain*np.cos(2*pi*1310*np.arange(288)/48000-angle)
            errors.extend([abs(band.phasor-gain*complex(cos(angle), -sin(angle))),
                           abs(band.rms-np.sqrt(np.mean(samples**2)))])
        return dict(tone_error=np.max(errors), lag_error_rad=abs(reading.pressure_lead_rad+2*pi*1310*lag_frames/48000),
                    growth_error=max(abs(b.growth-2.) for b in (doubled.pressure_pa, doubled.jet_m_s)),
                    silent=empty.pressure_lead_rad is None and empty.pressure_pa.growth is None)

    def bore_contribution(self, *, aims_um: list, seeds: list, ramps_ms: list):
        controls = [row for row in capture('xa20') if row[3] == 6]
        prefixes = [p for p in self.prefixes.observations() if p.grid == 'xa20']
        errors, phase_errors, changes, uncut = [], [], [], []
        intact_phases = early = 0
        cases = capture('xa25')['rows']
        keys = product(aims_um, seeds, ramps_ms)
        for key, row, onset, prior, prefix in zip(keys, cases, controls, capture('xa24'), prefixes,
                                                  strict=True):
            require(list(key) == row['key'] == onset[:3] == prior[:3]
                    and key == (prefix.aim_um, prefix.seed, prefix.ramp_ms), 'Changed attack')
            modes = row['cases']
            require(modes['intact']['crossings'] == [onset[6][0][1], onset[7][0][1]]
                    and prefix.margin > 0, 'Changed onset')
            jet = windows(row['jet'])
            require(np.max(abs(np.array(row['velocity'][:2])-prior[4])) <= 1e-10,
                    'Changed jet reference')
            changes.append(row['feedback_delta'])
            uncut.append(modes['open']['upstream_peak'])
            pressures = {}
            for mode in ('intact', 'silence', 'open', 'off'):
                case = modes[mode]
                velocity = row['velocity']
                drive = jet
                if mode == 'silence':
                    drive = windows(np.zeros((6, 3)))
                    velocity = [0., 0., 0., None]
                if mode in ('off', 'open'):
                    early += any(0 <= x < 288 for x in case['crossings'])
                p = case['target']
                reading = self.read(windows(case['pressure']), drive)
                pressures[mode] = reading.pressure_pa
                ve, vg = compare_band(reading.jet_m_s, velocity)
                pe, pg = compare_band(reading.pressure_pa, p)
                errors.append((case['balance_error'], ve, pe, max(vg, pg)))
                angle = reading.pressure_lead_rad
                if mode in ('open', 'silence'):
                    require(reading.pressure_pa.rms == 0 and angle is None, 'Spurious return')
                    if mode == 'silence':
                        require(reading.jet_m_s.rms == 0, 'Spurious jet')
                else:
                    require(hypot(*p[:2]) > 1e-12 and hypot(*velocity[:2]) > 1e-12
                            and angle is not None and isfinite(angle), 'Unresolved phase')
                    expected = atan2(-p[1], p[0])-atan2(-velocity[1], velocity[0])
                    phase_errors.append(abs(atan2(sin(angle-expected), cos(angle-expected))))
                    intact_phases += mode == 'intact'
            require(pressures['intact'] != pressures['off'], 'Feedback cut undetected')
        balance, velocity, pressure, growth = np.max(errors, axis=0)
        return dict(cases=len(errors), margin_frames=min(p.margin for p in prefixes),
                    balance_pa=balance, jet_error_m_s=velocity, pressure_error_pa=pressure,
                    phase_error_rad=max(phase_errors), growth_error=growth,
                    intact_phases=intact_phases, early_controls=early,
                    min_feedback_change_pa=min(changes), min_uncut_pa=min(uncut))
