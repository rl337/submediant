"""AIR05. A second outlet draws wind while a first outlet remains open."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from .component_model import require


@dataclass(frozen=True)
class Supply:
    name: str
    pressure_pa: float
    reservoir_m3_pa: float
    chest_m3_pa: float
    regulator_m3_s_pa: float
    feed_m3_s_pa: float


SUPPLIES = (
    Supply('chest', 800., 8e-8, 2e-8, 2e-6, 4e-6),
    Supply('bag', 4500., 3e-7, 3e-8, 3e-6, 3.5e-6),
    Supply('bellows', 1400., 1e-7, 6e-8, 1.5e-6, 3e-6),
)
RATES = (1e-4, 3e-4)
TICK = .001
ACTIVE = 120
TOTAL = 920
ONGOING = 2e-4
PROTOCOL = dict(
    id='AIR05-v1', source='Synthetic SI reservoir and local chest. Independent DOP853 target.',
    hypothesis='Common supply predicts pressure sag and recovery better than fixed wind.',
    demand_m3_s=list(RATES), open_flow_m3_s=ONGOING, duration_ms=ACTIVE, final_ms=TOTAL,
    recovery='First millisecond after closure with all remaining errors <= 5% of maximum sag.',
    rule='Require smaller sag and recovery errors for each shared step, pressure trace '
    'error <= 0.01 Pa and recovery within one tick. Require no modulation with separate supplies. '
    'Halving reference step must move pressure by <1e-6 Pa without moving recovery bin.')


def target(supply, demand, max_step):
    """Continuous perturbations from the original steady loaded operating point."""
    state = np.zeros(2)
    pressures = [0.]
    for ticks, extra in ((ACTIVE, demand), (TOTAL-ACTIVE, 0.)):
        def derivative(t, y):
            reservoir, chest = y
            feed = supply.feed_m3_s_pa * (reservoir-chest)
            discharge = (ONGOING+extra)*np.sqrt(1+chest/supply.pressure_pa)
            return [(-supply.regulator_m3_s_pa*reservoir-feed)/supply.reservoir_m3_pa,
                    (feed+ONGOING-discharge)/supply.chest_m3_pa]
        mesh = np.arange(ticks+1)*TICK
        result = solve_ivp(derivative, (0, mesh[-1]), state, method='DOP853',
                           max_step=max_step, rtol=1e-10, atol=1e-11, t_eval=mesh)
        require(result.success, 'Incomplete AIR05 target')
        state = result.y[:, -1]
        pressures.extend(result.y[1, 1:])
    return np.array(pressures)


def measures(supply, trace):
    require(trace.shape == (TOTAL+1,) and np.isfinite(trace).all()
            and np.min(trace) > -supply.pressure_pa, 'Invalid supply trace')
    sag = float(-min(trace))
    outside = np.flatnonzero(abs(trace[ACTIVE:]) > .05*sag)
    recovery = int(outside[-1]+1) if len(outside) else 0
    require(recovery <= TOTAL-ACTIVE, 'Incomplete recovery')
    flow = ONGOING*np.sqrt(1+trace/supply.pressure_pa)
    return dict(sag_pa=sag, recovery_ms=recovery, discharge_drop_m3_s=float(ONGOING-min(flow)))


class SupplyMeasurement:
    def baseline(self):
        rows = []
        for s in SUPPLIES:
            fixed = measures(s, np.zeros(TOTAL+1))
            for demand in RATES:
                rough, fine = (target(s, demand, step) for step in (.004, .002))
                uncertainty = float(max(abs(rough-fine)))
                metrics = measures(s, fine)
                require(uncertainty < 1e-6 and metrics['recovery_ms'] == measures(s, rough)['recovery_ms']
                        and metrics['sag_pa'] > 0, 'Inconclusive AIR05 target')
                rows.append(dict(supply=asdict(s), extra_m3_s=demand, fixed=fixed,
                                 target=metrics, refinement_pa=uncertainty, trace_pa=fine.tolist()))
        return dict(protocol=PROTOCOL, cases=rows, implementation='regulated-constant-v1',
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class SupplyStudyConfig:
    def get_supply_measurement_class(self): return SupplyMeasurement

    def get_supply_solver_class(self):
        from .luthier_supply_trial import SupplySolver
        return SupplySolver

    def get_supply_trial_class(self):
        from .luthier_supply_trial import SupplyTrial
        return SupplyTrial

    def configure_supply(self):
        from .luthier_supply_trial import SupplySolver, SupplyTrial
        self.register(SupplyMeasurement, self.get_supply_measurement_class(), singleton=True)
        self.register(SupplySolver, self.get_supply_solver_class(), singleton=True)
        self.register(SupplyTrial, self.get_supply_trial_class(), singleton=True)
