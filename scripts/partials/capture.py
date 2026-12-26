"""Load only the pinned numerical functions and generate three independent notes."""
import ast
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import tensorflow as tf

def load(path, digest, names, **kwargs):
    source = Path(path).read_bytes()
    assert hashlib.sha256(source).hexdigest() == digest
    tree = ast.parse(source)
    tree.body = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in names]
    for node in tree.body:
        if node.name == "angular_cumsum":
            assert [ast.unparse(d) for d in node.decorator_list] == ["gin.configurable"]
            node.decorator_list = []
    assert len(tree.body) == len(names) and all(not node.decorator_list for node in tree.body)
    scope = dict(tf=tf, np=np, pi=np.pi, **kwargs)
    exec(compile(tree, path, 'exec'), scope)
    return SimpleNamespace(**{name: scope[name] for name in names})

core = load(sys.argv[1], '58d2e8cdb6648c72732a11eb76e325e5b9b65bd5c026637bde0fd9a896e3c385',
            ['tf_float32', 'pad_axis', 'angular_cumsum', 'remove_above_nyquist'])
bank = load(sys.argv[2], '2b125a740dc504319a353dec45f57ea40b194d74986cec9bc5f115aadab9817f',
            ['get_inharmonic_freq', 'cos_oscillator_bank'], core=core)
out = Path(sys.argv[3])
out.mkdir()
t = np.arange(16000)[:, None]/16000
n = np.arange(1, 7)
records = []
for key, v, stiffness, drift in [(60,.55,.0006,3), (48,.32,.00025,-5), (79,.88,.0012,6)]:
    nominal = 440*2**((key-69)/12)
    f = nominal*2**(drift*t/1200)
    amplitude = (v**(1+.1*(n-1))/n * (1-np.exp(-t/.004))
                 * np.exp(-t*(1.1+.08*n+.4*v)))
    frequencies, _ = bank.get_inharmonic_freq(tf.constant(f[None], tf.float32), stiffness, 6)
    signal = bank.cos_oscillator_bank(frequencies, tf.constant(amplitude[None], tf.float32),
                                      use_angular_cumsum=True).numpy()[0]
    assert signal.shape == (16000,) and np.isfinite(signal).all()
    signal.astype('<f4').tofile(out/f'{key}.f32')
    observed = frequencies.numpy()[0, 0]
    naive = observed[0]*n*np.sqrt(1+stiffness*n*n)
    phase = np.cumsum(2*np.pi/16000*naive*2**(drift*t/1200), axis=0)
    trial = np.sum(np.cos(phase)*amplitude,axis=1)
    records.append([key,v,stiffness,drift,observed.tolist(),
                    1200*np.log2(naive[0]/observed[0]),
                    np.linalg.norm(trial-signal)/np.linalg.norm(signal)])
(out/'control.json').write_text(json.dumps(records, indent=2)+'\n')
print(tf.__version__,np.__version__)
