from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import numpy as np
import json

t = np.arange(2048)/44100
phase = 2*np.pi*np.outer(t, [196,1210,4120])
drive = (np.sin(phase) @ [.4,.2,.1])*np.exp(-12*t)
raw = drive.astype('<f4').tobytes()
print('drive', sha256(raw).hexdigest())
observations = []
for c in (0,50,100,73):
    a, b = [check_output(['./observe',str(c)],input=raw) for _ in range(2)]
    assert a == b
    print(c,sha256(a).hexdigest())
    Path(f'{c}.raw').write_bytes(a)
    windows = np.frombuffer(a,'<f4').astype(float).reshape(4,512)
    weights = np.exp(-1j*phase).reshape(4,512,3)
    proj = (windows[:,:,None]*weights).mean(axis=1)
    observations.append(np.c_[np.sqrt((windows**2).mean(axis=1)),proj.real,proj.imag].tolist())
Path('body.json').write_text(json.dumps(observations,indent=2)+'\n')
