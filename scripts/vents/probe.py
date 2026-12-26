"""Pilot to find a register break before reserving a fresh pressure."""
from hosts import bore, Voice, Controls
from acceptance.vents import dominant

for opening in (0., .125):
    for lip in (40., 50., 60., 70.):
        for pressure in (1800, 4800, 7000):
            sample = Voice(bore).render(16384, Controls(pressure=pressure, lip_frequency=lip, vent=opening))
            print(opening, lip, pressure, dominant(sample), sample[-8192:].std(), flush=True)
