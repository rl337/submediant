"""Percentile-first visual sidecar for an audited offline violin study."""
import argparse
import html
import os
from pathlib import Path
import numpy as np
from scripts import luthier_violin_candidate_study as study
from scripts import luthier_source_inference_study as prior
from scripts.urmp_phrase_study import save,digest


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('study',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args(argv)
    parent=args.study.resolve();out=args.output.resolve()
    if out.exists():raise ValueError('Preserve reports; choose a new directory')
    p=study.protocol(parent,False);prior.verify(parent);out.mkdir(parents=True)
    details=study.read(parent/'diagnostics.json');summary=study.read(parent/'summary.json');selections=study.read(parent/'frozen.json')['selections']
    pair=next(r for r in details if r['index']==p['auditions'][0])
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(15,10),layout='constrained')
    for row,source in enumerate(study.SOURCES):
        arms=pair['sources'][source];base=arms['baseline']['calibrated']['percentiles'];selected=arms['selected']['calibrated']['percentiles']
        if base['schemaId']!=selected['schemaId']:raise ValueError('Candidate percentile edges differ')
        n=selected['schema']['effectiveBands'];x=np.arange(n);edges=selected['schema']['frequencyEdgesHz'];labels=[f'{a:.0f}–{b:.0f}' for a,b in zip(edges[:-1],edges[1:])]
        ax=axes[row,0]
        for shift,shares,label,color in ((-.25,selected['reference']['shares'],'Reference','#777777'),(0,base['predicted']['shares'],'Baseline','#d28a2d'),(.25,selected['predicted']['shares'],'Selected','#306fa5')):
            ax.bar(x+shift,100*np.array(shares),.25,label=label,color=color)
        ax.set_ylabel('Share of full-spectrum energy (%)');ax.set_title(f'{source}: reference-defined percentile bands');ax.legend(fontsize=9)
        ax=axes[row,1]
        for shift,report,label,color in ((-.17,base,'Baseline','#d28a2d'),(.17,selected,'Selected','#306fa5')):
            discrepancy=np.array([b['squaredDiscrepancy'] for b in report['bands']])/report['reference']['totalPower']
            ax.bar(x+shift,100*discrepancy,.34,label=label,color=color)
        ax.set_ylabel('Squared magnitude discrepancy / total reference power (%)');ax.set_title('Where full-band discrepancy accumulates');ax.legend(fontsize=9)
        for ax in axes[row]:ax.set_xticks(x,labels,rotation=55,ha='right');ax.set_xlabel('Frequency interval (Hz), including model-only energy to Nyquist')
    fig.suptitle(f'Predeclared evaluation example: MIDI {pair["pitch"]}, {pair["string"]}; four-receiver mean powers\nTraining-only recording calibration; percentile equality alone does not establish a timbre match',fontsize=13)
    fig.savefig(out/'reference-percentiles.png',dpi=160);plt.close(fig)
    link=html.escape(os.path.relpath(parent,out),quote=True)
    text='<!doctype html><meta charset="utf-8"><title>Luthier reference violin candidates</title><style>body{font:16px system-ui;max-width:1200px;margin:30px auto;padding:20px;line-height:1.5}img{width:100%}audio{width:100%}</style><h1>Reference violin candidates</h1><p>Two independently replayable offline instruments, built with the same equations. These are experimental recording-set hypotheses, not identified physical violins or native VM releases.</p><h2>Reference-percentile evidence</h2><img src="reference-percentiles.png"><p>The example was selected in the registered protocol, before fitting. Bands cover DC through Nyquist. Bar heights on the right add as squared discrepancy contributions; they are not perceptual error percentages. The full analysis retains every note and both missing and excess energy.</p>'
    for source in study.SOURCES:
        selected=selections[source];text+=f'<h2>{source}</h2><p>Soundpost stiffness {selected["coefficients"][0]:.1f} N/m; Rayleigh damping ratio {selected["coefficients"][1]:.6f}. Geometry and excitation remain fixed.</p>'
        for role in ('train','development','evaluation'):
            s=summary[source][role];text+=f'<p>{role}: harmonic-envelope distance {s["baseline"]["harmonicPercent"]:.2f} → {s["selected"]["harmonicPercent"]:.2f}; real-versus-real benchmark {s["realRealHarmonicPercent"]:.2f}. Full-band calibrated magnitude discrepancy {s["baseline"]["magnitudePercent"]:.2f} → {s["selected"]["magnitudePercent"]:.2f}.</p>'
        text+=f'<p>Three registered notes, each reference → reconstructed baseline → selected; one common display gain:</p><audio controls src="{link}/auditions/{source}-reference-baseline-selected.wav"></audio><p>New authored phrase, without corpus access:</p><audio controls src="{link}/auditions/{source}-new-phrase.wav"></audio><p><a href="{link}/candidates/{source}/candidate.json">Instrument definition</a></p>'
    text+=f'<p><a href="{link}/report.html">Search landscape, numerical gates and detailed results</a> · <a href="{link}/diagnostics.json">All per-reference percentile and temporal diagnostics</a></p><p>The harmonic objective is restricted to30–3600Hz; full-spectrum magnitude diagnostics and auditions include extrapolation above3600Hz. New stereo power preparation and objective bandwidth prevent comparison with old study scores. Previously exposed notes are not fresh validation. Reference differences are context, not a universal error floor. Geometry, recording chains, simplified body physics and dataset identification remain unresolved.</p>'
    (out/'report.html').write_text(text)
    save(out/'provenance.json',dict(parent=str(parent),completionHash=digest(parent/'complete.json'),protocolHash=digest(parent/'protocol.json'),scriptHash=digest(Path(__file__)),examplePair=pair['index'],purpose='Report-only; no fitting, selection, retuning or promotion'))
    prior.finish(out);print(out/'report.html')

if __name__=='__main__':main()
