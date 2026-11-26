"""Report-only RMS-matched strength ladders from a sealed clarity study."""
import argparse
import os
from pathlib import Path
import numpy as np
import soundfile as sf
from pyiv import get_injector
from scripts import luthier_crispness_study as study
from scripts import luthier_source_inference_study as archive
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_crispness import CrispnessConfig,CrispnessAnalyzer


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('study',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args(argv)
    parent=args.study.resolve();out=args.output.resolve()
    if out.exists():raise ValueError('Preserve existing listening outputs')
    p=study.protocol(parent,False);archive.verify(parent);out.mkdir(parents=True);balance=Path(p['parent']);old=Path(study.read(balance/'protocol.json')['parent'])
    c=get_injector(CrispnessConfig()).inject(CrispnessAnalyzer);index=p['auditions'][0];gain_data=study.read(old/'frozen.json')['selections'];summary=study.read(parent/'summary.json');metadata=[]
    for source in study.SOURCES:
        with np.load(old/f'prepared/pair-{index:03d}.npz') as a:ref=a['reference_'+source]
        with np.load(parent/f'waves/{index:03d}-{source}.npz') as a:base=a['baseline']
        gain=gain_data[source]['gain'];target=float(np.sqrt(np.mean((base[0]*gain)**2)))
        for kind,grid in (('shelf',[(2500,g) for g in (0,3,6,9,12)]),('attack',[(20,0),(20,2),(40,2),(80,2),(120,2)])):
            clips=[];items=[]
            rr=np.repeat(ref,2,axis=1) if ref.shape[1]==1 else ref;rf=target/max(float(np.sqrt(np.mean(rr*rr))),1e-30);clips.extend([rr*rf,np.zeros((6000,2))])
            for values in grid:
                raw=c.shelf(base,*values) if kind=='shelf' else c.attack(base,*values)
                y,comp=c.normalize(raw,base);mono=y[0]*gain;level=target/max(float(np.sqrt(np.mean(mono*mono))),1e-30)
                clips.extend([np.repeat((mono*level)[:,None],2,axis=1),np.zeros((6000,2))]);items.append(dict(parameters=values,analysisEnergyGain=comp,playbackGain=level))
            reel=np.concatenate(clips);headroom=min(1.,.9/max(float(np.max(abs(reel))),1e-30));sf.write(out/f'{source}-{kind}-ladder.wav',reel*headroom,24000,subtype='PCM_16')
            metadata.append(dict(source=source,kind=kind,pair=index,referencePlaybackGain=rf,targetRms=target,headroom=headroom,items=items))
    link=os.path.relpath(parent,out)
    body='<!doctype html><meta charset="utf-8"><title>Luthier clarity listening</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px;line-height:1.5}audio,img{width:100%}</style><h1>Does brightness restore the missing clarity?</h1><p>The trained score selected no shelf boost for either source. A20ms onset accent produced only a tiny improvement. These stronger ladders expose the audible direction without claiming that a brighter clip is a better model.</p><p>Every clip below is matched to the same baseline receiver RMS for listening only, followed by one common headroom scalar. Reference stereo uses mean channel power. None of these playback scalars affect fitting or analysis.</p>'
    for source in study.SOURCES:
        s=summary[source]['evaluation'];body+=f'<h2>{source}</h2><p>New attack+sustain distance: baseline {s["baseline"]["loss"]:.3f}, selected attack {s["attack"]["loss"]:.3f}. Lower is better; not comparable to the earlier harmonic metric.</p>'
        body+=f'<p><b>Treble ladder:</b> reference → baseline → +3 → +6 → +9 → +12dB. All use the2500Hz pole corner.</p><audio controls src="{source}-shelf-ladder.wav"></audio>'
        body+=f'<p><b>Transient ladder:</b> reference → baseline →20 →40 →80 →120ms high-frequency accent. Fixed2500Hz high-pass copy, amount2, smooth gate peaking halfway through each interval.</p><audio controls src="{source}-attack-ladder.wav"></audio>'
        body+=f'<p><b>Three-note factorial comparison:</b> for each note, reference → balanced baseline → best nonzero shelf challenger → best nonzero attack challenger → both. These are RMS-leveled listening copies; full-score selections may be the null setting.</p><audio controls src="{link}/auditions/{source}-crispness-rms.wav"></audio>'
    body+=f'<p><a href="{link}/report.html">Full numerical report and original-level comparisons</a> · <a href="{link}/diagnostics.json">Percentile, temporal and initialization diagnostics</a></p><img src="{link}/crispness.png"><p>Only the predeclared first evaluation note supplies each ladder. No reselection or promotion. Attack completeness and the inherited balance filter remain limitations; boosting above3600Hz does not validate the physical model there.</p>'
    (out/'report.html').write_text(body);save(out/'provenance.json',dict(parentCompletionHash=digest(parent/'complete.json'),scriptHash=digest(Path(__file__)),purpose='Supplementaryplaybackonly; nofittingorreselection',clips=metadata));archive.finish(out);print(out/'report.html')

if __name__=='__main__':main()
