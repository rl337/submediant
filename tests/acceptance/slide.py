"""Compare wind motion against independent geometric and pressure solutions."""
from functools import cache
from itertools import product
from math import ceil, exp, log, pi, sqrt

import numpy as np

from submediant.component_model import require
from submediant.wind_acoustics import BoreSection, BoreSolver, Cylinder, SidePort, SplitPort
from submediant.wind_motion import Articulation, Ramp, SlidePackets, WindControls
from submediant.wind_valve import ValveScattering

from .reed import nodal, extrema


OBSERVATIONS = {
    "branch_return": ("cases", "wrong_exits", "pressure_error", "energy_error_j", "improved"),
    "step_power": ("cases", "pressure_error_pa", "power_error_w", "improvement_w"),
    "elbow_work": ("cases", "travel_error_s", "ratio_error", "energy_error_j",
                   "extension_error_m", "improved", "work_signs"),
    "pad_transition": ("cases", "area_error_mm2", "peak_error_hz", "register_errors",
                       "upper", "control_errors", "repeatable"),
    "slide_attack": ("cases", "return_error_s", "frame_errors", "upper_errors",
                     "pressure_error_pa", "frequency_error_hz", "control_errors", "repeatable"),
    "wind_gap": ("cases", "pressure_error_pa", "control_errors", "repeatable"),
}


class SlideActions:
    def __init__(self, packets: SlidePackets, controls: WindControls, bore: BoreSolver,
                 valve: ValveScattering):
        self.packets, self.controls, self.bore, self.valve = packets, controls, bore, valve

    def branch_return(self, *, dimensions_m: list, reopen: list, loss_per_s: list, rate: int):
        errors = []
        wrong = improved = 0
        for (length, radius), start, loss in product(dimensions_m, reopen, loss_per_s):
            leg = round(rate*length/344)
            count = ceil(start/leg)
            frame = count*leg
            stored = exp(-2*loss*start/rate)/rate
            returned = exp(-2*loss*frame/rate)/rate
            pressure = sqrt(returned*rate*1.2*344/(pi*radius**2))
            silent = (self.valve.junction(1.) @ [0., 0., 0.])[0]**2/rate
            result = self.packets.release(Cylinder(length, radius), 1., start, loss, rate)
            wrong += result.frame != frame or result.toward_tail != bool(count % 2)
            improved += abs(result.returned_j-returned) < abs(silent-returned)
            errors.append((result.pressure_pa/pressure-1, result.stored_j-stored,
                           result.returned_j-returned, result.lost_j-(1/rate-returned),
                           result.returned_j+result.lost_j-1/rate))
        worst = np.max(np.abs(errors), axis=0)
        return dict(cases=len(errors), wrong_exits=wrong, pressure_error=worst[0],
                    energy_error_j=worst[1:].max(), improved=improved)

    def step_power(self, *, radius_m: float, ratios: list, opposing_pa: list):
        errors, reduction = [], 0.
        for ratio, b in product(ratios, opposing_pa):
            incident = np.array([1., b])
            z = 1.2*344/(pi*radius_m**2*np.array([1., ratio]))
            pressure = 2*(1+ratio*b)/(1+ratio)
            target = pressure*(2*incident-pressure)/z
            swapped = (incident**2-incident[::-1]**2)/z
            out = np.array(self.packets.scatter(Cylinder(1., radius_m),
                                                Cylinder(1., radius_m*sqrt(ratio)), 1., b))
            power = (incident**2-out**2)/z
            error = abs(power-target).max()
            reduction += abs(swapped-target).max()-error
            errors.append((abs(incident+out-pressure).max(), error, abs(power.sum())))
        pressure, *powers = np.max(errors, axis=0)
        return dict(cases=len(errors), pressure_error_pa=pressure, power_error_w=np.max(powers),
                    improvement_w=reduction)

    def elbow_work(self, *, length_m: float, turn_s: float, travel_m: float,
                   launches_s: list, packet_s: float, rate: int):
        errors, control, signs = [], [], set()
        for d, launch in product((0., travel_m), launches_s):
            hand = (Ramp(0., turn_s, 0., d), Ramp(turn_s, turn_s, d, 0.))
            speed = d/turn_s
            if 344*(turn_s-launch) >= length_m/2+d:
                velocity, offset = speed, length_m/2
            else:
                velocity, offset = -speed, length_m/2+2*d
            hit = (offset+344*launch)/(344-velocity)
            require(0 < hit < 2*turn_s and abs(hit-turn_s) > packet_s, "Packet crosses turn")
            ratio = (344-velocity)/(344+velocity)
            target = np.array([2*(hit-launch), ratio, (ratio-1)*packet_s])
            frozen = (length_m+2*speed*(turn_s-abs(launch-turn_s)))/344
            control.append(abs([frozen, 1., 0.]-target))
            actual = self.packets.packet(hand, launch, length_m, rate, packet_s, 1.)
            errors.append([*abs(actual-target), abs((actual[1]-1)*packet_s-actual[2])])
            if d and actual[2]:
                signs.add(actual[2] > 0)
        fixed, extended = [self.packets.arrival((Ramp(0., turn_s, d, d),), 0., length_m, rate)
                           for d in (0., travel_m)]
        worst = np.max(errors, axis=0)
        return dict(cases=len(errors), travel_error_s=worst[0], ratio_error=worst[1],
                    energy_error_j=worst[2:].max(), work_signs=len(signs),
                    extension_error_m=abs(344*(extended-fixed)-2*travel_m),
                    improved=int(np.sum(np.sum(errors, axis=0)[:3] < np.sum(control, axis=0))))

    def pad_transition(self, *, lengths_m: list, radius_m: float, chimney_m: float,
                       hole_radius_m: float, ramp_s: float, stagger_s: float, drive_hz: float):
        hz = 50.125+.5*np.arange(4700)
        side = Cylinder(chimney_m, hole_radius_m)

        def meter(a, b, impedance):
            first, second = hz[extrema(impedance)[:2]]
            return pi*(1000*hole_radius_m)**2*(a+b), first, abs(second-drive_hz) < abs(first-drive_hz)

        def port(f):
            return SplitPort(side, f) if 0 < f < 1 else SidePort(side, bool(f))

        def snapshot(a, b):
            ports = [None, port(a), port(1.), port(b), port(1.)]
            sections = [BoreSection(Cylinder(length, radius_m), p)
                        for length, p in zip(lengths_m, ports, strict=True)]
            load = self.bore.characteristic(sections[-1].tube)/9
            return meter(a, b, np.array([self.bore.impedance(sections, f, load) for f in hz]))

        @cache
        def reference(a, b):
            return meter(a, b, nodal(hz, lengths_m, radius_m, side, a, 0., 0., b))

        def series():
            observe = cache(snapshot)
            rows = []
            for opening, closing in [(0., stagger_s), (0., 0.), (stagger_s, 0.)]:
                up, down = Ramp(opening, ramp_s, 0., 1.), Ramp(closing, ramp_s, 1., 0.)
                for i in range(9):
                    rows.append(observe(*self.controls.openings((up, down), i*.002)))
            return rows

        early = [0., .25, .5, .75, 1., 1., 1., 1., 1.]
        delayed = [0.]*4+early[:5]
        target = [reference(a, 1-b) for up, down in [(early, delayed), (early, early), (delayed, early)]
                  for a, b in zip(up, down, strict=True)]
        current = series()
        area, peak, labels = abs(np.array(current)-target).T
        misses = abs(np.array(target)-snapshot(1., 0.)) > [1e-9, .5, 0.]
        return dict(cases=len(current), area_error_mm2=area.max(), peak_error_hz=peak.max(),
                    register_errors=labels.sum(), upper=sum(row[2] for row in current),
                    control_errors=misses.any(axis=1).sum(), repeatable=current == series())

    def slide_attack(self, *, length_m: float, travel_m: float, movement_s: float,
                     ring_s: float, rate: int, blocks: list):
        hand = Ramp(0., movement_s, 0., travel_m)
        end = length_m+2*travel_m

        def play(gesture, block):
            low = high = 0.
            onset = intended = arrival = None
            upper = False
            for i in frames(round(.08*rate), block):
                low, high = self.controls.attack((low, high), gesture, i/rate, 1., ring_s, rate)
                require(np.isfinite(low) and np.isfinite(high), "Nonfinite modal pressure")
                upper |= high >= .5
                if onset is None and max(low, high) >= .5:
                    onset = i+1
                if intended is None and low >= .5:
                    intended = i+1
                if arrival is None and hand.at((i+1)/rate) >= travel_m:
                    arrival, residual = i+1, high
            require(None not in (onset, intended, arrival), "Unresolved brass gesture")
            hz = self.bore.air.speed_m_s/(4*(length_m+2*hand.at(arrival/rate)))
            echo = self.packets.arrival((hand,), gesture.launch_s, length_m, rate)
            return echo, onset, intended, arrival, upper, residual, hz

        errors, repeatable, misses = [], True, 0
        rise = ring_s*log(2)
        instant = (end/344, ceil(rise*rate), ceil(rise*rate), 0, False, 0., 344/(4*end))
        for tongue, breath, lip in product((0., movement_s), repeat=3):
            launch = max(tongue, breath)
            change = max(launch, lip)
            echo = launch+end/344 if launch else length_m/(344-travel_m/movement_s)
            high = (1-exp(-(change-launch)/ring_s))*exp(-(movement_s-change)/ring_s)
            target = np.array([echo, ceil((launch+rise)*rate), ceil((change+rise)*rate),
                               round(movement_s*rate), lip-launch >= rise, high, 344/(4*end)])
            misses += bool((abs(instant-target) > [1e-9, 0, 0, 0, 0, 1e-8, 1e-8]).any())
            observed, replay = [play(Articulation(tongue, breath, lip), b) for b in blocks]
            repeatable &= observed == replay
            errors.append(abs(observed-target))
        worst = np.max(errors, axis=0)
        return dict(cases=len(errors), return_error_s=worst[0], frame_errors=worst[1:4].max(),
                    upper_errors=worst[4], pressure_error_pa=worst[5], frequency_error_hz=worst[6],
                    control_errors=misses, repeatable=repeatable)

    def wind_gap(self, *, gestures: list, gaps_s: list, mouth_s: float, pipe_s: float,
                 after_s: float, rate: int, blocks: list):
        def step(t):
            return 1-(pipe_s*exp(-t/pipe_s)-mouth_s*exp(-t/mouth_s))/(pipe_s-mouth_s)

        def play(mode, gap, block):
            state = (1., 1.)
            end = round(gap*rate)
            for i in frames(end+round(after_s*rate), block):
                supply = float(i >= end or mode != "breath")
                gate = float(i >= end or mode != "tongue")
                gain = float(i >= end or mode != "mute")
                state, output = self.controls.pressure(state, supply, gate, mouth_s, pipe_s, rate, gain)
                if i+1 == end:
                    mouth, pipe = state
                    audible = output
            return mouth, pipe, audible, state[1], output

        errors, misses, repeatable = [], 0, True
        cold = [1., 0., 0., 1-exp(-after_s/pipe_s)]
        for mode, gap in product(gestures, gaps_s):
            if mode == "tongue":
                residual = exp(-gap/pipe_s)
                later = 1-(1-residual)*exp(-after_s/pipe_s)
                target = np.array([1., residual, residual, later])
            elif mode == "breath":
                residual = 1-step(gap)
                target = np.array([exp(-gap/mouth_s), residual, residual, 1-step(gap+after_s)+step(after_s)])
            else:
                require(mode == "mute", "Unknown wind gesture")
                target = np.array([1., 1., 0., 1.])
            # Once the gate reopens, the audible outlet must recover with the pipe.
            observed, replay = [play(mode, gap, b) for b in blocks]
            repeatable &= observed == replay
            errors.append(abs(observed-np.append(target, target[-1])))
            misses += bool(max(abs(cold-target)) > 1e-8)
        return dict(cases=len(errors), pressure_error_pa=np.max(errors), control_errors=misses,
                    repeatable=repeatable)


def frames(count, block):
    for start in range(0, count, block):
        yield from range(start, min(count, start+block))
