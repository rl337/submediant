"""Rate-only mechanical discretization test of frozen archived reduced bodies."""
import argparse
from pathlib import Path
import sys
import json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
from pyiv import get_injector
from scripts import luthier_source_inference_study as prior
from scripts import luthier_dimensions_study as dimensions
from scripts.luthier_wideband_report import errors,INTERVALS
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_discretization import DiscretizationConfig,DiscretizationAnalyzer

def run(parent,out):
    if out.exists():raise ValueError('Preserve attempts; choose a new directory')
    prior.verify(parent);bodies=dimensions.read(parent/'selected-bodies.json');choices=dimensions.read(parent/'frozen-cross.json')['selections']
    out.mkdir(parents=True);code=prior.archive(out)
    save(out/'protocol.json',dict(version='bilinear-rate-only-v1',parent=str(parent.resolve()),inputs={str((parent/n).resolve()):digest(parent/n) for n in ('complete.json','selected-bodies.json','frozen-cross.json')},code=code,archiveHash=digest(out/'source.zip'),
        rates=[24000,48000,96000,192000],intervals=INTERVALS,frequencyGrid='30..3600Hz every2Hz; shared idealpropagation atphysicalfrequency, noFIR/noresampler.',
        threshold='5%complex-responseL2 in each interval at eachreceiver; reportminimum testedrate meetingthissame-modelcriterion, not deliveredrendererperformance.',
        method='Recover squarednatural frequency,damping coefficient,modalresidue from archivednormalized accelerationbiquads; guardrelativecoefficientsums>1e-10; preservezeromodes;24k coefficient andcomplexresponse roundtrip.',
        limits=['Original reduced models, not fullFE references. Rate changes cannot repair geometry, mesh or modal truncation.',
            'No resampler/audio implementation, recordingfit, pernoteparameteradjustment or modelpromotion.',
            'Archived analog modal matrices are unavailable for these body payloads. Known-analog synthetic oracle tests supplement the coefficient/response roundtrip.']))
    analyzer=get_injector(DiscretizationConfig()).inject(DiscretizationAnalyzer);hz=np.arange(30.,3600.1,2.);results={};arrays={}
    for name,arm in {'nominal':dict(body='baseline'),**choices}.items():
        body=dimensions.parse_body(bodies[arm['body']]);responses,proof=analyzer.responses(body,hz,np.array(dimensions.RECEIVERS[1:]));bands={};passing=[]
        for rate in analyzer.options.rates:
            bands[str(rate)]={}
            for label,lo,hi in INTERVALS:
                mask=((hz>=lo) if lo==30 else hz>lo)&(hz<=hi)
                bands[str(rate)][label]=errors(responses[str(rate)][:,mask],responses['continuous'][:,mask])
            if all(row['relativeL2']<=.05 for interval in bands[str(rate)].values() for row in interval):passing.append(rate)
        results[name]=dict(roundTrip=proof,byRate=bands,minimumPassingTestedRate=min(passing) if passing else None)
        for key,value in responses.items():arrays[name+'-'+key]=value
    np.savez_compressed(out/'responses.npz',hz=hz,**arrays);save(out/'results.json',results)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,8))
    for ax,(name,item) in zip(axes.flat,results.items()):
        for label,_,_ in INTERVALS:
            ax.plot(np.array(analyzer.options.rates)/1000,[100*max(r['relativeL2'] for r in item['byRate'][str(rate)][label]) for rate in analyzer.options.rates],marker='o',label=label+'Hz')
        ax.axhline(5,color='gray',linestyle='--');ax.set_yscale('log');ax.set_xscale('log',base=2);ax.set_xticks([24,48,96,192],['24','48','96','192']);ax.set_title(name);ax.set_xlabel('Hypothetical internal rate (kHz)');ax.set_ylabel('Worst-receiver response error (%)');ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(out/'rate-errors.png',dpi=150);plt.close(fig)
    summary={name:dict(minimumPassingTestedRate=r['minimumPassingTestedRate'],worstErrorPercent={rate:100*max(v['relativeL2'] for rows in bands.values() for v in rows) for rate,bands in r['byRate'].items()}) for name,r in results.items()}
    save(out/'summary.json',summary)
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Luthier discretization rates</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px}img{width:100%}</style><h1>Same-model mechanical discretization</h1><p>Fixed archived reduced bodies; shared ideal propagation; continuous-model reference. No rendering/resampler implemented. Higher rates do not resolve missing modes or mesh sensitivity.</p><img src="rate-errors.png"><p><a href="results.json">Full receiver metrics and round-trip proofs</a></p>')
    prior.finish(out);print(json.dumps(summary,indent=2))

def audit(out):
    prior.verify(out);p=dimensions.read(out/'protocol.json')
    if digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Archive changed')
    for name,h in p['inputs'].items():
        if digest(Path(name))!=h:raise ValueError('Input changed')
    print('Audit passed',out)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('run');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    r=sub.add_parser('audit');r.add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='run':run(a.parent,a.output)
    else:audit(a.output)

if __name__=='__main__':main()
