"""Descriptive reference variation; no fitting, retuning, or promotion."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import numpy as np
from pyiv import get_injector
from submediant.matched_bowed_references import MatchedReferenceConfig, MatchedReferenceAnalyzer, share_distance
from submediant.bowed_resonance_diagnostics import ResonanceAnalyzer
from submediant.reference_energy_bands import ReferenceBandAnalyzer, ReferenceBandSchema

SOURCES = ('iowa', 'tinysol')

def read(path):
    return json.loads(path.read_text())

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')

def audit(out):
    manifest = read(out / 'complete.json')
    for name, expected in manifest['inputs'].items():
        if digest(Path(name)) != expected:
            raise ValueError('Changed input: ' + name)
    for name, expected in manifest['outputs'].items():
        if digest(out / name) != expected:
            raise ValueError('Changed output: ' + name)
    print('Audit passed:', out)

def run(parent, out):
    if out.exists():
        raise ValueError('Preserve previous attempts; choose a new output directory')
    pins = {}
    for name, expected in read(parent / 'complete.json').items():
        path = parent / name
        if digest(path) != expected:
            raise ValueError('Changed preparation: ' + name)
        pins[str(path.resolve())] = expected
    preparation = read(parent / 'preparation.json')
    rows = preparation['records']
    out.mkdir(parents=True)
    save(out / 'protocol.json', dict(version='reference-variation-v1', inputs=pins,
        pairs=len(rows), fitting=False, renderBudget=0,
        scope='Previously exposed violin ff recordings; descriptive, not fresh validation.',
        method='Frozen training-reference percentile schema; full-spectrum powers, harmonic shares plus complement; same-pitch string contrasts; overlapping sustained windows are not independent replicates.',
        limits=['Recording chain and specimen identity remain confounded with source.',
                'Frozen measured reference pitch bounds retained; generated-control fallback is separately reported.',
                'No inference of dimensions, pressure, or manufacturer; no model selection.'],
        sourceModel=preparation['sourceModel']))
    injector = get_injector(MatchedReferenceConfig())
    harmonic = injector.inject(MatchedReferenceAnalyzer)
    spectra = injector.inject(ResonanceAnalyzer)
    bands = injector.inject(ReferenceBandAnalyzer)
    schema = ReferenceBandSchema.parse(read(parent / 'schema.json'))
    cached = {}
    for row in rows:
        with np.load(parent / f"pair-{row['index']:03d}.npz") as arrays:
            for s, source in enumerate(SOURCES):
                wave = arrays['reference_' + source].copy()
                dry = arrays['drive_' + source].copy()
                cached[row['index'], source] = dict(wave=wave, power=spectra.mean_spectrum(wave),
                    dry=spectra.mean_spectrum(dry), f=row['evidence']['anchors'][s],
                    bounds=row['evidence']['ranges'][s], status=row['pitchStatuses'][s])

    def compare(a, b):
        result = harmonic.compare(dict(iowa=a['power'], tinysol=b['power'],
            modelIowa=a['dry'], modelTinysol=b['dry']),
            dict(iowa=a['f'], tinysol=b['f']), dict(iowa=a['bounds'], tinysol=b['bounds']))
        # Historical absolute bands deliberately omitted; percentiles are primary.
        result.pop('absoluteShareDistance')
        result['percentile'] = bands.compare_samples(a['wave'], b['wave'], sample_rate=24000, schema=schema)
        band_rows = result['percentile']['bands']
        reference = np.array([r['referencePower'] for r in band_rows])
        predicted = np.array([r['predictedPower'] for r in band_rows])
        result['percentileShapeDistance'] = share_distance(reference/reference.sum(), predicted/predicted.sum())
        result['generatedControlStatuses'] = [a['status'], b['status']]
        result['referencePitchBounds'] = [a['bounds'], b['bounds']]
        return result

    cross = []
    within = []
    temporal = []
    for row in rows:
        result = compare(cached[row['index'], 'iowa'], cached[row['index'], 'tinysol'])
        cross.append(dict(pair=row['index'], pitch=row['pitch'], string=row['string'], role=row['role'], result=result))
        for source in SOURCES:
            item = cached[row['index'], source]
            o = spectra.options
            starts = list(range(o.sustained_start, o.sustained_stop-o.sustained_window+1, o.sustained_hop))
            powers = spectra.powers(item['wave'], o.sustained_window, starts)
            distances = []
            for power in powers:
                local = harmonic.compare(dict(iowa=item['power'], tinysol=power, modelIowa=item['power'], modelTinysol=power),
                    dict(iowa=item['f'], tinysol=item['f']), dict(iowa=item['bounds'], tinysol=item['bounds']))
                distances.append(local['harmonicShareDistance']['referenceReference'])
            temporal.append(dict(pair=row['index'], source=source, starts=starts, distanceToWholeSustain=distances))
    for a, b in combinations(rows, 2):
        if a['pitch'] != b['pitch'] or a['string'] == b['string']:
            continue
        for source in SOURCES:
            within.append(dict(pairs=[a['index'], b['index']], pitch=a['pitch'], source=source,
                strings=[a['string'], b['string']], result=compare(cached[a['index'], source], cached[b['index'], source])))
    save(out / 'cross-source.json', cross)
    save(out / 'within-source-strings.json', within)
    save(out / 'temporal.json', temporal)
    def stats(values):
        return dict(count=len(values), median=float(np.median(values)), minimum=float(min(values)), maximum=float(max(values)))
    summary = dict(crossSource=stats([r['result']['harmonicShareDistance']['referenceReference'] for r in cross]),
        percentileShape=dict(crossSource=stats([r['result']['percentileShapeDistance'] for r in cross]),
            withinSourceStrings={s:stats([r['result']['percentileShapeDistance'] for r in within if r['source']==s]) for s in SOURCES}),
        withinSourceStrings={s:stats([r['result']['harmonicShareDistance']['referenceReference'] for r in within if r['source']==s]) for s in SOURCES},
        temporal={s:stats([float(np.median(r['distanceToWholeSustain'])) for r in temporal if r['source']==s]) for s in SOURCES},
        samePitchCrossSource=stats([r['result']['harmonicShareDistance']['referenceReference'] for r in cross if any(w['pitch']==r['pitch'] for w in within)]),
        qualification='Distances are 0–100 Hellinger harmonic-share distances, not percentages of physical error. Overlapping contrasts are dependent. Full-range percentile and raw power diagnostics are in per-contrast records.')
    save(out / 'summary.json', summary)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(12, 8))
    labels = [str(r['pitch'])+'/'+r['string'].replace('string-', '') for r in cross]
    axes[0].bar(np.arange(len(cross)), [r['result']['harmonicShareDistance']['referenceReference'] for r in cross])
    axes[0].set_xticks(np.arange(len(cross)), labels, rotation=60)
    axes[0].set_ylabel('Full-range harmonic distance')
    axes[0].set_title('Iowa versus TinySOL · same pitch and played string')
    for s, source in enumerate(SOURCES):
        selected = [r for r in within if r['source']==source]
        axes[1].scatter([r['pitch']+(s-.5)*.15 for r in selected], [r['result']['harmonicShareDistance']['referenceReference'] for r in selected], label=source, alpha=.7)
    axes[1].set_title('Same pitch on different strings, within each recording source')
    axes[1].set_xlabel('MIDI pitch'); axes[1].set_ylabel('Full-range harmonic distance'); axes[1].legend()
    fig.tight_layout(); fig.savefig(out/'reference-variation.png', dpi=150); plt.close(fig)
    (out / Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    save(out / 'complete.json', dict(inputs=pins, outputs={p.name:digest(p) for p in out.iterdir() if p.is_file()}))
    audit(out)
    print(json.dumps(summary, indent=2))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    run_parser = sub.add_parser('run'); run_parser.add_argument('preparation', type=Path); run_parser.add_argument('output', type=Path)
    audit_parser = sub.add_parser('audit'); audit_parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    if args.command == 'run': run(args.preparation, args.output)
    else: audit(args.output)

if __name__ == '__main__':
    main()
