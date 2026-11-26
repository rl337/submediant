"""Independent per-recording contact fits with frozen gestures and grouped validation."""
import argparse
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_contact_study import ContactStudyConfig
from scripts.urmp_expression_study import audit as audit_expression, verify as verify_expression, compress_curve
from scripts.bow_bite_study import audit as audit_bites
from scripts.urmp_phrase_study import digest, save, studio_replay
from scripts.physical_modeler import snapshot
from submediant.bowed_texture import ContactTexture, TextureLaw, TextureBowedModel, TextureCarrier, TextureHarmonicFactory, TextureContactFactory, TextureBowedConfig
from submediant.bowed_texture_fit import TextureFitOptions, TextureObjective, aggregate
from submediant.bowed_contact import parse_contact_candidate
from submediant.bowed_physics import definition
from submediant.bowed_dsp import ContactNoiseFactory, BowedInstrumentFactory
from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions
from submediant.bowed_controls import ContactDriveCurve
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.performance_model import BendPoint
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.audio_component import BlockOptions
from submediant.instrument_description import canonical_json
from submediant.instrument_timbre import InstrumentTimbreAnalyzer

ROOT=Path(__file__).resolve().parents[1]
CELLS=tuple((attack,decay,contrast) for attack,decay in ((.004,.025),(.012,.060),(.026,.120)) for contrast in (0.,1.))
STEPS=(2.,.8,.2,.05)
TRAIN_SEEDS=(337,991)
EVAL_SEEDS=(337,991,1237)

class TextureStudyConfig(ContactStudyConfig):
    def get_contact_factory_class(self):return TextureHarmonicFactory
    def get_texture_carrier_class(self):return TextureCarrier
    def get_texture_contact_factory_class(self):return TextureContactFactory
    def get_texture_objective_class(self):return TextureObjective
    def get_texture_fit_options(self):return TextureFitOptions()
    def configure(self):
        super().configure();self.register(TextureCarrier,self.get_texture_carrier_class(),singleton=True)
        self.register(ContactNoiseFactory,self.get_texture_contact_factory_class(),singleton=True)
        self.register_instance(TextureFitOptions,self.get_texture_fit_options());self.register(TextureObjective,self.get_texture_objective_class(),singleton=True)


def read(path):return json.loads(path.read_text())


def controls_and_inventory(track,expression,bites):
    lo=track['start_frame'];by_id={n['index']:n for n in expression['notes']};controls=[];all_rows=[];note_roles=[];used=set()
    for ordinal,n in enumerate(track['notes']):
        start=n['start_frame'];stop=start+n['duration_frames'];role='validation' if (ordinal//4)%3==2 else 'fit'
        note_roles.append(dict(index=n['index'],ordinal=ordinal,group=ordinal//4,role=role,pitch=n['pitch'],string=n['string'],start_frame=start,stop_frame=stop))
        observed=[r for r in bites['timeseries'] if r['note_ids']==[str(n['index'])] and start<=r['frame']+lo<stop]
        interior=[r for r in observed if 0<(r['frame']+lo-start)/(stop-start)<1]
        x=np.array([0.,*[(r['frame']+lo-start)/(stop-start) for r in interior],1.])
        y=np.array([1+min(max(r['rise_index'] or 0.,0),2)/2 for r in interior])
        y=np.r_[y[0] if len(y) else 1.,y,y[-1] if len(y) else 1.]
        chosen,error=compress_curve(x,y,16,.04);at=np.round(x[chosen],3);levels=np.round(y[chosen],2)
        if len(np.unique(at))!=len(at):raise ValueError('Contact knot quantization collision')
        error['quantized_max_error']=float(np.max(np.abs(y-np.interp(x,at,levels))))
        e=by_id[n['index']];controls.append(dict(index=n['index'],amplitude=e['amplitude'],bends=e['bends'],
            contact=dict(points=[dict(at=float(a),level=float(b)) for a,b in zip(at,levels)]),contact_compression=error))
        margin=48 if ordinal and track['notes'][ordinal-1].get('overlap_repair_frames',0) else 0
        length=min(5760,stop-start-margin)
        if length<2048:continue
        usable=[r for r in observed if r['usable'] and r['rise_index'] is not None]
        inner=[r for r in usable if r['phase']=='interior']
        loud=max((r['energy_db'] for r in usable),default=-999)
        low=[r for r in inner if r['energy_db']>=loud-18]
        anchors=[('attack',start+margin)]
        if inner:
            r=max(inner,key=lambda r:r['rise_index']);anchors.append(('interior-texture',r['frame']+lo-length//2))
        if low:
            r=min(low,key=lambda r:(r['rise_index'],r['frame']));anchors.append(('low-bite',r['frame']+lo-length//2))
        for stratum,at_frame in anchors:
            left=max(start+margin,min(at_frame,stop-length));right=left+length
            key=(left,right)
            if key in used:continue
            used.add(key);all_rows.append(dict(id=f"{n['index']}-{stratum}",note_id=n['index'],group=ordinal//4,role=role,stratum=stratum,
                start_frame=left,stop_frame=right,hz=n['hz'],pitch=n['pitch'],string=n['string'],duration_seconds=length/24000,
                onset_offset_seconds=(left-start)/24000,overlap_repair_frames=n.get('overlap_repair_frames',0)))
    selected=[]
    for role,cap in (('fit',6),('validation',4)):
        for stratum in ('attack','interior-texture','low-bite'):
            rows=sorted((r for r in all_rows if r['role']==role and r['stratum']==stratum),key=lambda r:r['start_frame'])
            if len(rows)>cap:rows=[rows[i] for i in np.linspace(0,len(rows)-1,cap).round().astype(int)]
            selected.extend(rows)
    groups={}
    for n in note_roles:
        if n['role']=='validation':groups.setdefault(n['group'],[]).append(n)
    ranges=[dict(group=g,start_frame=min(n['start_frame'] for n in ns),stop_frame=max(n['stop_frame'] for n in ns)) for g,ns in groups.items()]
    ranges=sorted(sorted(ranges,key=lambda r:r['stop_frame']-r['start_frame'],reverse=True)[:3],key=lambda r:r['start_frame'])
    qualification={}
    for role in ('fit','validation'):
        rows=[r for r in selected if r['role']==role]
        counts={s:sum(r['stratum']==s for r in rows) for s in ('attack','interior-texture','low-bite')}
        intervals=sorted((r['start_frame'],r['stop_frame']) for r in rows);merged=[]
        for a,b in intervals:
            if not merged or a>merged[-1][1]:merged.append([a,b])
            else:merged[-1][1]=max(merged[-1][1],b)
        qualification[role]=dict(unique_observation_seconds=sum(b-a for a,b in merged)/24000,snippets=len(rows),note_ids=sorted({r['note_id'] for r in rows}),counts=counts,
            eligible_seconds=sum(r['duration_seconds'] for r in rows),adequate=all(v>=2 for v in counts.values()) and len({r['note_id'] for r in rows})>=3)
    return dict(controls=controls,windows=selected,note_roles=note_roles,qualification=qualification,audition_ranges=ranges)


def inventory(parent,bites):
    _,base,_=verify_expression(parent);result={}
    for t in base['tracks']:
        result[t['family']]=controls_and_inventory(t,read(parent/(t['family']+'-controls.json')),read(bites/t['family']/'reference-analysis.json'))
    return base,result


def register(parent,bites,out):
    if out.exists():raise ValueError('Preserve registered experiments')
    audit_expression(parent);audit_bites(bites)
    base,prepared=inventory(parent,bites)
    if any(not v['qualification']['fit']['adequate'] for v in prepared.values()):raise ValueError('Insufficient fit support; no validation fallback')
    inputs={str(parent/'complete.json'):digest(parent/'complete.json'),str(bites/'complete.json'):digest(bites/'complete.json')}
    tracks=[]
    for t in base['tracks']:
        family=t['family'];ref=parent/family/'reference-raw.wav';f0=Path(base['source'])/f"Dataset/{t['folder']}/F0s_{t['track']}.txt"
        for path in (ref,ref.with_name('fitted-expressive-raw.wav'),f0,parent/(family+'-controls.json'),bites/family/'reference-analysis.json',parent/family/'report.json'):
            inputs[str(path)]=digest(path)
        e=read(parent/(family+'-controls.json'));gain=read(parent/family/'report.json')['conditions']['fitted-expressive']['listening_gain']
        tracks.append(dict(family=family,notes=t['notes'],start_frame=t['start_frame'],stop_frame=t['stop_frame'],reference=str(ref),f0=str(f0),
            reference_scale=e['amplitude_reference_scale'],fixed_model_gain=gain,seed_model=base['models'][family]['fitted'],**prepared[family]))
    files=snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    p=dict(format='submediant.independent-bite-fit',version=1,tracks=tracks,inputs=inputs,
        source_sha256={k:sha256(v).hexdigest() for k,v in files.items()},source_zip_sha256=digest(out/'source.zip'),
        cells=CELLS,steps=STEPS,train_seeds=TRAIN_SEEDS,evaluation_seeds=EVAL_SEEDS,max_objective_requests_per_arm=150,
        objective=asdict(TextureFitOptions()),objective_id=TextureObjective.implementation_id,
        ownership='Independent fitted contact models for each recording and mechanism; no pooled coefficients, automatic parents or instrument promotion.',
        split='Four-note chronological groups; every third group validation. Full FFT/snippet support inside one note. Deterministic balanced snippet inventory frozen before fits.',
        controls='Frozen target-derived pitch/amplitude and bite curves. c=1+min(rise_index,2)/2; additional contrast maps c to c*(1+contrast*(c-1)). No per-event fit. Pressure remains .6.',
        carrier='Unit-variance Gaussian; bipolar Bernoulli impulses at240/sec; fixed equal Gaussian+impulse mixture divided by sqrt2. Three fixed Butterworth bands. No phase-locked friction claim.',
        guards='Training harmonic-error <=1.1*tagged-incumbent+0.02; low-bite power ratio <=max(2,1.05*tagged-incumbent). All arms and tradeoffs retained.',
        limits=['Retrospective conditional validation on previously examined URMP excerpts, not independent performance prediction.',
                'Only one recording per family; bow/specimen/rosin/pressure/speed/recording chain unknown.',
                'Tonal/body models are frozen inherited seeds. These are independent contact hypotheses, not instruments recovered from scratch.',
                'Sparse impulses test intermittency, not solved stick-slip. Fixed mixture has no extra fitted mixture parameter.',
                'Cello validation may cover only four notes; exact support is published. No fit/validation fallback or selection on validation.'],license=base['license'])
    save(out/'protocol.json',p);save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
    for t in tracks:print(t['family'],t['qualification'],flush=True)


def protocol(out,code=True):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocol_sha256']:raise ValueError('Protocol changed')
    for name,h in p['inputs'].items():
        if digest(Path(name))!=h:raise ValueError('Input changed')
    if code:
        for name,h in p['source_sha256'].items():
            if digest(ROOT/name)!=h:raise ValueError('Source changed')
    return p


def notes_for(track,tagged=True):
    controls={n['index']:n for n in track['controls']};notes=[]
    for n in track['notes']:
        c=controls[n['index']]
        notes.append(BowedNote(f"n{n['index']}",n['start_frame'],n['duration_frames'],n['pitch'],.7,'melody',
            bends=tuple(BendPoint(**b) for b in c['bends']),bow=BowTechnique(string=n['string'],amplitude=BowAmplitudeShape.from_dict(c['amplitude']),
            contact_curve=ContactDriveCurve.from_dict(c['contact']) if tagged else None)))
    return tuple(notes)


def context(track,inj):
    seed=parse_contact_candidate(canonical_json(track['seed_model']));notes=notes_for(track);d=definition(seed)
    performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    resolved=performer.resolve(d,notes,(),BeatClock(120));frames=max(n.end_frame for n in notes)+4*24000
    factory=inj.inject(BowedInstrumentFactory);gain=track['fixed_model_gain']
    dry=factory.create(definition(replace(seed,bite=0))).process(resolved,{},frames).outputs['out']*gain
    tagged=factory.create(d).process(resolved,{},frames).outputs['out']*gain
    original=performer.resolve(d,notes_for(track,False),(),BeatClock(120))
    incumbent_raw=factory.create(d).process(original,{},frames).outputs['out'];incumbent=incumbent_raw*gain
    # Independently pin the unchanged historical expression playback (float WAV precision).
    old_path=Path(track['reference']).with_name('fitted-expressive-raw.wav')
    import soundfile as sf
    old,rate=sf.read(old_path)
    np.testing.assert_array_equal(incumbent_raw[track['start_frame']:track['stop_frame']].astype(np.float32),old.astype(np.float32))
    return dict(seed=seed,notes=notes,resolved=resolved,frames=frames,dry=dry,tagged=tagged,incumbent=incumbent,gain=gain)


def targets(track,role,objective):
    import soundfile as sf
    f0=np.loadtxt(track['f0']);f0[:,0]=np.rint(f0[:,0]*24000)
    rows=[r for r in track['windows'] if r['role']==role];prepared=[]
    with sf.SoundFile(track['reference']) as f:
        for row in rows:
            f.seek(row['start_frame']-track['start_frame']);x=f.read(row['stop_frame']-row['start_frame'],dtype='float64')
            prepared.append(dict(row=row,audio=x,target=objective.prepare(x,row,f0,track['reference_scale'])))
    return prepared


def waveform_scores(wave,prepared,objective,seed=337):
    rows=[]
    for item in prepared:
        r=item['row'];x=wave[r['start_frame']:r['stop_frame']]
        rows.append(dict(id=r['id'],note_id=r['note_id'],stratum=r['stratum'],seed=seed,**objective.compare(x,objective.transform(x),item['target'])))
    return rows


def native_basis(ctx,texture,inj,verify=True):
    model=TextureBowedModel.from_contact(ctx['seed'],texture);d=definition(model)
    factory=inj.inject(ContactNoiseFactory);basis=np.zeros((3,ctx['frames']));proof=[]
    for string in d.strings:
        if not any(n.string_event.string==string.id for n in ctx['resolved']):continue
        source=factory.create(d,string);b=source.render_basis(ctx['resolved'],ctx['frames'])
        if verify:
            expected=np.zeros(ctx['frames'])
            for g,values in zip(texture.band_gains,b):expected+=g*values
            actual=source.process(ctx['resolved'],{},ctx['frames']).outputs['out']
            np.testing.assert_array_equal(actual,expected);proof.append(string.id)
        basis+=b
    return basis*d.level.as_dsp_float()*ctx['gain'],proof


def prepare_cache(ctx,basis,prepared,objective,seed):
    cache=[]
    for item in prepared:
        r=item['row'];a,b=r['start_frame'],r['stop_frame'];base=ctx['dry'][a:b];unit=basis[:,a:b]
        cache.append(dict(**item,base=base,base_z=objective.transform(base),basis=unit,basis_z=np.array([objective.transform(x) for x in unit]),seed=seed))
    return cache


def cached_scores(cache,gains,objective):
    rows=[]
    for item in cache:
        x=item['base'].copy();z=item['base_z'].copy()
        for gain,b,bz in zip(gains,item['basis'],item['basis_z']):x+=gain*b;z+=gain*bz
        r=item['row'];rows.append(dict(id=r['id'],note_id=r['note_id'],stratum=r['stratum'],seed=item['seed'],**objective.compare(x,z,item['target'])))
    return rows


def guarded(summary,baseline):
    harmonic=summary['harmonic_error'];old=baseline['harmonic_error']
    harmonic_ok=harmonic is None or old is None or harmonic<=old*1.1+.02
    low=summary['low_bite_max_power_ratio'];oldlow=baseline['low_bite_max_power_ratio']
    low_ok=low is None or oldlow is None or low<=max(2.,oldlow*1.05)
    return bool(harmonic_ok and low_ok)


def require_qualified(selection,baseline):
    if not selection['guard_passed'] or not guarded(selection['summary'],baseline):
        raise ValueError('No qualified contact candidate; preserve failed arm without promotion')


def fit(out):
    p=protocol(out);save(out/'fit-started.json',dict(protocol_sha256=digest(out/'protocol.json')))
    inj=get_injector(TextureStudyConfig());objective=inj.inject(TextureObjective);models={};all_fits={}
    for track in p['tracks']:
        family=track['family'];ctx=context(track,inj);prepared=targets(track,'fit',objective)
        baseline=aggregate(waveform_scores(ctx['tagged'],prepared,objective));models[family]={};all_fits[family]={}
        for law in TextureLaw:
            trials=[];best=None;requests=0;unique=0;native_calls=0
            for cell,(attack,decay,contrast) in enumerate(p['cells']):
                caches=[];proofs=[]
                for noise_seed in p['train_seeds']:
                    t=ContactTexture(law=law,band_gains=(.3,1.7,2.1),attack_seconds=attack,decay_seconds=decay,event_contrast=contrast,noise_seed=noise_seed)
                    basis,proof=native_basis(ctx,t,inj);native_calls+=len(proof)*2
                    caches.extend(prepare_cache(ctx,basis,prepared,objective,noise_seed));proofs.append(dict(seed=noise_seed,exact_native_contact_basis_strings=proof))
                memo={};trace=[]
                def loss(gains):
                    nonlocal requests,unique
                    requests+=1;key=tuple(gains)
                    if key not in memo:
                        rows=cached_scores(caches,key,objective);s=aggregate(rows);ok=guarded(s,baseline)
                        memo[key]=dict(summary=s,guard_passed=ok,score=s['loss'] if ok else 1e6+s['loss']);unique+=1
                    return memo[key]
                gains=(0.,0.,0.);state=loss(gains);initial=state
                for step in p['steps']:
                    for band in range(3):
                        for direction in (-1,1):
                            candidate=list(gains);candidate[band]=round(min(8,max(0,candidate[band]+direction*step)),6);candidate=tuple(candidate)
                            result=loss(candidate);accepted=result['score']<state['score']
                            trace.append(dict(gains=candidate,score=result['score'],loss=result['summary']['loss'],guard_passed=result['guard_passed'],accepted=accepted))
                            if accepted:gains,state=candidate,result
                candidate=TextureBowedModel.from_contact(ctx['seed'],ContactTexture(law=law,band_gains=gains,attack_seconds=attack,decay_seconds=decay,event_contrast=contrast,noise_seed=337))
                record=dict(cell=cell,model=candidate.payload(),initial=initial,selected=state,trace=trace,proofs=proofs,unique=len(memo))
                trials.append(record)
                if best is None or state['score']<best['selected']['score']:best=record
                print(family,law.value,'cell',cell,'loss',round(state['summary']['loss'],5),'gains',gains,'guard',state['guard_passed'],flush=True)
            if requests>p['max_objective_requests_per_arm']:raise ValueError('Objective budget exceeded')
            require_qualified(best['selected'],baseline)
            selected=TextureBowedModel.parse(canonical_json(best['model']));native_rows=[];parity=[]
            for noise_seed in p['train_seeds']:
                m=replace(selected,texture=replace(selected.texture,noise_seed=noise_seed));d=definition(m)
                wave=inj.inject(BowedInstrumentFactory).create(d).process(ctx['resolved'],{},ctx['frames']).outputs['out']*ctx['gain']
                basis,_=native_basis(ctx,m.texture,inj,False);cached=ctx['dry'].copy()
                for g,b in zip(m.texture.band_gains,basis):cached+=g*b
                error=float(np.max(np.abs(wave-cached)));np.testing.assert_allclose(wave,cached,rtol=0,atol=2e-14)
                native_rows.extend(waveform_scores(wave,prepared,objective,noise_seed));parity.append(dict(seed=noise_seed,max_waveform_error=error))
            replay=aggregate(native_rows)
            if abs(replay['loss']-best['selected']['summary']['loss'])>1e-9:raise ValueError('Cached objective differs from native replay')
            models[family][law.value]=selected.payload()
            report=dict(trials=trials,selected_cell=best['cell'],selected_training=best['selected'],native_training=replay,native_cache_parity=parity,
                        objective_requests=requests,unique_objective_calls=unique,native_contact_basis_oracle_calls=native_calls,seed_replicates=len(p['train_seeds']),baseline_training=baseline)
            all_fits[family][law.value]=report;save(out/(family+'-'+law.value+'-fit.json'),report)
        print(family,'all independent fits finished',flush=True)
    protocol(out);save(out/'frozen.json',dict(models=models,fits=all_fits,protocol_sha256=digest(out/'protocol.json')))
    save(out/'fit-complete.json',dict(frozen_sha256=digest(out/'frozen.json')))


def evaluate(out):
    import soundfile as sf
    p=protocol(out);frozen=read(out/'frozen.json')
    if digest(out/'frozen.json')!=read(out/'fit-complete.json')['frozen_sha256']:raise ValueError('Frozen selection changed')
    for arms in frozen['fits'].values():
        for result in arms.values():require_qualified(result['selected_training'],result['baseline_training'])
    save(out/'validation-opened.json',dict(frozen_sha256=digest(out/'frozen.json')))
    inj=get_injector(TextureStudyConfig());objective=inj.inject(TextureObjective);diagnostic=inj.inject(InstrumentTimbreAnalyzer)
    class Tiny(TextureBowedConfig):
        def get_block_options(self):return BlockOptions(137)
    summaries=[]
    for track in p['tracks']:
        family=track['family'];folder=out/family;folder.mkdir();ctx=context(track,inj)
        prepared=targets(track,'validation',objective) if track['qualification']['validation']['adequate'] else []
        fit_prepared=targets(track,'fit',objective);waves={'original':ctx['incumbent'],'tagged':ctx['tagged']};results={};details={}
        for arm,wave in waves.items():
            rows=waveform_scores(wave,prepared,objective) if prepared else []
            results[arm]=dict(validation=aggregate(rows) if rows else None,fit=aggregate(waveform_scores(wave,fit_prepared,objective)),seed=337)
            details[arm]=rows
        for law,payload in frozen['models'][family].items():
            selected=TextureBowedModel.parse(canonical_json(payload));seed_results=[]
            for noise_seed in p['evaluation_seeds']:
                m=replace(selected,texture=replace(selected.texture,noise_seed=noise_seed));d=definition(m)
                full=inj.inject(BowedInstrumentFactory).create(d).process(ctx['resolved'],{},ctx['frames']).outputs['out']
                if not np.isfinite(full).all() or np.max(np.abs(full[-240:]))>1e-8:raise ValueError('Invalid candidate output/tail')
                rows=waveform_scores(full*ctx['gain'],prepared,objective,noise_seed) if prepared else []
                seed_results.append(dict(seed=noise_seed,validation=aggregate(rows) if rows else None,raw_peak=float(np.max(np.abs(full))),tail_peak=float(np.max(np.abs(full[-240:])))))
                if noise_seed==337:
                    replay=studio_replay(d,ctx['notes'],ctx['frames'],Tiny,folder);np.testing.assert_array_equal(full,replay)
                    waves[law]=full*ctx['gain'];details[law]=rows
                    sf.write(folder/(law+'-full-prefix.wav'),full,24000,subtype='FLOAT')
            results[law]=dict(validation=seed_results[0]['validation'],seed_results=seed_results,block137_exact=True,
                training_selection=frozen['fits'][family][law]['selected_training'],no_validation_selection=True)
        for arm,wave in waves.items():
            per_window=[]
            for item in prepared:
                row=item['row'];x=wave[row['start_frame']:row['stop_frame']]
                per_window.append(dict(source=row,diagnostics=diagnostic.compare_steady(item['audio'],x,sample_rate=24000,fundamental_hz=row['hz'])))
            save(folder/(arm+'-diagnostics.json'),dict(objective_rows=details[arm],shared_diagnostics=per_window,
                qualification='Same bounded reference/predicted windows; whole-window spectral diagnostics, no inferred free decay or physical bow measurement.'))
        ref,rate=sf.read(track['reference']);ref_full=np.zeros(ctx['frames']);ref_full[track['start_frame']:track['stop_frame']]=ref
        listening={'reference':ref_full,**waves};active=np.zeros(ctx['frames'],dtype=bool)
        for n in ctx['notes']:active[n.start_frame:n.end_frame]=True
        target=float(np.sqrt(np.mean(ref_full[active]**2)));gains={arm:target/float(np.sqrt(np.mean(w[active]**2))) for arm,w in listening.items()}
        peak=max(float(np.max(np.abs(w*gains[arm]))) for arm,w in listening.items());headroom=min(1.,.9/peak)
        clips={}
        for arm,wave in listening.items():
            parts=[]
            for r in track['audition_ranges']:
                clip=wave[r['start_frame']:r['stop_frame']].copy()*gains[arm]*headroom
                edge=min(120,len(clip)//2);clip[:edge]*=np.linspace(0,1,edge);clip[-edge:]*=np.linspace(1,0,edge)
                parts.extend((clip,np.zeros(4800)))
            clips[arm]=np.concatenate(parts)
            sf.write(folder/(arm+'-validation.wav'),clips[arm],24000,subtype='PCM_24')
            sf.write(folder/(arm+'-phrase.wav'),wave[track['start_frame']:track['stop_frame']]*gains[arm]*headroom,24000,subtype='PCM_24')
        order=['reference','original',*[law.value for law in TextureLaw]]
        sf.write(folder/'validation-comparison.wav',np.concatenate([v for arm in order for v in (clips[arm],np.zeros(12000))]),24000,subtype='PCM_24')
        baseline=results['tagged']['validation']
        for law in (x.value for x in TextureLaw):
            val=results[law]['validation'];results[law]['validation_guard_passed']=guarded(val,baseline) if val is not None else None
        summary=dict(family=family,results=results,support=track['qualification'],listening_gains=gains,common_headroom=headroom,order=order,
                     audition_ranges=track['audition_ranges'],scope='Independent per-recording contact candidates. Retrospective conditional validation; no ranking-based promotion or hierarchy extraction.')
        save(folder/'report.json',summary);summaries.append(summary)
        print(family,'validation', {arm:round(r['validation']['loss'],5) if r['validation'] else None for arm,r in results.items()},flush=True)
    protocol(out)
    if digest(out/'frozen.json')!=read(out/'validation-opened.json')['frozen_sha256']:raise ValueError('Selection changed during validation')
    save(out/'report.json',dict(tracks=summaries,limits=p['limits'],ownership=p['ownership']))
    save(out/'complete.json',{str(path.relative_to(out)):digest(path) for path in sorted(out.rglob('*')) if path.is_file()})


def audit(out):
    protocol(out,False)
    if digest(out/'frozen.json')!=read(out/'fit-complete.json')['frozen_sha256']:raise ValueError('Frozen models changed')
    for name,h in read(out/'complete.json').items():
        if digest(out/name)!=h:raise ValueError('Completed artifact changed')
    print('Independent models, frozen controls/splits, source and completed artifacts verified.')


def summary(out):
    report=read(out/'report.json')
    for t in report['tracks']:
        print(t['family'],'validation support',t['support']['validation'])
        for arm,r in t['results'].items():
            print(arm,'validation',r['validation'],'guard',r.get('validation_guard_passed'))
            if 'seed_results' in r:print('seeds',[(s['seed'],s['validation']['loss'] if s['validation'] else None) for s in r['seed_results']])


def main(argv):
    try:_main(argv)
    except BaseException as error:
        if argv and argv[0] in ('fit','evaluate') and len(argv)>1:
            path=Path(argv[1])/(argv[0]+'-failed.json')
            if path.parent.is_dir() and not path.exists():save(path,dict(type=type(error).__name__,error=str(error)))
        raise

def _main(argv):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    for action in ('inventory','register'):
        p=sub.add_parser(action);p.add_argument('expression',type=Path);p.add_argument('bites',type=Path)
        if action=='register':p.add_argument('output',type=Path)
    for action in ('fit','evaluate','audit','summary'):sub.add_parser(action).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.action=='inventory':
        _,result=inventory(a.expression.resolve(),a.bites.resolve())
        for family,r in result.items():print(family,json.dumps(r['qualification']),flush=True)
    elif a.action=='register':register(a.expression.resolve(),a.bites.resolve(),a.output.resolve())
    elif a.action=='fit':fit(a.output.resolve())
    elif a.action=='evaluate':evaluate(a.output.resolve())
    elif a.action=='audit':audit(a.output.resolve())
    else:summary(a.output.resolve())
