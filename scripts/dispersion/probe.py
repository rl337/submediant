"""Point PYTHONPATH at the pinned checkout containing losses.py."""
import json
import torch
from losses import PhaseLoss

torch.set_num_threads(1)
torch.set_default_dtype(torch.float64)
loss = PhaseLoss(fft_size=512, hop_size=256, win_length=512)
loss.window = torch.ones(512)
rows = []
for a in (None, -.75, -.6):
    x = torch.zeros(512)
    if a is None:
        x[7] = 1.
    else:
        x[0] = a
        x[1] = 1 - a*a
        for t in range(2, 512):
            x[t] = -a*x[t-1]
    for echo in (0., 1., 1.-1e-9):
        y = x.clone()
        y[16:] += echo*x[:-16]
        raw = loss.stft(y[None])[0, :, 1]
        spec = torch.fft.rfft(y)[:64]
        valid = spec.abs() > 1e-7 * spec.abs().max()
        phase = [None]*64
        delay = [None]*64
        k = 0
        while k < 64:
            if not valid[k]:
                k += 1
                continue
            start = k
            while k < 64 and valid[k]:
                k += 1
            values = loss.unwrap(spec[start:k].angle()[None, :, None])[0, :, 0]
            phase[start:k] = values.tolist()
            delay[start+1:k-1] = ((values[:-2]-values[2:])*512/(4*torch.pi*24000)).tolist()
        rows.append([a, echo, raw.tolist(), phase, delay])
print(json.dumps(rows, allow_nan=False))
