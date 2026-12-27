"""One-time OpenWInD 0.12.4 reference. Run outside the installed project."""
import json
import numpy as np
from openwind import ImpedanceComputation

grid = np.arange(60.125, 2200.2, .5)
model = ImpedanceComputation(
    grid, [[0., .0075], [.54, .0075]],
    [['label', 'position', 'length', 'radius'],
     ['near', .280, .006, .003], ['far', .395, .007, .004]],
    [['label', 'shut', 'distal', 'both', 'cross'],
     ['near', 'x', 'x', 'o', 'o'], ['far', 'x', 'o', 'o', 'x']],
    temperature=20., losses=False, radiation_category='unflanged',
    matching_volume=False, compute_method='TMM', note='shut')
data = {'air': list(map(float, model.get_entry_coefs('rho', 'c')))}
for note in ('shut', 'distal', 'both', 'cross'):
    model.set_note(note)
    z = model.impedance
    slope = np.diff(abs(z))
    data[note] = []
    for sign in (1, -1):
        indices = np.flatnonzero((sign*slope[:-1] > 0) & (sign*slope[1:] < 0))[:3]+1
        assert len(indices) == 3
        data[note].extend([[grid[i], z[i].real, z[i].imag] for i in indices])
print(json.dumps(data, indent=2))
