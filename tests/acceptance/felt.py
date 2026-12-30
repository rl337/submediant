"""Measurements for attacks, departures and load cycles in SI units."""
from hashlib import sha256
import json
from pathlib import Path
from math import pi

import numpy as np

from submediant.component_model import require
from submediant.felt_contact import FeltLaw, FixedStringPoint, MovingPort, PatchImpact, WirePatch


def pulse_runs(rate, force, compression):
    """Summarize resolved force runs, excluding the intervening free flight."""
    starts, ends = np.flatnonzero(np.diff(np.r_[False, force > 1e-4, False])).reshape(-1, 2).T
    rows = []
    for start, end in zip(starts, ends):
        impulse = force[start:end].sum()/rate
        if impulse <= 1e-6:
            continue
        x = compression[max(start-1, 0):end+1]
        f = force[max(start-1, 0):end+1]
        area = .5*((f[1:]+f[:-1]) @ np.diff(x))
        rows.append([float(impulse), float(max(f)), float(area)])
    require(len(rows) and ends[-1] < len(force), 'Missing complete contact')
    return rows


def return_pulse(rate, amplitude):
    t = np.arange(round(.009*rate)+1)/rate
    return -amplitude*np.sin(pi*np.clip((t-.003)/.002, 0, 1))**2


def measured(name):
    pins = {'modal': '1d578670d40a6f421b15dd86de20b3a673bac7e7e20a4ee63c4b3836155d6baa',
            'strikes': '6a670e91a1b2cb4f7434a5f4c19539dde9044593512abe1668d5f0dd18192768'}
    raw = (Path(__file__).resolve().parents[1]/'fixtures/felt'/(name+'.json')).read_bytes()
    require(sha256(raw).hexdigest() == pins[name], 'Hammer references changed')
    return json.loads(raw)


OBSERVATIONS = {
    'return_string_pulse': ('cases', 'error', 'early', 'repeat'),
    'release_echo': ('rows', 'mismatches', 'short', 'long', 'held', 'silent', 'error', 'refinement'),
    'power_rate': ('rows', 'mismatches', 'rise', 'drop', 'loop_error', 'speed_error', 'error',
                   'refinement', 'elastic'),
    'complete_impacts': ('rows', 'mismatches', 'single', 'multiple', 'error', 'refinement'),
    'patch_memory': ('rows', 'work_error', 'level_error', 'loop_error', 'speed_error',
                     'width_db', 'memory_mj', 'rebound', 'balance'),
}


class FeltActions:
    def __init__(self, port: MovingPort, patch: PatchImpact):
        self.port, self.patch = port, patch

    def _hits(self, rates_hz, linear, select):
        rows, mismatches, errors, changes = {}, 0, [], []
        for row in measured('strikes'):
            rate, limit = row['hz'], row['limit']
            if bool(limit) != linear or rate not in rates_hz or not select(row):
                continue
            law = FeltLaw(.008, 80000., 1.) if linear else FeltLaw(.008, 2e9, 2.3, row['us']*1e-6)
            trace = self.port.trace(law, 1.5, return_pulse(rate, row['echo']), rate,
                                    mobility=0. if linear else 1/60, impact_limit=limit or None,
                                    escape_s=None if linear else row['ms']*.001,
                                    substeps=1 if linear else 3)
            # The nonlinear host pairs a last-substep force with the endpoint depth.
            x = trace.compression_m
            hits = np.array(pulse_runs(rate, trace.force_n, x[:-1] if linear else x[1:]))
            ref = np.array(row['hits'])
            mismatches += int(len(hits) != len(ref))
            if linear:
                mismatches += int(trace.departures != len(hits) or row['completed'] != len(ref))
            columns = 1 if linear else 2
            a, b = [r[[0, -1], :columns] for r in (hits, ref)]
            errors.append(np.max(abs(a/b-1)))
            key = (limit, row['ms'], row['us'], row['echo'])
            if (rate//2, key) in rows:
                prior = rows[rate//2, key]
                changes.extend(np.max(abs(now/prev[[0, -1], :columns]-1))
                               for now, prev in zip((a, b), prior[:2]))
            sync = x[:-1] if linear else (x[:-1]+2*x[1:])/3
            rows[rate, key] = hits, ref, pulse_runs(rate, trace.force_n, sync)[0][2]
        return rows, dict(rows=len(rows), mismatches=mismatches, error=float(max(errors)),
                          refinement=float(max(changes)))

    def release_echo(self, *, rates_hz: list, held_ms: float):
        rows, summary = self._hits(rates_hz, False, lambda row: row['us'] == 0)

        def returns(ms, amplitude):
            return [len(rows[rate, (0, ms, 0, amplitude)][0])-1 for rate in rates_hz]

        return dict(**summary, short=max(returns(.25, 7)), long=min(returns(5, 7)),
                    held=min(returns(held_ms, 7)), silent=max(returns(5, 0)))

    def power_rate(self, *, rates_hz: list, times_us: list):
        rows, summary = self._hits(rates_hz, False, lambda r: r['ms'] == 5 and r['echo'] == 7)
        rise, drop, loops, speeds, elastic = [], [], [], [], []
        for rate in rates_hz:
            losses, rebounds = [], []
            for us in times_us:
                hits, ref, sync = rows[rate, (0, 5, us, 7)]
                losses.append(sync)
                if us == 0:
                    elastic.append(abs(sync))
                rebounds.append(hits[0, 0]/.008-1.5)
                loops.append(abs(hits[0, 2]-ref[0, 2]))
                speeds.append(abs(hits[0, 0]-ref[0, 0])/.008)
            rise.append(min(np.diff(losses)))
            drop.append(min(-np.diff(rebounds)/rebounds[0]))
        return dict(**summary, rise=float(min(rise)), drop=float(min(drop)),
                    loop_error=float(max(loops)), speed_error=float(max(speeds)),
                    elastic=max(elastic))

    def complete_impacts(self, *, rates_hz: list):
        rows, summary = self._hits(rates_hz, True, lambda r: True)
        return dict(**summary, single=max(len(rows[r, (1, 0, 0, 7)][0]) for r in rates_hz),
                    multiple=min(len(rows[r, (4, 0, 0, 7)][0]) for r in rates_hz))

    def patch_memory(self, *, rates_hz: list, patch_m: float, strength: float):
        law = FeltLaw(.008, 2e9, 2.3)
        pins = {(r['width'], r['memory']): r['results'][-1] for r in measured('modal')}
        work, levels, loops, speeds, balance = [], [], [], [], []
        contrast, hysteresis, rebound = [], [], []
        for rate in rates_hz:
            samples = []
            for width, memory in [(0., 0.), (patch_m, 0.), (patch_m, strength)]:
                wire = WirePatch(tuple(110*n for n in range(1, 33)), .004, .13, width)
                ref = pins[width, memory]
                result = self.patch.release(law, wire, ref['speed'], rate, .008,
                                            strength=memory, relaxation_s=.00025)
                total = result.energy_j.sum()
                fraction = result.energy_j[16:].sum()/total
                samples.append((fraction, result.loop_j, result.velocity_m_s))
                work.append(abs(total-.005))
                levels.append(abs(10*np.log10(fraction/ref['upper'])))
                loops.append(abs(result.loop_j-ref['loop']))
                speeds.append(abs(result.velocity_m_s-ref['velocity']))
                given = .5*law.mass_kg*(ref['speed']**2-result.velocity_m_s**2)
                balance.append(abs(given-total-result.loop_j))
            point, broad, relaxing = samples
            contrast.append(10*np.log10(broad[0]/point[0]))
            hysteresis.append(1000*(relaxing[1]-broad[1]))
            rebound.append(abs(relaxing[2]/broad[2]-1))
        return dict(rows=len(work), work_error=float(max(work)), level_error=float(max(levels)),
                    loop_error=float(max(loops)), speed_error=float(max(speeds)),
                    width_db=float(min(contrast)), memory_mj=min(hysteresis),
                    rebound=float(min(rebound)), balance=float(max(balance)))

    def return_string_pulse(self, *, position_m: float):
        # A wave travels 1 cm per frame. At a fixed end its velocity
        # reverses. The two paths meet in phase after a whole round trip.
        force = np.zeros(215)
        force[0] = 2.
        string = FixedStringPoint(1., position_m, 200., .008)
        expected = np.zeros(len(force)+1)
        delays = (round(200*position_m), round(200*(1-position_m)))
        for delay in delays:
            expected[delay] -= .625
        expected[200] += 1.25
        actual = self.port.returns(string, force, 20000)
        repeat = self.port.returns(string, force, 20000)
        return dict(cases=len(delays), error=float(max(abs(actual-expected))),
                    early=float(max(abs(actual[:min(delays)]))),
                    repeat=float(max(abs(actual-repeat))))
