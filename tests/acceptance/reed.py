"""Measure inward reed response against independently discretized contact."""
from bisect import bisect_right
from itertools import product
from math import acos, cos, pi, sin, tau

import numpy as np
from scipy.integrate import odeint

from submediant.component_model import require
from submediant.reed_motion import (BladeContact, ContactImpulse, ReedDrive, ReedInlet,
                                    ReedResonator, TonguedReed)
from submediant.wind_excitation import WindMode, WindRegister
from submediant.wind_acoustics import (BoreSection, BoreSolver, Cylinder, ReedLoading,
                                      ReedSolver, SidePort, SplitPort)


OBSERVATIONS = {
    "inward_stability": ("cases", "correct", "error"),
    "blade_impact": ("cases", "worst", "refining", "bypass", "change", "shortest_ms"),
    "tongue_release": ("time", "shift", "peak", "velocity", "closed", "min_change", "max_change"),
    "reed_wander": ("match", "parity", "motion", "stable", "gain", "breath", "quiet", "unstable"),
    "matched_returns": ("timing_error", "reflection_error", "flow_error", "spurious"),
    "vent_impedance": ("cases", "relative_error", "frequency_error_hz", "complex_error",
                       "worst_reduction", "opening_db", "taper_db", "compliance_db"),
    "reed_response": ("reference_change_db", "label_errors", "up_scored", "down_scored",
                      "onset_pa", "extinction_pa", "control_db", "mean_db", "worst_db",
                      "improved", "reduction_db", "grazing_distance", "closed_fraction"),
    "reed_stop": ("gap_error", "gap_reduction", "bypass_error", "loaded_stops", "load_error"),
    "contact_impulses": ("calls", "relative_error", "fine_difference", "total_reduction"),
}


class SpringBank:
    """Solve the linear balance between successive finite spring engagements."""
    def __init__(self, count):
        self.count = count
        self.bounds = []
        self.preload = [0.]
        for i in range(count):
            depth = .70+.30*(i+.5)/count
            self.bounds.append(depth*(1+i/count)-self.preload[-1])
            self.preload.append(self.preload[-1]+depth/count)

    def gap(self, drop):
        n = bisect_right(self.bounds, drop)
        return max(0., 1.-(drop+self.preload[n])/(1+n/self.count))


def spectrum(signal, resolution):
    require(np.isfinite(signal).all(), "Nonfinite pressure")
    if np.mean(signal**2) < .01**2:
        return "silent", None
    size = len(signal)*32
    power = abs(np.fft.rfft(signal*np.hanning(len(signal)), n=size))**2
    peak = int(power.argmax())
    require(peak > 0, "Unresolved fundamental")
    if peak*resolution/size > 1.5:
        return "squeal", None
    ratio = power[peak*np.arange(6, 11)].sum()/power[peak]
    return "active", 10*np.log10(max(1e-16, ratio))


def reference(bank, state, mouth, bypass, times, tolerance):
    def derivative(values, time):
        p, q = values
        d = float(mouth-p)
        return .4*(bank.gap(d)+bypass)*d/(d*d+.0001)**.25-q-p/22, p

    states, info = odeint(derivative, state, times, rtol=tolerance, atol=tolerance,
                          hmax=tau/24, full_output=True)
    require(info["message"] == "Integration successful.", "Unresolved spring bank")
    return states[-1], states[1:, 0]


class ReedActions:
    def __init__(self, resonator: ReedResonator, impulse: ContactImpulse, bore: BoreSolver,
                 loading: ReedSolver, mode: WindMode, detector: WindRegister,
                 player: TonguedReed, contact: BladeContact):
        self.mode, self.detector, self.player, self.contact = mode, detector, player, contact
        self.loading = loading
        self.resonator, self.impulse, self.bore = resonator, impulse, bore

    def inward_stability(self, *, pressures_pa: list, seeds_pa: list, rates: list):
        return incremental_check(self.mode, pressures_pa, seeds_pa, rates)

    def blade_impact(self, *, speeds_m_s: list, leaks: list, steps: list):
        mass, stiffness, damping = 1e-5, 2000., .6
        errors, spans, leaks_error, movement = [], [], [], []
        for n in steps:
            row = []
            for speed in speeds_m_s:
                reference = impact_reference(speed, mass, damping)
                values = []
                for leak in leaks:
                    result = self.contact.collide(mass, stiffness, damping, speed,
                                                  pi*np.sqrt(mass/stiffness)/n)
                    values.append([result.impulse_ns, result.rebound_m_s, result.dissipated_j])
                    require(0 < result.rebound_m_s < speed and result.dissipated_j > 0,
                            'Unexpected rebound')
                    spans.append(result.duration_s)
                    flow = self.resonator.flow(ReedDrive(22., .4, .01, leak), 1.30)
                    leaks_error.append(abs(flow-.4*leak*1.30/(1.30**2+.0001)**.25))
                movement.append(np.max(np.ptp(values, axis=0)))
                row.extend(abs(values/reference-1).flatten())
            errors.append(row)
        return dict(cases=len(spans), worst=float(max(errors[-1])),
                    refining=bool(np.all(np.diff(np.sum(errors, axis=1)) < 0)),
                    bypass=float(max(leaks_error)), change=float(max(movement)),
                    shortest_ms=float(min(spans)*1000))

    def tongue_release(self, *, resolutions: list, releases_ms: list, swept: list):
        time, shift, peak, velocity, closed, differences = [], [], [], [], [], []
        targets = [release_reference(coefficient, 2048, 4) for coefficient in swept]
        for n in resolutions:
            mouth = np.full(5*n, .45)
            readings = []
            for coefficient, target in zip(swept, targets):
                inlet = ReedInlet(ReedDrive(22., .4, .01, 0.), 8., .2, coefficient, .08)
                silent = self.player.respond(inlet, mouth, n, len(mouth))
                closed.append(np.max(abs(silent.pressure)))
                row = []
                for ms in releases_ms:
                    frame = n*ms//5
                    trace = self.player.respond(inlet, mouth, n, frame)
                    p = trace.pressure
                    closed.append(np.max(abs(np.array([p, trace.gap, trace.flow])[:, :frame])))
                    drops = mouth-p
                    slit = .4*trace.gap*drops/(drops*drops+.0001)**.25
                    velocity.append(np.max(abs(trace.flow-slit+coefficient*trace.velocity)))
                    value = release_reading(trace.gap, p, frame, n)
                    time.extend(abs(value[:2]-frame/n-target[:2]))
                    peak.append(abs(value[2]-target[2]))
                    row.append(value)
                shift.extend(abs(row[1][:2]-row[0][:2]-1))
                readings.append(row)
            differences.extend(abs(np.diff(np.array(readings)[:, :, 2], axis=0)).flatten())
        return dict(time=float(max(time)), shift=float(max(shift)), peak=float(max(peak)),
                    velocity=float(max(velocity)), closed=float(max(closed)),
                    min_change=float(min(differences)), max_change=float(max(differences)))

    def reed_wander(self, *, resolutions: list, mouths: list, depth: float):
        from scipy.optimize import brentq
        inlet = ReedInlet(ReedDrive(22., .4, .01, 0.), 8., .2, 0., .08)
        matching, parity, motion, counts = [], [], [], []
        for n in resolutions:
            t = tau*np.arange(10*n)/n
            labels = classify_windows(self.detector, np.r_[np.sin(t), np.sin(3*t)], n)
            require(labels == ['intended', 'twelfth'] and flips(labels) == 1, 'Register control')
            wave = np.r_[np.zeros(20*n), np.sin(tau*np.arange(120*n)/(40*n))]
            trial = []
            for mouth in mouths:
                constant = np.full(len(wave), mouth)
                flat = self.player.respond(inlet, constant, n, 0)
                breath = self.player.respond(inlet, constant + depth*wave, n, 0)

                def levels(values):
                    windows = values[20*n:].reshape(12, -1)
                    return 10*np.log10(np.mean(windows**2, axis=1))

                baseline = levels(flat.output)

                def change(values):
                    return np.sqrt(np.mean((levels(values)-baseline)**2))

                target = change(breath.output)
                require(target > .01, 'Unresolved level modulation')
                amount = brentq(lambda scale: change(flat.output*10**(wave*scale/20))-target,
                                0., 200.)
                gain = self.player.respond(inlet, constant, n, 0, 10**(wave*amount/20))
                matching.append(abs(change(gain.output)-target))
                parity.append(np.max(abs(np.array([gain.gap-flat.gap, gain.pressure-flat.pressure,
                                                    gain.velocity-flat.velocity]))))
                motion.append(max(abs(breath.gap-flat.gap)))
                for trace in (gain, breath):
                    labels = classify_windows(self.detector, trace.pressure[20*n:], n)
                    trial.append((flips(labels), labels.count('quiet'), labels.count('unstable')))
            counts.append(trial)
        results = np.array(counts[0])
        return dict(match=float(max(matching)), parity=float(max(parity)), motion=float(min(motion)),
                    stable=all(row == counts[0] for row in counts),
                    gain=int(results[::2, 0].sum()), breath=int(results[1::2, 0].sum()),
                    quiet=int(results[:, 1].sum()), unstable=int(results[:, 2].sum()))

    def reed_response(self, *, levels_pa: list, held_pa: list, bypass: float, point_db: list,
                      springs: list, tolerances: list, adaptive: bool, periods: int,
                      window: int, resolution: int):
        drive = ReedDrive(22., .4, .01, bypass)
        times = np.linspace(0., periods*tau, periods*resolution+1)
        coarse, fine = map(SpringBank, springs)
        low, high = tolerances
        initial = refined = trial = (0., 0.)
        changes, old, new, grazing, closed = [], [], [], [], []
        onset = extinction = None
        last = "silent"
        up = down = errors = 0
        path = levels_pa + levels_pa[-2::-1]
        for i, (pa, point) in enumerate(zip(path, point_db, strict=True)):
            mouth = pa/3000
            initial, before = reference(coarse, initial, mouth, bypass, times, low)
            refined, target = reference(fine, refined, mouth, bypass, times, high)
            trial, measured = self.resonator.sustain(drive, trial, mouth, periods, resolution,
                                                     high if adaptive else None)
            n = window*resolution
            label, expected = spectrum(target[-n:], resolution)
            prior, check = spectrum(before[-n:], resolution)
            state, actual = spectrum(measured[-n:], resolution)
            require(prior == label, "Reference label changed on refinement")
            require((point if isinstance(point, str) else "active") == label,
                    "Point control and reference disagree on activity")
            errors += state != label
            ascending = i < len(levels_pa)
            if ascending and onset is None and state != "silent":
                onset = pa
            if not ascending and extinction is None and state == "silent" and last != "silent":
                extinction = pa
            last = state
            if label == "active":
                drops = mouth-target[-n:]
                grazing.append(abs(max(drops)-1.15))
                closed.append(np.mean(drops >= 1.15))
                if pa in held_pa:
                    require(actual is not None, "Missing sustained reed spectrum")
                    changes.append(abs(expected-check))
                    old.append(abs(expected-point))
                    new.append(abs(expected-actual))
                    up += ascending
                    down += not ascending
        return dict(reference_change_db=max(changes), label_errors=errors, up_scored=up,
                    down_scored=down, onset_pa=onset, extinction_pa=extinction,
                    control_db=np.mean(old), mean_db=np.mean(new), worst_db=max(new),
                    improved=int(np.sum(np.array(new) < old)), reduction_db=np.mean(old)-np.mean(new),
                    grazing_distance=min(grazing), closed_fraction=max(closed))

    def reed_stop(self, *, drops: list, bypass: float, springs: int):
        bank = SpringBank(springs)
        sealed, leaking = (ReedDrive(22., .4, .01, b) for b in (0., bypass))
        gaps, flows, reactions = [], [], []
        saved = loaded = 0
        for d in drops:
            gap = self.resonator.lay.gap(d)
            load = self.resonator.lay.reaction(d)
            dry = self.resonator.flow(sealed, d)
            wet = self.resonator.flow(leaking, d)
            require(np.isfinite([gap, load, dry, wet]).all(), "Nonfinite stop response")
            target = bank.gap(d)
            gaps.append(abs(target-gap))
            point = max(0., 1.-min(d, (d+.85)/2))
            saved += abs(target-point)-gaps[-1]
            flows.append(abs(wet-dry-.4*bypass*d/(d*d+.0001)**.25))
            reactions.append(abs(max(0., d-1.15)-load))
            loaded += load > 0 and gap == dry == 0 and wet > 0
        return dict(gap_error=max(gaps), gap_reduction=saved, bypass_error=max(flows),
                    loaded_stops=loaded, load_error=max(reactions))

    def contact_impulses(self, *, excesses: list, phases: list, cells: int, subdivisions: int):
        errors, differences, work = [], [], []
        reduction = 0.
        for excess in excesses:
            a = acos(1-2*excess)
            exact = 2*a*(excess-.5)+sin(a)
            for phase in phases:
                def midpoint(n):
                    times = (np.arange(n)+.5)*tau/n
                    return tau*np.mean(np.maximum(0., excess+.5*(np.cos(times-phase)-1)))

                calls = 0

                def force(t):
                    nonlocal calls
                    calls += 1
                    return excess+.5*(cos(t-phase)-1)

                observed = self.impulse.integrate(force, tau, .5, cells, subdivisions)
                require(np.isfinite(observed), "Nonfinite impulse")
                work.append(calls)
                errors.append(abs(observed/exact-1))
                differences.append(abs(observed-midpoint(cells*subdivisions)))
                reduction += abs(midpoint(cells)-exact)-abs(observed-exact)
        return dict(calls=max(work), relative_error=max(errors),
                    fine_difference=max(differences), total_reduction=reduction)

    def matched_returns(self, *, distances_m: list, areas: list, rate_hz: int, speed_m_s: float):
        timing, pressure, flow = [], [], []
        spurious = 0
        for distance, ratio in product(distances_m, areas):
            returned, tapped = self.bore.matched_branch([1.], distance, rate_hz, ratio, speed_m_s)
            require(np.isfinite(returned).all() and np.isfinite(tapped).all(), "Nonfinite pulse")
            indices = np.flatnonzero(returned)
            side = np.flatnonzero(tapped)
            if ratio:
                require(len(indices) == 1, "Missing or multiple branch returns")
                require(len(side) == 1, "Missing or multiple side pulses")
                timing.extend((abs(indices[0]-round(2*distance*rate_hz/speed_m_s)),
                               abs(side[0]-round(distance*rate_hz/speed_m_s))))
            else:
                spurious += len(indices)+len(side)
            pressure.append(abs(min(returned)+ratio/(2+ratio)))
            flow.append(abs(max(tapped)-2*ratio/(2+ratio)))
        return dict(timing_error=int(max(timing)), reflection_error=max(pressure),
                    flow_error=max(flow), spurious=spurious)

    def vent_impedance(self, *, lengths_m: list, radius_m: float, chimney_m: float,
                       hole_radius_m: float, start_hz: float, step_hz: float, bins: int,
                       openings: list, tapers: list, compliances: list):
        side = Cylinder(chimney_m, hole_radius_m)
        hz = start_hz+step_hz*np.arange(bins)

        def response(fraction, taper, compliance, middle):
            radii = np.linspace(radius_m, radius_m*(1+taper), len(lengths_m))
            ports = [None, SplitPort(side, fraction) if 0 < fraction < 1 else
                     SidePort(side, bool(fraction)), SidePort(side, True),
                     SidePort(side, middle), SidePort(side, True)]
            sections = [BoreSection(Cylinder(d, r), port)
                        for d, r, port in zip(lengths_m, radii, ports, strict=True)]
            load = self.bore.characteristic(sections[-1].tube)/9
            reed = ReedLoading(compliance*1.2*344**2, 0., 900., .12)
            z = np.array([self.bore.impedance(sections, f, load) for f in hz])
            if compliance:
                z = 1/(1/z+np.array([self.loading.admittance(reed, f) for f in hz]))
            return z

        binary = {(opened, middle): response(float(opened), 0., 0., middle)
                  for opened, middle in product((False, True), repeat=2)}
        errors, control, levels = [], [], {}
        for key in product(openings, tapers, compliances, (False, True)):
            opening, taper, compliance, middle = key
            target = nodal(hz, lengths_m, radius_m, side, opening, taper, compliance, middle)
            z = response(*key)
            scale = np.linalg.norm(target)
            control.append(np.linalg.norm(binary[opening >= .5, middle]-target)/scale)
            expected, actual = extrema(target), extrema(z)
            errors.append((np.linalg.norm(z-target)/scale, max(abs(hz[actual]-hz[expected])),
                           max(abs(z[actual]/target[expected]-1))))
            levels[key] = 20*np.log10(abs(z[actual[:2]]))
        changes = []
        for i in range(3):
            changes.append(max(max(abs(v-levels[k[:i]+(0.,)+k[i+1:]]))
                               for k, v in levels.items() if k[i]))
        relative, frequency, value = np.max(errors, axis=0)
        return dict(cases=len(levels), relative_error=relative, frequency_error_hz=frequency,
                    complex_error=value, worst_reduction=max(control)-relative,
                    opening_db=changes[0], taper_db=changes[1], compliance_db=changes[2])


def extrema(z):
    require(np.isfinite(z).all(), "Invalid impedance")
    indices = []
    for sign in (1, -1):
        magnitude = sign*abs(z)
        peaks = np.flatnonzero((magnitude[1:-1] > magnitude[:-2]) &
                               (magnitude[1:-1] > magnitude[2:]))[:2]+1
        require(len(peaks) == 2, "Unresolved vent extrema")
        indices.extend(peaks)
    return indices


def nodal(hz, lengths, radius, side, opening, taper, compliance, middle):
    """Independently enforce flow balance at all six nodes in SI units."""
    k = tau*hz/344
    y = np.zeros((len(hz), 6, 6), complex)
    for i, length in enumerate(lengths):
        characteristic = pi*(radius*(1+taper*i/4))**2/(1.2*344)
        y[:, i, i] -= 1j*characteristic/np.tan(k*length)
        y[:, i+1, i+1] -= 1j*characteristic/np.tan(k*length)
        y[:, i, i+1] = y[:, i+1, i] = 1j*characteristic/np.sin(k*length)
    t = np.tan(k*side.length_m)
    for i, f in enumerate((opening, 1., float(middle), 1.), 1):
        y[:, i, i] += 1j*pi*side.radius_m**2/(1.2*344)*((1-f)*t-f/t)
    y[:, -1, -1] += 9*characteristic
    y[:, 0, 0] += 1j*tau*hz*compliance
    drive = np.zeros((len(hz), 6, 1))
    drive[:, 0, 0] = 1.
    return np.linalg.solve(y, drive)[:, 0, 0]


def incremental_check(mode, pressures_pa, seeds_pa, rates):
    from scipy.signal import find_peaks
    errors, signs = [], []
    for pressure, seed, rate in product(pressures_pa, seeds_pa, rates):
        b = pressure/3000
        expected = (60*(3*b-1)/np.sqrt(b)-40)/2
        y = mode.traces([b], seed, rate, int(rate*.16), 200, 40., 120.)[:, 0]
        peaks = find_peaks(y)[0]
        peaks = peaks[peaks >= rate*.10]
        measured = np.polyfit(peaks/rate, np.log(y[peaks]), 1)[0]
        errors.append(abs(measured-expected))
        signs.append(measured*expected > 0)
    return dict(cases=len(errors), correct=all(signs), error=float(max(errors)))


def release_reading(gap, pressure, release, resolution):
    def crossing(values, threshold):
        matches = np.flatnonzero(values > threshold)
        return float(matches[0]/resolution) if len(matches) else -1.

    return np.array([crossing(gap, .05), crossing(abs(pressure), .03),
                     max(abs(pressure[release:release+resolution]))])


def release_reference(swept, resolution, periods):
    from scipy.integrate import solve_ivp

    def rhs(_, state):
        x, velocity, p, q, r, s = state
        drop = .45-p-r
        flow = .4*max(0, x)*drop/(drop**2+.0001)**.25-swept*velocity
        return (velocity, 64*(1-drop-x)-3.2*velocity,
                flow-q-p/22, p, flow-3*s-.08*r, 3*r)

    t = np.arange(periods*resolution)*(tau/resolution)
    result = solve_ivp(rhs, (0, periods*tau), np.zeros(6), t_eval=t, method='DOP853',
                       rtol=1e-10, atol=1e-12)
    require(result.success, 'Invalid adaptive release')
    x, _, p, _, r, _ = result.y
    return release_reading(x, p+r, 0, resolution)


def impact_reference(speed, reduced_kg, damping_s_m):
    from scipy.optimize import brentq
    # Integrate v/(1+a v) dv = -k/m delta d(delta) once around contact.
    def integral(velocity):
        u = damping_s_m*velocity
        return u-np.log1p(u)

    rebound = brentq(lambda v: integral(-v)-integral(speed), 0., speed)
    return np.array([reduced_kg*(speed+rebound), rebound,
                     .5*reduced_kg*(speed**2-rebound**2)])


def flips(labels):
    active = {'intended', 'octave', 'twelfth'}
    return sum(a in active and b in active and a != b for a, b in zip(labels, labels[1:]))


def classify_windows(detector, samples, resolution):
    return [detector.classify(w-w.mean(), resolution, 1e-5, .8)
            for w in np.reshape(samples, (-1, 10*resolution))]
