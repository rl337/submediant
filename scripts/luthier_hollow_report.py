"""Audited continuous-phrase auditions and compact hollow-body study summary."""
import argparse,json
from pathlib import Path
import numpy as np
import soundfile as sf
from scripts import luthier_hollow_study as study
from scripts.urmp_phrase_study import save,digest


def report(parent,out):
    study.prior.audit(parent)
    if out.exists():raise ValueError('Use a new report directory')
    original=study.source.read(parent/'report.json');evaluation=study.source.read(parent/'evaluation.json')
    orders=original['listening']['orders'];out.mkdir(parents=True)
    names=sorted({n for order in orders.values() for n in order});clips={};inputs={}
    for name in names:
        path=parent/(name+'-phrase.wav');inputs[str(path.resolve())]=digest(path)
        x,rate=sf.read(path,frames=6*24000)
        if rate!=24000 or x.ndim!=1 or len(x)!=6*24000:raise ValueError('Expected six-second mono24kHz excerpt')
        x=x.copy();x[-120:]*=np.linspace(1,0,120);clips[name]=x
    for name,order in orders.items():
        sf.write(out/(name+'-phrase-comparison.wav'),np.concatenate([v for n in order for v in (clips[n],np.zeros(12000))]),24000,subtype='PCM_24')
    base=evaluation['baseline']['notes'];summary={}
    for name,r in evaluation.items():
        summary[name]=dict(original['scores'][name],shapeImprovedNotes=sum(b['loss']<a['loss'] for a,b in zip(base,r['notes'])),
            harmonicNoteIds=[n['noteId'] for n in r['notes'] if n['harmonic']['available']])
    save(out/'report.json',dict(parentCompleteHash=digest(parent/'complete.json'),implementationHash=digest(Path(__file__)),inputs=inputs,
        excerpt=dict(startSeconds=0,durationSeconds=6,endFadeFrames=120,orders=orders,scope='First six seconds of full source excerpt, selected by position only; mixed fitting/evaluation notes for listening, not independent validation. Reuses parent RMS gains and headroom without further normalization.'),summary=summary,limits=original['limits']))
    save(out/'complete.json',{p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()})
    print(json.dumps(summary,indent=2))


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('parent',type=Path);parser.add_argument('out',type=Path);a=parser.parse_args(arguments);report(a.parent,a.out)
