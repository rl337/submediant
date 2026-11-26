"""Registered independent gain/rate/gate grid for additive bowed tremolo copies."""
import argparse
from dataclasses import replace,asdict
from hashlib import sha256
from pathlib import Path
import json
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_pulse_audition import PulseStudyConfig, rms
from scripts.bowed_texture_study import audit as audit_parent, protocol as parent_protocol, context, targets, waveform_scores, prepare_cache, cached_scores, guarded
from scripts.urmp_phrase_study import save,digest,studio_replay
from scripts.physical_modeler import snapshot
from submediant.bowed_pulse import PulseBowedModel,PulseResponse,PulseBowedConfig,PulseEnvelope
from submediant.bowed_physics import definition
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_texture_fit import TextureObjective,aggregate
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.instrument_description import canonical_json
from submediant.audio_component import BlockOptions
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
def verify(out,code=True):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocol_sha256']:raise ValueError('Protocol changed')
    parent=Path(p['parent']);audit_parent(parent)
    for name,h in p['inputs'].items():
        if digest(Path(name))!=h:raise ValueError('Input changed')
    if code:
        for name,h in p['source_sha256'].items():
            if digest(ROOT/name)!=h:raise ValueError('Source changed')
    return p,parent_protocol(parent,False)
def register(parent,out):
    if out.exists():raise ValueError('Use new grid directory')
    audit_parent(parent);out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    p=dict(parent=str(parent),inputs={str(parent/n):digest(parent/n) for n in ('protocol.json','complete.json')},
        rates=[40,80,120,160,200],gains=[0,.1,.2,.35,.5],boosts=[1,3,6],unique_candidates_per_family=61,tie_policy='First in frozen loop order, strict lower loss only',cache_atol=2e-14,objective_atol=1e-9,
        source_sha256={n:sha256(d).hexdigest() for n,d in files.items()},source_zip_sha256=digest(out/'source.zip'),
        scope='Independent per-family bounded development grid; previously examined note groups. Select on fit groups only, freeze all three before validation. No promotion.',
        gate='B*g/(1+(B-1)*g), g=clip(contact-1,0,1); shared-gesture smooth edges applied afterward.',
        objective='Existing conditional texture loss; report components, harmonic and low-bite guards. Listening acceptance remains separate.',
        cache='Native gain0.5 minus baseline divided by0.5; mix waveform/complex spectra before powers. Independent native selection replay.',
        limits=['Unknown bow/geometry/recording chain; no recovered friction or physical rate.','Previously exposed validation is retrospective development, not unseen confirmation.','Best tested grid point is not a continuous or universal optimum. Boundary minima require further investigation.'])
    save(out/'protocol.json',p);save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
def native(ctx,response,inj):
    m=PulseBowedModel.from_contact(ctx['seed'],response)
    x=inj.inject(BowedInstrumentFactory).create(definition(m)).process(ctx['resolved'],{},ctx['frames']).outputs['out']*ctx['gain']
    return m,x

def fit(out):
    p,parent=verify(out);save(out/'fit-started.json',{});inj=get_injector(PulseStudyConfig());objective=inj.inject(TextureObjective);all_results={}
    for track in parent['tracks']:
        family=track['family'];ctx=context(track,inj);prepared=targets(track,'fit',objective);base=ctx['tagged'];baseline=aggregate(waveform_scores(base,prepared,objective))
        neutral=PulseResponse(clone_gain=0);trials=[dict(response=asdict(neutral),summary=baseline,guard=True)];best=trials[0]
        cache_ctx=dict(ctx,dry=base);basis_for_best=None;linearity=[]
        for boost in p['boosts']:
            for rate in p['rates']:
                response=PulseResponse(rate_hz=rate,clone_gain=.5,gate_boost=boost);_,high=native(ctx,response,inj);basis=(high-base)/.5
                if (rate,boost) in ((40,1),(120,3),(200,6)):
                    for test_gain in (.2,.35):
                        _,direct=native(ctx,replace(response,clone_gain=test_gain),inj)
                        error=float(np.max(abs(direct-(base+test_gain*basis))))
                        np.testing.assert_allclose(direct,base+test_gain*basis,rtol=0,atol=p['cache_atol'])
                        linearity.append(dict(rate=rate,boost=boost,gain=test_gain,max_error=error))
                cache=prepare_cache(cache_ctx,basis[None,:],prepared,objective,337)
                for gain in p['gains'][1:]:
                    r=replace(response,clone_gain=gain);rows=cached_scores(cache,(gain,),objective);s=aggregate(rows);ok=guarded(s,baseline)
                    record=dict(response=asdict(r),summary=s,guard=ok);trials.append(record)
                    if ok and s['loss']<best['summary']['loss']:best=record;basis_for_best=basis.copy()
                print(family,'boost',boost,'rate',rate,'best loss',round(best['summary']['loss'],6),flush=True)
        assert len(trials)==p['unique_candidates_per_family']
        response=PulseResponse(**best['response']);model,wave=native(ctx,response,inj)
        expected=base if basis_for_best is None else base+response.clone_gain*basis_for_best
        np.testing.assert_allclose(wave,expected,rtol=0,atol=2e-14)
        replay=aggregate(waveform_scores(wave,prepared,objective));assert abs(replay['loss']-best['summary']['loss'])<1e-9
        assert guarded(replay,baseline)
        result=dict(linearity_proofs=linearity,model=model.payload(),selected=best,trials=trials,native_training=replay,native_cache_max_error=float(np.max(np.abs(wave-expected))),
            boundary=dict(gain=response.clone_gain in (0,.5),rate=response.rate_hz in (40,200),boost=response.gate_boost in (1,6)),objective_calls=len(trials))
        save(out/(family+'-fit.json'),result);all_results[family]=result
    verify(out);save(out/'frozen.json',all_results);save(out/'fit-complete.json',dict(frozen_sha256=digest(out/'frozen.json')))

def evaluate(out):
    import soundfile as sf
    p,parent=verify(out);frozen=read(out/'frozen.json');assert digest(out/'frozen.json')==read(out/'fit-complete.json')['frozen_sha256']
    save(out/'validation-opened.json',dict(frozen_sha256=digest(out/'frozen.json')))
    inj=get_injector(PulseStudyConfig());objective=inj.inject(TextureObjective);diagnostic=inj.inject(InstrumentTimbreAnalyzer)
    class Tiny(PulseBowedConfig):
        def get_block_options(self):return BlockOptions(137)
    summaries=[]
    for track in parent['tracks']:
        family=track['family'];folder=out/family;folder.mkdir();ctx=context(track,inj);prepared=targets(track,'validation',objective)
        selected=PulseBowedModel.parse(canonical_json(frozen[family]['model'])).pulse
        variants={'previous20':PulseResponse(rate_hz=120 if family=='cello' else 200), 'selected':selected,'mean-control':replace(selected,steady=True)}
        waves={'original':ctx['tagged']};results={};baseline=aggregate(waveform_scores(ctx['tagged'],prepared,objective));active=np.zeros(ctx['frames'],bool)
        for n in ctx['notes']:active[n.start_frame:n.end_frame]=True
        for name,response in variants.items():
            model,raw=native(dict(ctx,gain=1.),response,inj);wave=raw*ctx['gain']
            replay=studio_replay(definition(model),ctx['notes'],ctx['frames'],Tiny,folder)
            np.testing.assert_array_equal(raw,replay)
            assert np.isfinite(wave).all() and np.max(np.abs(wave[-240:]))<1e-8
            sf.write(folder/(name+'-raw.wav'),replay,24000,subtype='FLOAT');waves[name]=wave
        for name,wave in waves.items():
            rows=waveform_scores(wave,prepared,objective);s=aggregate(rows);diag=[]
            for item in prepared:
                row=item['row'];diag.append(dict(source=row,diagnostics=diagnostic.compare_steady(item['audio'],wave[row['start_frame']:row['stop_frame']],sample_rate=24000,fundamental_hz=row['hz'])))
            save(folder/(name+'-diagnostics.json'),dict(objective_rows=rows,shared_diagnostics=diag))
            results[name]=dict(validation=s,guard=guarded(s,baseline),peak=float(np.max(np.abs(wave))),rms=rms(wave[active]),tail=float(np.max(np.abs(wave[-240:]))))
        ref,rate=sf.read(track['reference']);assert rate==24000;reference=np.zeros(ctx['frames']);reference[track['start_frame']:track['stop_frame']]=ref
        listen={'reference':reference,**waves};common=min(1.,.9/max(float(np.max(np.abs(x))) for x in listen.values()));clips={};matched={}
        for name,wave in listen.items():
            chunks=[]
            for span in track['audition_ranges']:
                x=wave[span['start_frame']:span['stop_frame']].copy()*common;edge=min(120,len(x)//2);x[:edge]*=np.linspace(0,1,edge);x[-edge:]*=np.linspace(1,0,edge);chunks.extend([x,np.zeros(4800)])
            clips[name]=np.concatenate(chunks)
            matched[name]=rms(ctx['tagged'][active])/rms(wave[active])
            sf.write(folder/(name+'-validation.wav'),clips[name],24000,subtype='PCM_24')
            sf.write(folder/(name+'-phrase.wav'),wave[track['start_frame']:track['stop_frame']]*common,24000,subtype='PCM_24')
        order=['reference','original','previous20','selected'];sf.write(folder/'comparison.wav',np.concatenate([x for n in order for x in (clips[n],np.zeros(12000))]),24000,subtype='PCM_24')
        sf.write(folder/'mean-control-comparison.wav',np.concatenate([x for n in ('original','mean-control','selected') for x in (clips[n],np.zeros(12000))]),24000,subtype='PCM_24')
        matched_peak=max(np.max(abs(clips[n]*matched[n])) for n in order);headroom=min(1.,.9/matched_peak)
        sf.write(folder/'matched-comparison.wav',np.concatenate([x for n in order for x in (clips[n]*matched[n]*headroom,np.zeros(12000))]),24000,subtype='PCM_24')
        gates=np.concatenate([inj.inject(PulseEnvelope).gate(n,np.arange(n.start_frame,n.end_frame),selected) for n in ctx['resolved']])
        report=dict(gate_mean=float(np.mean(gates)),gate_active_fraction=float(np.mean(gates>0)),mean_cycle_added_gain=float(np.mean(gates)*selected.clone_gain*.5),family=family,selected=asdict(selected),results=results,support=track['qualification']['validation'],common_gain=common,matched_gains=matched,matched_headroom=headroom,boundary=frozen[family]['boundary'],order=order)
        save(folder/'report.json',report);summaries.append(report);print(family,asdict(selected),{n:round(v['validation']['loss'],6) for n,v in results.items()},flush=True)
    verify(out);save(out/'report.json',dict(tracks=summaries,limits=p['limits']))
    save(out/'complete.json',{str(x.relative_to(out)):digest(x) for x in sorted(out.rglob('*')) if x.is_file()})

def audit(out):
    verify(out,False)
    assert digest(out/'frozen.json')==read(out/'fit-complete.json')['frozen_sha256']
    for n,h in read(out/'complete.json').items():
        if digest(out/n)!=h:raise ValueError('Artifact changed')
    print('Grid models, inputs, frozen selection and artifacts verified.')
def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for name in ('fit','evaluate','audit'):sub.add_parser(name).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    try:
        if a.action=='register':register(a.parent,a.output)
        elif a.action=='fit':fit(a.output)
        elif a.action=='evaluate':evaluate(a.output)
        else:audit(a.output)
    except BaseException as e:
        failed=a.output/(a.action+'-failed.json')
        if a.output.exists() and not failed.exists():save(failed,dict(error=str(e)))
        raise
if __name__=='__main__':main()
