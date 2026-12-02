"""Frozen per-recording quantile bands and cumulative well-matched-band removal."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.frequency_residual_study import audit as audit_parent
from scripts.urmp_phrase_study import save,digest
from scripts.physical_modeler import snapshot
from submediant.frequency_residual import FrequencyResidualAnalyzer,FrequencyResidualOptions
from submediant.reference_energy_bands import ReferenceBandConfig,ReferenceBandAnalyzer,ReferenceSpectrum,canonical,framewise_band_report,removal_curve

class StudyConfig(ReferenceBandConfig):
    def get_frequency_residual_options(self):return FrequencyResidualOptions()
    def get_frequency_residual_analyzer_class(self):return FrequencyResidualAnalyzer
    def configure(self):
        super().configure()
        self.register_instance(FrequencyResidualOptions,self.get_frequency_residual_options())
        self.register(FrequencyResidualAnalyzer,self.get_frequency_residual_analyzer_class(),singleton=True)

def audit(out):
    pins=json.loads((out/'complete.json').read_text())
    for name,expected in pins.items():
        if digest(out/name)!=expected:raise ValueError('Artifact changed: '+name)
    p=json.loads((out/'protocol.json').read_text())
    for path,expected in p['inputs'].items():
        if digest(Path(path))!=expected:raise ValueError('Input changed: '+path)
    print('Verified',out,flush=True)

def run(parent,out):
    import soundfile as sf
    from unchartable import Chart, Series
    from submediant.report_charts import save_report
    parent=parent.resolve();out=out.resolve()
    if out.exists():raise ValueError('Use a new output directory; preserve completed evidence')
    audit_parent(parent)
    inputs={str(parent/'complete.json'):digest(parent/'complete.json')}
    for family in ('violin','viola','cello'):
        for name in ('reference.wav','original.wav','selected.wav','report.json'):
            path=parent/family/name;inputs[str(path)]=digest(path)
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    protocol=canonical(dict(id='submediant.quantile-stft-full-domain-v1',sampleRate=24000,windowFrames=2048,hopFrames=256,
        window='periodic Hann',detrend=False,boundary='zeros',padded=True,scaling='scipy STFT spectrum; one-sided powers; equal frame weights',bandwidth='DC–Nyquist'))
    save(out/'protocol.json',dict(inputs=inputs,source_sha256={n:sha256(d).hexdigest() for n,d in files.items()},source_zip_sha256=digest(out/'source.zip'),
        measurement=json.loads(protocol),rankingModel='selected',ranking='Ascending framewise band error/reference power; under1% reference bands ranked last, not called matched.',
        inputPrecision='Pinned common-gain PCM24 auditions from previous completed experiment; no refitting, alignment or level matching. Quantization differs from historical native-double scores.',
        limitations=['Target-conditioned examined recordings, not new held-out validation.','Hard-bin analysis masks and inverse-STFT playback; audible ringing possible; spectral accounting is not post-ISTFT waveform energy.',
            'The same frozen reference partition and selected-model removal order apply to both candidates. No optimizer bands are excluded.','Static mean-power discrepancy and framewise magnitude discrepancy are distinct.','Noise, pitch, timing and recording-chain differences remain confounded.']))
    inj=get_injector(StudyConfig());a=inj.inject(ReferenceBandAnalyzer);f=inj.inject(FrequencyResidualAnalyzer);reports=[]
    charts = []
    for row,family in enumerate(('violin','viola','cello')):
        folder=out/family;folder.mkdir();waves={}
        for name in ('reference','original','selected'):
            x,rate=sf.read(parent/family/(name+'.wav'));assert rate==24000 and x.ndim==1;waves[name]=x
        assert len({len(x) for x in waves.values()})==1
        z={n:f.transform(x) for n,x in waves.items()}
        def spectrum(name):return ReferenceSpectrum(np.mean(abs(z[name])**2,axis=1)*f.one_sided,protocol,inputs[str(parent/family/(name+'.wav'))],canonical(dict(sourceName=name+'.wav',frames=len(waves[name]),scope='whole recording excerpt',encoding='SHA256 of PCM24 WAV file')))
        ref=spectrum('reference');schema=a.fit_spectrum(ref);save(folder/'schema.json',schema.to_json())
        results={name:dict(static=a.compare_spectra(ref,spectrum(name),schema),framewise=framewise_band_report(z['reference'],z[name],schema,protocol_json=protocol)) for name in ('original','selected')}
        rows=results['selected']['framewise']['bands']
        order=sorted(range(len(rows)),key=lambda i:(rows[i]['normalizedErrorPercent'] is None,rows[i]['normalizedErrorPercent'] or 0,i))
        for name,result in results.items():result['removal']=removal_curve(result['framewise'],order)
        audio={}
        # Remove up to three supported bands in the declared common order.
        supported=sum(v['normalizedErrorPercent'] is not None for v in rows)
        counts=sorted(set([0,min(1,supported),min(3,supported)]))
        for count in counts:
            mask=np.ones(len(f.freq))
            for index in order[:count]:mask-=schema.weights()[index]
            for name in waves:audio[f'drop-{count}-{name}']=f.restore(z[name]*mask[:,None],len(waves[name]))
        peak=max(float(abs(x).max()) for x in audio.values());gain=min(1.,.9/max(peak,1e-30))
        for count in counts:
            sf.write(folder/f'drop-{count}-comparison.wav',np.concatenate([part for name in ('reference','original','selected') for part in (audio[f'drop-{count}-{name}']*gain,np.zeros(12000))]),24000,subtype='PCM_24')
        report=dict(family=family,schemaId=schema.identity,removalOrder=order,results=results,listeningGain=gain,listeningOrder=['reference','original','selected'],sourceCommonGain=json.loads((parent/family/'report.json').read_text())['common_headroom'])
        save(folder/'report.json',report);reports.append(report)
        edges = schema.frequency_edges
        labels = tuple(f'{edges[i]:.0f}–{edges[i+1]:.0f}' for i in range(schema.effective_bands))
        shares = tuple(Series(name, tuple(float(v) for v in 100*(schema.weights()@spectrum(name).power)/spectrum(name).power.sum()))
                       for name in ('reference','original','selected'))
        charts.append(Chart(labels, shares, title=f'{family}: {schema.effective_bands}/11 resolved bands (Hz)',
                            y_label='Share of each recording energy (%)'))
        count = len(results['selected']['removal'])
        charts.append(Chart(tuple(str(i) for i in range(count)),
                            tuple(Series(name, tuple(v['normalizedErrorPercent'] for v in result['removal']))
                                  for name, result in results.items()), kind='line', x_values=tuple(range(count)),
                            title=family+': full-domain score at zero; same removal order',
                            x_label='Bands removed in selected-model match order',
                            y_label='Remaining framewise magnitude NRMSE (%)'))
        print(family,'edges Hz',list(edges),'full errors',{n:r['framewise']['unfiltered']['normalizedErrorPercent'] for n,r in results.items()},'drop3',results['selected']['removal'][min(3,supported)],flush=True)
    save_report(out/'reference-bands.png', charts, columns=2, panel_width=1500)
    save(out/'report.json',dict(tracks=reports))
    for path,expected in inputs.items():assert digest(Path(path))==expected
    save(out/'complete.json',{str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*')) if p.is_file()});audit(out)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    r=s.add_parser('run');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    r=s.add_parser('audit');r.add_argument('output',type=Path)
    r=s.add_parser('bridge');r.add_argument('study',type=Path);r.add_argument('output',type=Path)
    r=s.add_parser('summary');r.add_argument('output',type=Path)
    args=p.parse_args(argv)
    if args.action=='run':run(args.parent,args.output)
    elif args.action=='bridge':
        from scripts.reference_band_bridge import run as bridge
        bridge(args.study,args.output)
    elif args.action=='summary':
        from scripts.summarize_reference_bands import main as summary
        summary([str(args.output)])
    else:audit(args.output)
if __name__=='__main__':main()
