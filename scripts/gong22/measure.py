"""Convert numerical traces from capture.m to the ordered acceptance fixture."""
import sys

import numpy as np

from acceptance.gongs import capture, conversion, pair_target

rows = np.loadtxt(sys.argv[1]).reshape(10, 71, 8)
np.save('tests/fixtures/gongs/state.npy', rows)
for inputs, trace in capture().items():
    print(*inputs, *conversion(trace, inputs[2]))
for amplitude in (.5, 1.):
    for gain, reciprocal in ((15., True), (15., False), (0., True)):
        pair = pair_target(amplitude, gain, np.arange(81)*.001, reciprocal)
        print(amplitude, gain, reciprocal, pair[-1]**2/amplitude**2)
