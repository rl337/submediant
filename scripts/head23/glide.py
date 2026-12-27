"""Independent adaptive event times for the prescribed in-phase coordinate."""
import json
from math import pi, sqrt
from itertools import product
from scipy.integrate import solve_ivp

def crossing(t, y):
    return y[0]
crossing.direction = 1
rows = []
for mass, energy, beta in product((.01, .012), (.0002, .008), (0., 1e9)):
    def motion(t, y):
        x, v = y
        return v, -16*v-(.01*(2*pi*150)**2+beta*x*x)*x/mass
    solution = solve_ivp(motion, (0., .16), [0., sqrt(2*energy/mass)],
                         method='DOP853', rtol=1e-11, atol=1e-14, events=crossing)
    times = solution.t_events[0]
    assert solution.success and len(times) >= 19
    rows.append([mass, energy, beta, 3/(times[3]-times[0]), 3/(times[18]-times[15])])
print(json.dumps(rows, indent=2))
