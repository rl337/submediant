"""Private independent host captures. From repo root, pass extraction folder and tag."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from trombolese import Trombolese
from trombolese.bore import RegisterVent
from trombolese.synth import Controls, Voice

shape = dict(include_mouthpiece=False, bore_length=2.2, bell_radius=.00695, bell_segments=2)
plain = Trombolese(**shape)
bore = Trombolese(**shape, vent=RegisterVent(position=2.8/3/2.2))
if __name__ == "__main__":
    folder = Path(sys.argv[1])
    valves = np.array(json.loads(subprocess.check_output(["node", "scripts/vents/valve.mjs", folder])))
    grid = np.arange(400, 2101)/20
    spectra = [plain.response(grid).impedance]
    for u in (0, .01, .02, .04, .08, .125, .25, .5, .75, 1):
        spectra.append(bore.response(grid, vent_opening=u).impedance)
    voices = []
    for pressure in (1800, 4800, 3300):
        for opening in (0., .5, 1.):
            voice = Voice(bore)
            voices.append(voice.render(16384, Controls(pressure=pressure, lip_frequency=85., vent=opening)))
    for pressure in (4800, 5000, 5500, 6000, 6500, 7000):
        voices.append(Voice(bore).render(16384, Controls(pressure=pressure, lip_frequency=40., vent=.125)))
    np.savez(folder/f'{sys.argv[2]}.npz', valves=valves, spectra=spectra, voices=voices)
