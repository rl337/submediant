import numpy as np
from magpie import magpie
from youngcalc import youngcalc
import json

dims = [.3, .22, .002]
rows = []
for restraint in (0., 1e16):
    edges = np.tile([1e16, restraint], (4, 1))
    def frequencies(modulus):
        return (magpie(2700., modulus, .3, dims, .01, edges, 6, 'none')[0]/(2*np.pi)).tolist()
    nominal, actual = frequencies(2e11), frequencies(72e9)
    if not restraint:
        fit = float(youngcalc(2700., dims, .01, edges, actual, 3))
    rows.append([nominal, actual])
print(json.dumps(dict(spectra=rows, fit=fit), indent=2))
