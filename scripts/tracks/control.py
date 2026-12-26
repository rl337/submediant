"""Validate host and measure unchanged bore and late register states."""
from pathlib import Path
from hashlib import sha256
import sys
import json
import numpy as np
from pyiv import get_injector
from submediant.register_tracks import RegisterMeter, RegisterTracksConfig
from submediant.vent_response import RegisterResponse, VentConfig
from acceptance.vents import dominant, cylinder

root = Path(sys.argv[1])
a, b = [np.load(root/(key+'.npz')) for key in ('a','b')]
for k in a.files:
    assert np.array_equal(a[k], b[k])
    print(k, sha256(a[k].tobytes()).hexdigest())
bins = [55,124,223,410,1024,4096]
table = np.fft.rfft(a['returns'])[:, bins]
pair = table[:4]/table[4:]
print('max angle', np.max(abs(np.angle(pair))), 'min magnitude', np.min(abs(table)))
register = get_injector(VentConfig()).inject(RegisterResponse)
meter = get_injector(RegisterTracksConfig()).inject(RegisterMeter)
anchors = json.loads(Path('tests/fixtures/acceptance/vents/pressure_break.json').read_text())
old = anchors['steps'][0]['with']['reference']
def read(signal):
    peak = dominant(signal[:16384])
    late = meter.read(signal, 48000, 12000)
    return [float(peak), late.state, late.last_hz, late.minimum_db, late.change_db]

t = np.arange(48000)/48000
wave = np.cos(t*2*np.pi*96)
for window in [1.,np.exp(-4*t),np.exp(4*t),np.where(t<.5,1,.001)]:
    print('check', read(wave*window))
rows = []
for i, (key, signal) in enumerate(zip(a['keys'], a['samples'],strict=True)):
    native = register.blow(cylinder(), *key.tolist(), 48000)
    host, before = read(signal), read(native)
    if i < len(old):
        assert host[0] == old[i]
    print(*key, host, before)
    rows.append([key.tolist(), host, before])
(root/'baseline.json').write_text(json.dumps(dict(bins=bins, reflection=np.stack(
    [table.real,table.imag],axis=-1).tolist(),rows=rows),indent=2, allow_nan=False)+'\n')
