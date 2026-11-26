"""Readable findings sidecar for a sealed harmonic-detail study."""
import argparse
import os
from pathlib import Path
from scripts import luthier_source_inference_study as archive
from scripts.luthier_crispness_study import read
from scripts.urmp_phrase_study import save,digest

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('study',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args(argv)
    study=args.study.resolve();out=args.output.resolve();archive.verify(study)
    if out.exists():raise ValueError('Preserve previous findings')
    rows=read(study/'summary.json');pitch=read(study/'pitch.json');synthetic=read(study/'synthetic-controls.json');p=read(study/'protocol.json')
    out.mkdir(parents=True);link=os.path.relpath(study,out);parent=os.path.relpath(Path(p['parent']),out)
    body='<!doctype html><meta charset="utf-8"><title>Luthier harmonic-detail findings</title><style>body{font:17px system-ui;max-width:1100px;margin:30px auto;padding:20px;line-height:1.6}img,audio{width:100%}li{margin:12px 0}</style><h1>Two measurable gaps behind the crispness question</h1><p>Across the inherited pitch-tracked recordings, the balanced model has less energy above 3.5 kHz and less changing harmonic balance throughout sustained notes. These are observations, not yet proof of what causes the perceived muffling.</p>'
    for source in ('iowa','tinysol'):
        r=next(r for r in rows if r['source']==source and r['window']==2048 and r['mode']=='realized' and r['tracking']=='tracked' and r['role']=='all-examined' and r['arm']=='baseline')
        b=next(r for r in rows if r['source']==source and r['window']==2048 and r['mode']=='realized' and r['tracking']=='tracked' and r['role']=='all-examined' and r['arm']=='both-challengers')
        high=r['metrics']['high3500Share'];motion=r['metrics']['motionMedian'];upper=r['metrics']['upperMotionMedian']
        body+=f'<h2>{source}: {high["notes"]} inherited pitch-tracked recordings</h2><ul><li><b>Energy above 3.5 kHz:</b> reference median {100*high["referenceMedian"]:.2f}% versus balanced-model median {100*high["modelMedian"]:.3f}%. The model is lower in {high["modelLower"]}/{high["notes"]} recordings. The combined shelf/attack challenger reaches {100*b["metrics"]["high3500Share"]["modelMedian"]:.3f}%.</li>'
        body+=f'<li><b>Changing harmonic balance:</b> reference median {100*motion["referenceMedian"]:.3f} versus model {100*motion["modelMedian"]:.3f}, on a Hellinger-distance ×100 scale. The model is lower in {motion["modelLower"]}/{motion["notes"]} recordings. Upper-only motion also remains lower in {upper["modelLower"]}/{upper["notes"]} recordings after normalizing away upper-band level.</li></ul>'
        body+=f'<p>Same existing three-note comparison: each note plays reference → balanced baseline → shelf → attack → both. RMS matching is playback-only.</p><audio controls src="{parent}/auditions/{source}-crispness-rms.wav"></audio>'
    body+='<h2>Why a treble shelf did not settle it</h2><p>Energy is missing selectively. On the first predeclared G3 audition, the reference has higher harmonics that the model barely produces, while the model overweights harmonic 2. Harmonic 2 excess is not universal across notes. A shelf changes the existing spectrum broadly; it cannot independently restore missing peaks or create their changing balance.</p>'
    body+=f'<img src="{link}/harmonics.png"><h2>Checks and limits</h2><p>Both window sizes and both frozen/realized pitch views preserve the main pattern. All {len(pitch)} recordings retained all {min(v["commonFrames"] for v in pitch)} analysis centers across every arm and receiver, so tracker intersection did not select away difficult frames. The 18 inherited pitch-fallback recordings remain a separate group.</p>'
    body+='<p>Static profiles weight windows by energy; motion normalizes each window separately. The synthetic stationary/AM/vibrato controls show nonzero full-distribution motion from finite-window effects (roughly 0.16–0.46 on the ×100 scale), so raw motion ratios are not calibrated perceptual measures. Upper-only synthetic motion is much smaller. Core concentration differs by a small absolute amount and is sensitive to vibrato; it is weaker evidence than the two main gaps.</p>'
    body+=f'<img src="{link}/detail.png"><h2>Next controlled experiment</h2><p>Separate three diagnostic arms: targeted upper-harmonic balance, changing relative harmonic amplitudes during sustain, and their combination. Hold the matched pitch and overall amplitude controls fixed. First use reference-conditioned reconstruction to test whether those changes restore the audible detail; any later physical law must be evaluated separately on other recordings. Check excitation and body transfer independently before assigning the missing energy to either.</p><p>The missing high-frequency region overlaps frequencies above the body model’s demonstrated 3.6 kHz accuracy. Body bandwidth, source harmonic limits, recording chain, unknown geometry and corpus licenses remain unresolved. No instrument has been changed or promoted.</p><p><a href="{link}/report.html">Complete diagnostic report and JSON</a> · <a href="{parent}/report.html">Reference-percentile analysis</a></p>'
    (out/'report.html').write_text(body)
    save(out/'provenance.json',dict(study=str(study),completionHash=digest(study/'complete.json'),scriptHash=digest(Path(__file__)),purpose='Report-only findings; no fitting or artifact replacement'))
    archive.finish(out);print(out/'report.html')

if __name__=='__main__':main()
