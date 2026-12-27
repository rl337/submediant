from pathlib import Path
import sys

import numpy as np
from submediant.guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from pyiv import get_injector
from submediant.luthier_family_config import FamilyCandidateConfig

path = Path(sys.argv[1])
kernel = np.loadtxt(path/'harp.txt', max_rows=4096).reshape(2,2048)
frames = np.loadtxt(path/'harp.txt', skiprows=4096).reshape(2,2048,5)
guitar = np.loadtxt(path/'guitar.txt').reshape(3,2,1024,3)
compiler = get_injector(FamilyCandidateConfig()).inject(GuitarPhysicsCompiler)
model = GuitarPhysicsModel()

def target(key):
    return [m.velocity_coefficient for m in compiler.modes(model,key)[:8]]

np.savez_compressed('tests/fixtures/stringports/taps.npz', harp=frames,
                   kernel=kernel, guitar=guitar,
                   signed=[target(47),target(58)], electrical=compiler.electrical_kernel(model))
