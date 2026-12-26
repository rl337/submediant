"""Observe supply transients and free reed responses against independent solutions."""
from math import asinh, hypot, log2, sqrt, tau

import numpy as np
from scipy.integrate import solve_ivp

from submediant.air_supply import FreeReed, TonguePair, WindChest, WindSupply
from submediant.component_model import require


OBSERVATIONS = {
    "chest_recovery": ("pressure_error_pa", "recovery_error_ms", "improved", "sag_centipa",
                       "recovery_ms", "loss_ul_s", "refinement_pa"),
    "chest_isolation": ("idle_pa", "loaded_error_pa", "sag_centipa"),
    "tongue_flow": ("relative_error", "beats_tip", "signed", "plate_ml_s"),
    "tongue_onset": ("error_pa", "beats_tip", "target_centipa", "tip_centipa"),
    "tongue_span": ("error_cents", "isolated_error_cents", "beats_isolated", "growing",
                    "target_millicents"),
}


class SupplyActions:
    def __init__(self, supply: WindSupply, reed: FreeReed):
        self.supply, self.reed = supply, reed

    def chest_recovery(self, *, circuit: dict, extra_m3_s: float):
        chest = WindChest(**circuit)
        rough, fine = (_reference(chest, extra_m3_s, step) for step in (.004, .002))
        target, tick = _measure(chest, fine)
        require(target > 0 and tick == _measure(chest, rough)[1], "Unresolved supply reference")
        sustained, switched = self.supply.trace(chest, _step(extra_m3_s), .001, 2, shared=True)
        sag, recovery = _measure(chest, sustained)
        require(np.array_equal(sustained, switched), "Mismatched shared pressures")
        loss = chest.sustained_m3_s*(1-sqrt(1-sag/chest.nominal_pa))
        return dict(pressure_error_pa=float(max(abs(sustained-fine))),
                    recovery_error_ms=abs(recovery-tick),
                    improved=abs(sag-target) < target and abs(recovery-tick) < tick,
                    sag_centipa=round(sag*100), recovery_ms=recovery, loss_ul_s=round(loss*1e9),
                    refinement_pa=float(max(abs(rough-fine))))

    def chest_isolation(self, *, circuit: dict, extra_m3_s: float):
        chest = WindChest(**circuit)
        demand = _step(extra_m3_s)
        shared, _ = self.supply.trace(chest, demand, .001, 2, shared=True)
        idle, loaded = self.supply.trace(chest, demand, .001, 2, shared=False)
        _measure(chest, idle)
        _measure(chest, shared)
        sag, _ = _measure(chest, loaded)
        return dict(idle_pa=float(max(abs(idle))), loaded_error_pa=float(max(abs(loaded-shared))),
                    sag_centipa=round(100*sag))

    def tongue_flow(self, *, gap_um: float, pressure_pa: float):
        pair = _pair(gap_um)
        speed = np.sign(pressure_pa)*sqrt(2*abs(pressure_pa)/1.2)
        offsets = np.array([-100., -10., 0., 10., 100.])*1e-6
        flow = np.array([self.reed.flow(pair, z, pressure_pa) for z in offsets])
        require(np.isfinite(flow).all(), "Invalid slot flow")
        exact = speed*np.array([_opening(pair, z, True)[0] for z in offsets])
        tip = speed*np.array([_opening(pair, z, False)[0] for z in offsets])
        return dict(relative_error=float(max(abs((flow-exact)/exact))),
                    beats_tip=bool(np.all(abs(flow-exact) < abs(tip-exact))),
                    signed=bool(np.all(flow*pressure_pa > 0)), plate_ml_s=round(float(flow[2])*1e6, 4))

    def tongue_onset(self, *, gap_um: float, direction: int):
        pair = _pair(gap_um)
        ramp = direction*np.arange(1., 1002., 10.)
        observed = _crossing(ramp, [self.reed.mode(pair, p) for p in ramp])
        target, tip = (_crossing(ramp, [_pole(pair, p, 0., sides) for p in ramp])
                       for sides in (True, False))
        error = abs(observed-target)
        return dict(error_pa=error, beats_tip=error < abs(tip-target), target_centipa=round(target*100),
                    tip_centipa=round(tip*100))

    def tongue_span(self, *, gap_um: float, pressure_pa: float):
        pair = _pair(gap_um)
        loads = np.linspace(0., 1., 11)
        target = _modes([_pole(pair, pressure_pa, load, True) for load in loads])
        require(np.all(target[:, 0] > 0), "Inconclusive growing-mode reference")
        observed = _modes([self.reed.mode(pair, pressure_pa, load) for load in loads])
        isolated = _modes([self.reed.mode(pair, pressure_pa)])
        span = _span(target[:, 1])
        error = abs(_span(observed[:, 1])-span)
        pitch_error = max(abs(1200*log2(observed[0, 1]/reference))
                          for reference in (isolated[0, 1], target[0, 1]))
        return dict(error_cents=error, isolated_error_cents=pitch_error,
                    beats_isolated=error < span, growing=bool(np.all(observed[:, 0] > 0)),
                    target_millicents=round(1000*span))


def _step(extra):
    return [extra]*120 + [0.]*800


def _reference(circuit, extra, max_step):
    state = np.zeros(2)
    trace = [0.]
    for count, demand in ((120, extra), (800, 0.)):
        def rates(time, y):
            reservoir, local = y
            feed = circuit.feed_m3_s_pa*(reservoir-local)
            flow = (circuit.sustained_m3_s+demand)*sqrt(1+local/circuit.nominal_pa)
            return [(-circuit.regulator_m3_s_pa*reservoir-feed)/circuit.reservoir_m3_pa,
                    (feed+circuit.sustained_m3_s-flow)/circuit.chest_m3_pa]

        grid = np.arange(count+1)*.001
        result = solve_ivp(rates, (0., grid[-1]), state, method="DOP853", t_eval=grid,
                           rtol=1e-10, atol=1e-11, max_step=max_step)
        require(result.success, "Supply reference failed")
        state = result.y[:, -1]
        trace.extend(result.y[1, 1:])
    return np.asarray(trace)


def _measure(chest, trace):
    require(trace.shape == (921,) and np.isfinite(trace).all() and min(trace) > -chest.nominal_pa,
            "Invalid pressure trace")
    sag = float(-min(trace))
    outside = np.flatnonzero(abs(trace[120:]) > .05*sag)
    tick = int(outside[-1]+1) if len(outside) else 0
    require(tick <= 800, "Incomplete recovery")
    return sag, tick


def _pair(gap_um):
    return TonguePair(gap_um*1e-6, .015, .0024, -250e-6, 280., 335., 12e-6, 100., 40., 2400.)


def _opening(pair, z, sides):
    g, width, length = pair.gap_m, pair.width_m, pair.length_m
    radius = hypot(g, z)
    if not sides:
        return width*radius, width*z/radius
    if z == 0:
        return (width+2*length)*g, 0.
    integral = g*g*asinh(z/g)/z
    return (width*radius + length*(radius+integral),
            width*z/radius + length*(radius-integral)/z)


def _pole(pair, pressure, load, sides):
    # Eliminate pressure and both displacements to get the characteristic polynomial.
    swept, stiffness = pair.effective_m2, pair.stiffness_n_m
    mass = pair.inertance_kg_m4
    area, slope = _opening(pair, pair.offset_m+abs(pressure)*swept/stiffness, sides)
    speed = sqrt(2*abs(pressure)/1.2)
    active, other = tau*pair.blow_hz, tau*pair.draw_hz
    if pressure < 0:
        active, other = other, active
    primary = [1., active/pair.quality, active**2]
    scale = mass*swept*active**2/stiffness
    poly = np.polyadd(np.polymul([mass*area/(1.2*speed), 1.], primary),
                      [scale*swept, scale*slope*speed, 0.])
    if load:
        secondary = [1., other/pair.quality, other**2]
        poly = np.polyadd(np.polymul(poly, secondary),
                          np.polymul(primary, [mass*(load*swept*other)**2/stiffness, 0., 0.]))
    poles = [p for p in np.roots(poly) if p.imag > 0]
    require(len(poles) > 0, "Missing reference mode")
    pole = min(poles, key=lambda p: abs(p.imag-active))
    return pole.real, pole.imag/tau


def _modes(values):
    modes = np.asarray(values)
    require(np.isfinite(modes).all() and np.all(modes[:, 1] > 0), "Invalid mode evidence")
    return modes


def _crossing(ramp, modes):
    growth = _modes(modes)[:, 0]
    changes = np.flatnonzero(np.diff(np.signbit(growth)))
    require(len(changes) == 1 and growth[0] < 0, "Missing unique onset")
    i = changes[0]
    return float(ramp[i]-(ramp[i+1]-ramp[i])*growth[i]/(growth[i+1]-growth[i]))


def _span(hz):
    return 1200*log2(max(hz)/min(hz))
