"""Isolated Trombolese capture. Set PYTHONPATH to the pinned src folder."""
from pathlib import Path
import sys
import numpy as np
from trombolese import Trombolese
from trombolese.bore import RegisterVent
from trombolese.synth import Voice, Controls
from trombolese.waveguide import section_bore, Waveguide

path = Path(sys.argv[1])
pipe = Trombolese(include_mouthpiece=False, bore_length=2.2, bell_radius=.00695,
                  bell_segments=2, vent=RegisterVent(position=2.8/3/2.2))
returns = []
for ref in (150, 300):
    for opening in (0, .125, .5, 1.):
        mesh = section_bore(pipe, 0., 0., 48000, dispersion_reference_hz=ref, vent_opening=opening)
        guide = Waveguide(mesh)
        print(ref, opening, mesh.n_sections, mesh.vent_index, mesh.vent_cutoff, np.unique(mesh.radii),
              guide._reflection_gain, guide._reflection_pole, flush=True)
        wave = np.empty(65536)
        for i in range(len(wave)):
            wave[i] = guide.mouthpiece_return
            guide.step(float(i == 0))
        returns.append(wave)

keys = [(p, 85, u) for p in (1800, 4800, 3300) for u in (0., .5, 1.)]
keys.extend((p, 40, .125) for p in (4800, 5000, 5500, 6000, 6500, 7000, 5250, 5750, 6250, 6750))
samples = [Voice(pipe).render(48000, Controls(pressure=p, lip_frequency=f, vent=u))
           for p, f, u in keys]
np.savez(path, keys=keys, returns=returns, samples=samples)
