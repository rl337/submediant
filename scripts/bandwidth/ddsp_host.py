"""Pass the pinned DDSP ddsp/ directory as first argument, without installing any models."""
import ast
import functools
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import gin
import numpy as np
import tensorflow.compat.v2 as tf

from signals import signals


def load(file, digest, names, **context):
    source = (Path(sys.argv[1])/(file+'.py')).read_bytes()
    assert sha1(b'blob '+str(len(source)).encode()+b'\0'+source).hexdigest() == digest
    tree = ast.parse(source)
    # Run only the unchanged, named definitions. No model loaders, weights or package startup.
    tree.body = [x for x in tree.body if getattr(x, 'name', None) in names]
    assert len(tree.body) == len(names)
    ns = dict(gin=gin, tf=tf, tfkl=tf.keras.layers, functools=functools, np=np, **context)
    exec(compile(tree, file, 'exec'), ns)
    return SimpleNamespace(**{name: ns[name] for name in names})


core = load('core', '49b56583dc52885ba36ea8456cdcc4c5e6319838', ['tf_float32', 'diff', 'safe_log'])
ops = load('spectral_ops', '5e589163b38a02f68779471cb5fbe85556aa42cb', ['stft', 'compute_mag'],
           tf_float32=core.tf_float32)
ops.safe_log = core.safe_log
losses = load('losses', 'cd02653e72a9fc9727e8e6f02e444ae627af7516',
              ['Loss', 'mean_difference', 'SpectralLoss'], core=core, spectral_ops=ops)
sizes = [64, 256, 512]
meters = [losses.SpectralLoss(fft_sizes=(n,), mag_weight=1.-log, logmag_weight=float(log))
          for n in sizes for log in (0, 1)]
report = []
for seed in (17, 91):
    x, variants = signals(seed)
    digest = sha256(np.stack([x, *variants]).astype('<f4').tobytes()).hexdigest()
    rows = []
    for y in variants:
        for start in (0, 1024):
            a, b = [tf.constant(t[None, start:start+1024]) for t in (x, y)]
            rows.append([float(op.call(a, b)) for op in meters])
    report.append(dict(seed=seed, sizes=sizes, inputs=digest, scores=rows))
print(json.dumps(report, indent=2, allow_nan=False))
