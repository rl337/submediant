"""Fit bounded acoustic controls to masked attacks; downloaded media stays in build.

Reference inputs: 24 kHz mono WAV previews, not isolated stems. The two clips
must remain separate: controls are fitted only to reference.wav; holdout.wav is
scored once after quantization. See docs/architecture/jazz-percussion-fitting.md.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import numpy as np
from scipy import signal, ndimage, optimize
from scipy.io import wavfile
from submediant.percussion_preparation import AcousticPreparation, PreparationOptions
from submediant.percussion_profiles import ROCK_PROFILES

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('dot_acoustics', ROOT / 'docs/inspiration/drum-synthesis-study/cymbal_fit/acoustics.py')
acoustics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acoustics)
RATE = 24000
FRAMES = 2880  # 120 ms: deliberately excludes the next swung eighth.


def candidates(path, kind):
    rate, raw = wavfile.read(path)
    if rate != RATE or raw.dtype != np.int16 or raw.ndim != 1:
        raise ValueError('Expected 24 kHz mono signed-16 preview')
    x = raw.astype(float) / 32768
    bands = []
    for lo, hi in ((40, 180), (200, 1500), (1500, 4500), (6000, 11000)):
        y = signal.sosfilt(signal.butter(3, (lo, hi), btype='bandpass', fs=RATE, output='sos'), x)
        bands.append(np.sqrt(ndimage.uniform_filter1d(y*y, 120)))
    bands = np.array(bands)
    flux = np.maximum(0, np.diff(bands[:, ::120], axis=1)).sum(axis=0)
    peaks, _ = signal.find_peaks(flux, distance=18, prominence=.003)
    selected = []
    for i in peaks:
        start = max(0, int(i)*120-120)
        lo, mid, upper, hi = np.sqrt(np.mean(bands[:, start:start+720]**2, axis=1))
        # Hat candidates near beats two/four only; ride overlap remains possible.
        phase = (start/RATE) % 1
        hat = hi > .009 and hi/mid > 1.6 and lo/hi < 1.5 and abs(phase-.485) < .03
        snare = mid > .05 and mid/hi > 1.4 and mid/lo > 1.5
        if (hat if kind == 'hat' else snare) and start+FRAMES+480 < len(x):
            aligned, offset = acoustics.align(x[start:start+FRAMES+480], RATE)
            selected.append((start+offset, aligned[:FRAMES]))
    if len(selected) < 4:
        raise ValueError(f'Insufficient {kind} candidates in {path}')
    return selected


def masked(x, kind):
    edges = (6000, 11000) if kind == 'hat' else (200, 4500)
    return signal.sosfilt(signal.butter(3, edges, btype='bandpass', fs=RATE, output='sos'), x)


def features(x, kind):
    return acoustics.describe(masked(x, kind), RATE)


def generated(compiler, kind, values, seed):
    if kind == 'hat':
        brightness, damping, noise = values
        parts = compiler.render(ROCK_PROFILES.hat.closed, seed, .56, brightness=brightness)
        parts.contact *= noise
        parts.wash *= noise
    else:
        pitch, damping, noise, wires = values
        parts = compiler.render(ROCK_PROFILES.snare, seed, .56, pitch=pitch)
        parts.contact *= noise
        parts.wires *= noise*wires
    return (parts.total()[:FRAMES]*np.exp(-np.arange(FRAMES)/RATE*damping))


def distance(compiler, kind, values, targets, seeds):
    ds = [features(generated(compiler, kind, values, seed), kind) for seed in seeds]
    return float(np.mean([acoustics.score(d, target)['weighted_distance'] for d in ds for target in targets]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=ROOT/'build/jazz-fitting')
    parser.add_argument('--iterations', type=int, default=20)
    args = parser.parse_args()
    compiler = AcousticPreparation(PreparationOptions())
    report = dict(rate=RATE, attack_frames=FRAMES, objective='Dot .42 spectrum + .38 envelope + .20 evolving spectrum, masked dB MAE',
                  limitation='Mixed MP3 previews, heuristic candidates, possible ride/kick bleed; attack-only fitting does not validate long tails or live hardware.',
                  sources=[dict(url='https://freesound.org/people/bassimat/sounds/'+id+'/', sha256=hashlib.sha256((args.directory/file).read_bytes()).hexdigest()) for id,file in [('853459','displaced-hat-reference.mp3'),('853456','swing-holdout.mp3')]], voices={})
    for kind, baseline, bounds in [('hat', [0,0,1], [(-12,12),(0,30),(.1,2)]), ('snare',[0,0,1,1],[(-4,4),(0,30),(.1,2),(.05,2)])]:
        train = candidates(args.directory/'reference.wav', kind)
        # Fixed evenly spaced sample, no selection by fitting result.
        train = [train[i] for i in np.linspace(0,len(train)-1,min(12,len(train)),dtype=int)]
        targets = [features(x,kind) for _,x in train]
        cost = lambda v: distance(compiler,kind,v,targets,(338,))
        result = optimize.differential_evolution(cost,bounds,seed=337,popsize=5,maxiter=args.iterations,polish=False,x0=baseline,tol=.002)
        digits = [1,1,2] if kind=='hat' else [1,1,2,2]
        fitted = [round(float(x),d) for x,d in zip(result.x,digits)]
        # Freeze controls before opening the held-out clip.
        holdout = candidates(args.directory/'holdout.wav',kind)
        validation = [features(x,kind) for _,x in holdout]
        entry = dict(parameters=('brightness','damping','noise_gain') if kind=='hat' else ('pitch','damping','noise_gain','wire_gain'), fitted=fitted, baseline=baseline,
                     training_onsets=[i for i,_ in train], holdout_onsets=[i for i,_ in holdout], optimizer_seed=337, training_seed=338, validation_seeds=[991,992,993], evaluations=result.nfev,
                     training_before=cost(baseline),training_after=cost(fitted),
                     holdout_before=distance(compiler,kind,baseline,validation,(991,992,993)),holdout_after=distance(compiler,kind,fitted,validation,(991,992,993)))
        report['voices'][kind]=entry
        print(kind,json.dumps(entry),flush=True)
    (args.directory/'fit-report.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
