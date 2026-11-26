"""Registered, two-path Cedar comparison against one pinned archtop pickup corpus."""
import argparse
from pathlib import Path
import json
import re
import sys
import platform
from hashlib import sha256
import urllib.parse
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.instrument_description import canonical_json
from submediant.physical_modeler import ModelingRequest,ModelingCorpus,CorpusEntry,PhysicalModeler,PhysicalModelerConfig
from submediant.guitar_candidate import CedarGuitarModel,GuitarPhysicsModel,TUNING
from submediant.guitar_modeling import CEDAR_PARAMETERS,PHYSICS_PARAMETERS
from submediant.instrument_candidate import InstrumentCandidate,CandidateConfig,CandidateFactory
from scripts.guitar_reference_sources import DATA,fetch_bytes,save_new
from scripts.auto_modeler import wav_file
from scripts.physical_modeler import build,audit,snapshot

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/cedar-two-path-v1'
SOURCE=DATA/'shiny'
SPLITS={'train':(40,45,51,57,63,69,75),'evaluation':(42,54,66),'reserved':(48,60,72)}


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:stream.write(json.dumps(value,indent=2,allow_nan=False)+'\n')


def metadata_rows():
    text=(SOURCE/'metadata/Programs/electric_one.sfz').read_text();group={};rows=[]
    for section in re.finditer(r'<(group|region)>(.*?)(?=<|\Z)',text,re.S):
        kind,body=section.groups()
        if kind=='group':
            group={k:int(v) for k,v in re.findall(r'\b(pitch_keycenter|key|lovel|hivel)=(\d+)',body)}
            if 'pitch_keycenter' not in group and 'key' in group:group['pitch_keycenter']=group['key']
        else:
            match=re.search(r'sample=([^\r\n]+)',body)
            if not match:continue
            name=match.group(1).strip().replace('\\','/')
            if 'pitch_keycenter' not in group:
                require(name.startswith('electric/c4_'),'Unexpected missing SFZ root key');group['pitch_keycenter']=60
            take=re.search(r'_vl3_rr([12])_2\.wav$',name)
            if take and 40<=group['pitch_keycenter']<=76:
                pitch=group['pitch_keycenter'];role=next(role for role,ps in SPLITS.items() if pitch in ps)
                rows.append(dict(path='Samples/'+name,pitch=pitch,take=int(take.group(1)),role=role,
                    velocity_layer=3,velocity_range=[group['lovel'],group['hivel']]))
    require(len(rows)==26 and len({r['path'] for r in rows})==26,'Unexpected selected SFZ inventory')
    return sorted(rows,key=lambda r:(r['pitch'],r['take']))


def register():
    require(not OUT.exists(),'Study already registered; preserve it')
    catalog=json.loads((SOURCE/'catalog.json').read_text());lookup={r['path']:r for r in catalog['files']}
    rows=[dict(row,**{k:lookup[row['path']][k] for k in ('bytes','git_blob')}) for row in metadata_rows()]
    priors={}
    for name,model,method in (('cedar',CedarGuitarModel.seed(),'cedar-grid-v1'),('scratch',GuitarPhysicsModel(),'guitar-physics-grid-v1')):
        priors[name]=ModelingRequest('cedar-study-'+name,'Independent '+name+' path for a common archtop pickup comparison',model,
            'Cedar is its exact authored recipe; scratch is an independent normalized magnetic velocity hypothesis. No measured specimen dimensions or string assignments.',method,'identity',40)
    protocol=dict(format='submediant.cedar-two-path-protocol',version=1,source=dict(repository=catalog['repository'],commit=catalog['commit'],
        catalog_sha256=sha256((SOURCE/'catalog.json').read_bytes()).hexdigest(),license='CC0-1.0 per pinned LICENSE; creator also declares free libraries CC0',
        documentation='https://shop.karoryfer.com/pages/free-shinyguitar',view='electric/pickup only; acoustic views not opened',
        identity='Unspecified archtop played by D. Smolken; hollow/archtop reference, not verified semi-hollow Cedar specimen'),
        files=rows,splits=SPLITS,layer='SFZ velocity layer3 (65–96), actual raw samples, no SFZ envelopes, pitch shifts, filters or effects',
        preprocessing='Bounded mono WAV44.1k PCM24; scipy resample_poly80/147 to24k, no normalization. Onset first sample >=1% early100ms peak; first900ms retained. Require >=900ms after onset, unclipped non-silent.',
        pitch_gate='50–300ms Hann FFT32768, peak within +/-50cents of metadata MIDI with log-parabolic refinement; independent autocorrelation first local peak >=90% maximum with correlation>=.6 over60–1000Hz, within50cents MIDI; no candidate retuning',
        assignment='Highest open standard-tuned string <= pitch, up to24frets; explicitly hypothetical. Shared voicings; Cedar pressure at open/fretted positions retained.',
        objective='Existing 900ms five-window11 absolute+11 relative band shares, seven temporal energy shares. No highpass; scale-invariant loss; RMS and pitch error separate.',
        methods=dict(cedar=CEDAR_PARAMETERS,scratch=PHYSICS_PARAMETERS),
        search='Actual quantized/native rendering; greedy bounded coordinates in fixed order, both signs, normalized steps .25,.1,.04,.015,.005. Same cap160 candidate evaluations per path, prior plus actual render counts reported. Strict training-loss improvements only; no global-optimum claim.',
        evaluation='Whole pitch groups disjoint, including both takes. Freeze both candidates before opening evaluation audio. No evaluation retuning/reselection. Remaining three pitch groups and all other layers/takes/instruments remain reserved.',
        acceptance='Compare unchanged Cedar, fitted Cedar, scratch prior and fitted scratch. Report all per-note/aggregate losses,11bands,brightness/decay unavailable reasons, same-gain audio and one training-derived gain per candidate for separate level-matched audio. No automatic replacement.',
        unknowns=['actual string/fret','scale length, tension, gauge, density','pickup position/aperture/construction','recording EQ/compression/gain history','precise archtop model/body geometry','velocity mapping to physical pluck strength'],
        registered_before_audio=True,environment=dict(python=platform.python_version(),numpy=np.__version__))
    OUT.mkdir(parents=True,exist_ok=False);write(OUT/'protocol.json',protocol)
    for name,request in priors.items():write(OUT/f'{name}-request.json',request.payload())
    print(OUT/'protocol.json',flush=True)


def protocol():return json.loads((OUT/'protocol.json').read_text())


def fetch(role):
    p=protocol()
    if role=='evaluation':verify_selection()
    rows=[r for r in p['files'] if r['role']==role]
    for row in rows:
        path=SOURCE/'audio'/row['path']
        if path.exists():raw=path.read_bytes()
        else:
            url=f'https://raw.githubusercontent.com/{p["source"]["repository"]}/{p["source"]["commit"]}/'+urllib.parse.quote(row['path'])
            raw=fetch_bytes(url,8000000);save_new(path,raw)
        require(len(raw)==row['bytes'],'Source size mismatch')
        import hashlib
        require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob'],'Source Git content mismatch')
        print(role,row['pitch'],row['take'],len(raw),flush=True)


def decode(row,source_root=SOURCE):
    import soundfile as sf
    from scipy.signal import resample_poly,correlate,find_peaks
    path=source_root/'audio'/row['path'];require(path.stat().st_size<=8000000,'Source byte budget')
    with sf.SoundFile(path) as source:
        require(source.channels==1 and source.samplerate==44100 and source.subtype=='PCM_24' and 0<source.frames<=44100*30,'Unexpected source header')
        samples=source.read(dtype='float64')
    require(np.isfinite(samples).all() and np.max(abs(samples))<1,'Clipped/nonfinite source')
    samples=resample_poly(samples,80,147);peak=float(abs(samples[:2400]).max());require(peak>1e-5,'Missing early attack')
    onset=int(np.flatnonzero(abs(samples[:2400])>=peak*.01)[0]);samples=samples[onset:]
    require(len(samples)>=21600,'Source observation too short')
    segment=samples[1200:7200];segment=segment-segment.mean();nominal=440*2**((row['pitch']-69)/12)
    power=abs(np.fft.rfft(segment*np.hanning(len(segment)),32768))**2;hz=np.fft.rfftfreq(32768,1/24000)
    candidates=np.flatnonzero((hz>=nominal*2**(-50/1200))&(hz<=nominal*2**(50/1200)))
    index=int(candidates[np.argmax(power[candidates])]);a,b,c=np.log(np.maximum(power[index-1:index+2],1e-30));delta=.5*(a-c)/(a-2*b+c)
    f0=float((index+delta)*24000/32768)
    corr=correlate(segment,segment,mode='full',method='fft')[len(segment)-1:];sums=np.r_[0,np.cumsum(segment*segment)];lags=np.arange(24,401)
    norm=corr[lags]/np.sqrt(sums[len(segment)-lags]*(sums[-1]-sums[lags]));peaks,_=find_peaks(norm)
    require(len(peaks)>0 and max(norm[peaks])>=.6,'Ambiguous independent pitch')
    j=int(peaks[norm[peaks]>=.9*max(norm[peaks])][0]);a,b,c=norm[j-1:j+2];lag=float(lags[j]+.5*(a-c)/(a-2*b+c));independent=24000/lag
    require(abs(1200*np.log2(f0/nominal))<=50 and abs(1200*np.log2(independent/nominal))<=50,'Reference pitch gate failed')
    return samples[:21600],dict(onset_frame=onset,post_onset_frames=len(samples),fundamental_hz=f0,independent_hz=independent,
        cents=float(1200*np.log2(f0/nominal)),raw_peak=peak,raw_sha256=sha256(path.read_bytes()).hexdigest())


def prepare(role):
    p=protocol();target=OUT/(role+'-corpus')
    require(not target.exists(),'Corpus already prepared; preserve it')
    if role=='evaluation':verify_selection()
    target.mkdir();rows=[];entries=[]
    for row in p['files']:
        if row['role']!=role:continue
        try:
            samples,metadata=decode(row);path=target/f'note-{row["pitch"]}-take-{row["take"]}.wav';wav_file(path,samples,4)
            index=max(i for i,opening in enumerate(TUNING,1) if opening<=row['pitch'])
            entries.append(CorpusEntry(path.stem,path.name,sha256(path.read_bytes()).hexdigest(),row['pitch'],f'string-{index}',metadata['fundamental_hz'],role,
                p['source']['repository']+' @ '+p['source']['commit']+' / '+row['path'],p['source']['license'],p['preprocessing'],
                'Prospectively assigned '+role+' pitch group; no prior audio inspection in this study'))
            rows.append(dict(row,**metadata,status='accepted'));print(role,row['pitch'],row['take'],'accepted',flush=True)
        except Exception as exc:rows.append(dict(row,status='rejected',error=str(exc)));print(row['path'],str(exc),flush=True)
    write(target/'inventory.json',rows)
    require(len(entries)==len(rows),'Corpus qualification failures; no silent replacement')
    corpus=ModelingCorpus(tuple(entries));write(target/'corpus.json',corpus.payload());print(target/'corpus.json')


def fit(path):build(OUT/f'{path}-request.json',OUT/f'{path}-fit',OUT/'train-corpus/corpus.json')


def models():
    result={}
    service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
    for path in ('cedar','scratch'):
        request=ModelingRequest.parse((OUT/f'{path}-request.json').read_text())
        prior,_=service.run(ModelingRequest(request.id+'-prior',request.description,request.hypothesis,request.physical_evidence,'none','identity',40))
        result[path+'-prior']=prior
        result[path+'-fit']=InstrumentCandidate.parse((OUT/f'{path}-fit/candidate.json').read_text())
    return result


def freeze():
    for path in ('cedar','scratch'):audit(OUT/f'{path}-fit')
    # Freeze ONE gain per candidate, derived exclusively from training RMS.
    gains={}
    for path in ('cedar','scratch'):
        report=json.loads((OUT/f'{path}-fit/analysis.json').read_text())
        for suffix,key in (('prior','baseline'),('fit','candidate')):
            gains[path+'-'+suffix]=float(10**(-np.median([r[key]['rms_error_db'] for r in report['comparisons']])/20))
    write(OUT/'selection.json',dict(policy='Both independently training-selected candidates frozen; no winner chosen on evaluation.',
        protocol_sha256=sha256((OUT/'protocol.json').read_bytes()).hexdigest(),training_level_gains=gains,
        paths={path:dict(candidate_sha256=sha256((OUT/f'{path}-fit/candidate.json').read_bytes()).hexdigest(),
            complete_sha256=sha256((OUT/f'{path}-fit/complete.json').read_bytes()).hexdigest()) for path in ('cedar','scratch')}))
    print(OUT/'selection.json')


def verify_selection():
    selected=json.loads((OUT/'selection.json').read_text())
    require(selected['protocol_sha256']==sha256((OUT/'protocol.json').read_bytes()).hexdigest(),'Protocol changed after freeze')
    for name,row in selected['paths'].items():
        audit(OUT/f'{name}-fit')
        for file in ('candidate','complete'):
            require(row[file+'_sha256']==sha256((OUT/f'{name}-fit/{file}.json').read_bytes()).hexdigest(),'Frozen selection changed')
    return selected


def evaluate():
    selected=verify_selection();service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
    candidates=models();root=OUT/'evaluation-corpus';corpus=ModelingCorpus.parse((root/'corpus.json').read_text());rows=[]
    for entry in corpus.entries:
        require(entry.role=='evaluation','Unexpected evaluation role')
        samples=service.reader.read(entry,root,21600)
        comparisons={}
        for name,candidate in candidates.items():
            service.guitars.validate_entry(candidate.model,entry)
            comparisons[name]=service.guitars.measure(candidate.model,entry,samples)
        rows.append(dict(entry=entry.__dict__,comparisons=comparisons))
        print('evaluated',entry.id,flush=True)
    summary={name:dict(mean_loss=float(np.mean([r['comparisons'][name]['loss'] for r in rows])),
        mean_rms_error_db=float(np.mean([r['comparisons'][name]['rms_error_db'] for r in rows]))) for name in candidates}
    write(OUT/'evaluation.json',dict(selection=selected,summary=summary,comparisons=rows,
        evaluation_code_sha256={name:sha256(raw).hexdigest() for name,raw in snapshot().items()},
        limitation='Six clips from three unseen pitches of the same specimen/chain, not independent-instrument validation. No evaluation selection or retuning.'))
    print(json.dumps(summary,indent=2))


def audition():
    from submediant.performance_model import Note
    selected=verify_selection();candidates=models();service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
    root=OUT/'evaluation-corpus';corpus=ModelingCorpus.parse((root/'corpus.json').read_text())
    tracks={'reference':np.concatenate([np.r_[service.reader.read(e,root,21600),np.zeros(7200)] for e in corpus.entries])}
    for name,candidate in candidates.items():
        tracks[name]=np.concatenate([np.r_[service.guitars.factory.render_note(candidate.model,e.pitch,e.voice),np.zeros(7200)] for e in corpus.entries])
    # A common attenuation preserves all within-set level differences without clipping.
    target=OUT/'auditions';require(not target.exists(),'Auditions already exist');target.mkdir()
    manifest={}
    for mode in ('fixed-gain','training-level-matched'):
        values={name:signal*(selected['training_level_gains'].get(name,1) if mode=='training-level-matched' else 1) for name,signal in tracks.items()}
        attenuation=min(1,.95/max(float(abs(v).max()) for v in values.values()))
        for name,signal in values.items():wav_file(target/f'{mode}-{name}.wav',signal*attenuation,4)
        manifest[mode]=dict(common_attenuation=attenuation,peaks={n:float(abs(v*attenuation).max()) for n,v in values.items()})
    # Original 12-second phrase: four six-string arpeggios, four alternating strums,
    # then a single-note line. Explicit pitches, timing, velocity, no randomization.
    notes=[];chords=((40,47,52,56,59,64),(45,52,57,60,64,69),(43,47,50,55,59,67),(40,47,52,56,59,64))
    for bar,chord in enumerate(chords):
        for i,pitch in enumerate(chord):notes.append(Note(f'pick-{bar}-{i}',bar*36000+i*3600,6000,pitch,.65,f'string-{i+1}'))
    for beat,chord in enumerate(chords):
        order=range(6) if beat%2==0 else range(5,-1,-1)
        for j,i in enumerate(order):notes.append(Note(f'strum-{beat}-{i}',144000+beat*18000+j*240,12000,chord[i],.55,f'string-{i+1}'))
    for i,pitch in enumerate((64,67,69,71,69,67,64,64)):
        notes.append(Note(f'solo-{i}',216000+i*9000,6000,pitch,.7,'string-6'))
    performance={name:service.factory.create_audio_component(candidate).process(tuple(notes),{},300000).outputs['out']*selected['training_level_gains'][name] for name,candidate in candidates.items()}
    attenuation=min(1,.95/max(float(abs(v).max()) for v in performance.values()))
    for name,signal in performance.items():wav_file(target/f'phrase-{name}.wav',signal*attenuation,4)
    manifest['phrase']=dict(notes=[n.__dict__ for n in notes],common_attenuation=attenuation,
        qualification='Original identical authored phrase, training-derived gains; no recorded performance target or expressive-technique validation.')
    write(target/'manifest.json',manifest);print(target)


def phrase(output):
    """Thirty-second performance: picking, directional rhythm, then melodic answer."""
    from submediant.performance_model import Note
    selected=verify_selection();candidates=models()
    factory=get_injector(CandidateConfig()).inject(CandidateFactory)
    require(not output.exists(),'Phrase output already exists; preserve it')
    beat=15000;bar=4*beat;notes=[];strokes=[]
    chords=((40,47,52,56,59,64),(45,52,57,60,64,69),(43,47,50,55,59,67),(40,47,52,56,59,64))
    # Four bars of eighth-note finger picking, including a descending answer.
    for measure,chord in enumerate(chords):
        for step,string in enumerate((0,2,3,4,5,4,3,2)):
            notes.append(Note(f'pick-{measure}-{step}',measure*bar+step*beat//2,
                6000,chord[string],.66 if step in (0,4) else .53,f'string-{string+1}'))
    # D - D U - U D U: bass-to-treble downstrokes and lighter treble-to-bass
    # upstrokes across the upper four strings. Explicit order, no random timing.
    pattern=((0,'down'),(1,'down'),(1.5,'up'),(2.5,'up'),(3,'down'),(3.5,'up'))
    for measure,chord in enumerate(chords):
        for stroke,(offset,direction) in enumerate(pattern):
            start=(measure+4)*bar+int(offset*beat)
            strings=tuple(range(6)) if direction=='down' else (5,4,3,2)
            velocity=(.76 if offset==0 else .65) if direction=='down' else .49
            strokes.append(dict(start_frame=start,direction=direction,strings=[i+1 for i in strings]))
            for sweep,string in enumerate(strings):
                notes.append(Note(f'strum-{measure}-{stroke}-{string}',start+sweep*180,
                    5400,chord[string],velocity,f'string-{string+1}'))
    # Four-bar melody with bass punctuation; final chord rings into the full tail.
    melody=((64,67,69,71,69,67,64,67),(69,72,71,69,67,64,67,69),
        (67,71,74,71,69,67,64,67),(68,71,69,68))
    for measure,pitches in enumerate(melody):
        start=(measure+8)*bar
        notes.append(Note(f'bass-{measure}',start,18000,chords[measure][0],.55,'string-1'))
        for step,pitch in enumerate(pitches):
            notes.append(Note(f'solo-{measure}-{step}',start+step*beat//2,6000,pitch,.68 if step%2==0 else .58,'string-6'))
    for i,pitch in enumerate(chords[0]):
        notes.append(Note(f'final-{i}',11*bar+2*beat+i*240,26000,pitch,.63,f'string-{i+1}'))
    frames=12*bar+12000
    signals={name:factory.create_audio_component(candidate).process(tuple(notes),{},frames).outputs['out']*
        selected['training_level_gains'][name] for name,candidate in candidates.items() if name.endswith('-fit')}
    attenuation=min(1,.95/max(float(abs(v).max()) for v in signals.values()))
    output.mkdir(parents=True)
    for name,signal in signals.items():wav_file(output/f'{name}.wav',signal*attenuation,4)
    write(output/'manifest.json',dict(bpm=96,frames=frames,duration_seconds=frames/24000,
        sections=[dict(start_seconds=0,label='finger picking'),dict(start_seconds=10,label='down/down-up/up-down-up strumming'),
            dict(start_seconds=20,label='melodic answer and final chord')],strokes=strokes,notes=[n.__dict__ for n in notes],
        common_attenuation=attenuation,training_level_gains=selected['training_level_gains'],
        candidate_identities={name:c.identity for name,c in candidates.items() if name in signals},
        peaks={name:float(abs(v*attenuation).max()) for name,v in signals.items()},
        qualification='Identical authored performance, frozen fitted models and training-only gains; no refitting or reference-performance matching.'))
    print(output)


def handling(output):
    from submediant.string_handling import StringHandlingProfile,StringHandlingRenderer
    from submediant.performance_model import Note
    from collections import Counter
    selected=verify_selection();require(not output.exists(),'Handling experiment exists; preserve it')
    dry=InstrumentCandidate.parse((OUT/'scratch-fit/candidate.json').read_text())
    base=ModelingRequest('guitar-handling','Frozen fitted guitar with authored handling extension',dry.model,
        'Inherited fitted normalized string/pickup. New surface/handling priors are authored, not inferred from the corpus.','none','identity',40)
    request=base.derive({'hypothesis':{'profile':{'handling':StringHandlingProfile.electric_prior().payload()}}})
    output.mkdir(parents=True);write(output/'base-request.json',base.payload());write(output/'request.json',request.payload())
    build(output/'request.json',output/'model')
    wet=InstrumentCandidate.parse((output/'model/candidate.json').read_text())
    performance=json.loads((OUT/'extended-phrase/manifest.json').read_text());notes=tuple(Note(**n) for n in performance['notes']);frames=performance['frames']
    service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
    signals={name:service.factory.create_audio_component(candidate).process(notes,{},frames).outputs['out'] for name,candidate in (('dry',dry),('handling',wet))}
    signals['isolated-handling']=signals['handling']-signals['dry']
    gain=selected['training_level_gains']['scratch-fit']*performance['common_attenuation']
    require(max(float(abs(s*gain).max()) for s in signals.values())<1,'Handling audition clips at frozen listening gain')
    for name,signal in signals.items():wav_file(output/f'{name}.wav',signal*gain,4)
    renderer=service.factory.guitars.handling;events=renderer.plan(wet.model.handling,notes,TUNING,wet.model.output_scale)
    first=next(e for e in events if e.kind=='movement');start=first.start
    diagnostics=service.timbre.compare(signals['dry'][start:start+21600],signals['handling'][start:start+21600],sample_rate=24000,
        fundamental_hz=440*2**((first.pitch-69)/12),partial_ratios=tuple(range(1,13)),
        anchor_source='First inferred movement in polyphonic phrase; nominal incoming-note anchor, descriptive only, no recorded target')
    write(output/'diagnostics.json',diagnostics)
    write(output/'manifest.json',dict(dry_candidate_identity=dry.identity,handling_candidate_identity=wet.identity,
        phrase_sha256=sha256((OUT/'extended-phrase/manifest.json').read_bytes()).hexdigest(),frames=frames,listening_gain=gain,
        profile=wet.model.handling.payload(),events=[e.__dict__ for e in events],
        event_counts=dict(Counter(e.kind for e in events)),
        per_string={v:dict(Counter(e.kind for e in events if e.voice==v)) for v in (f'string-{i}' for i in range(1,7))},
        peaks={name:float(abs(s*gain).max()) for name,s in signals.items()},
        qualification='Authored effective pickup-domain contact and movement observations, not fitted friction or measured noise. Same frozen gain; isolated layer is not boosted. No sympathetic coupling, bass integration or airborne microphone model.'))
    print(output)


def report():
    verify_selection();evaluation=json.loads((OUT/'evaluation.json').read_text());names=tuple(evaluation['summary'])
    details={};lines=['Cedar two-path recording experiment','',
        'Source: Shinyguitar CC0 electric/pickup raw samples, pinned in protocol.json.',
        '14 training clips / seven pitches; six evaluation clips / three unseen pitches.',
        'Six registered reserved clips and other instruments remain unopened.',
        'Loss is the registered spectral/temporal feature error, not a perceptual percentage.',
        'Neither candidate changes the packaged Cedar or is promoted into equipment.', '']
    for name in names:
        path,suffix=name.split('-');fit=json.loads((OUT/f'{path}-fit/analysis.json').read_text())
        key='baseline' if suffix=='prior' else 'candidate'
        training=float(np.mean([r[key]['loss'] for r in fit['comparisons']]))
        per_note=[];brightness=[];available=0;unavailable=0
        for row in evaluation['comparisons']:
            measurement=row['comparisons'][name];diagnostic=measurement['timbre']
            per_note.append(dict(id=row['entry']['id'],pitch=row['entry']['pitch'],loss=measurement['loss'],rms_error_db=measurement['rms_error_db']))
            brightness.append([diagnostic['predicted']['brightness'][i]['centroidOverF0']-diagnostic['reference']['brightness'][i]['centroidOverF0'] for i in range(2)])
            for a,b in zip(diagnostic['reference']['partials'],diagnostic['predicted']['partials']):
                if a.get('decay',{}).get('status')=='ok' and b.get('decay',{}).get('status')=='ok':available+=1
                else:unavailable+=1
        details[name]=dict(train_mean_loss=training,**evaluation['summary'][name],per_note=per_note,
            mean_brightness_error_in_f0=np.mean(brightness,axis=0).tolist(),paired_decay_available=available,paired_decay_unavailable=unavailable)
        lines.extend([name+':',f'  Training loss: {training:.8f}; evaluation loss: {details[name]["mean_loss"]:.8f}',
            f'  Evaluation native RMS error: {details[name]["mean_rms_error_db"]:+.2f} dB',
            f'  Early/late centroid errors (multiples of f0): {details[name]["mean_brightness_error_in_f0"]}',
            f'  Paired partial-band decays available: {available}/72; unavailable: {unavailable}',
            *[f'  {r["id"]}: loss {r["loss"]:.8f}, RMS {r["rms_error_db"]:+.2f} dB' for r in per_note],''])
    for path in ('cedar','scratch'):
        fit=json.loads((OUT/f'{path}-fit/analysis.json').read_text())
        fitting=next(v for v in fit.values() if isinstance(v,dict) and 'actual_candidate_evaluations' in v)
        lines.extend([path+' fitting:',json.dumps({k:v for k,v in fitting.items() if k!='trials'},indent=2),''])
    lines.extend(['Interpretation: same-specimen pitch generalization only; six evaluation recordings are three pitch groups, not six independent instruments.',
        'The independent model approximates normalized string velocity and pickup observation; it does not identify semi-hollow body resonances, cedar wood, hardware dimensions or recording EQ.',
        'Source pitch/fret assignments are hypotheses. No dynamics, bends, slides or recorded strummed performances were fitted.',
        'The 900 ms observations cannot validate full decay tails. Unresolved/poor-decay fits are retained as unavailable, not converted to T60.',
        'Scratch output scale remains fixed and substantially quieter. Training-level-matched files use one frozen gain per model; fixed-gain files retain actual relative level.',
        'Next useful external validation: untouched Black and Green hollowbody guitar pickup corpus; first declare its chain and splits. No retuning on this evaluation set.',
        'Detailed diagnostics: evaluation.json and each fit/analysis.json. Listening files: auditions/.'])
    write(OUT/'summary.json',details)
    with (OUT/'summary.txt').open('x') as stream:stream.write('\n'.join(lines)+'\n')
    print(OUT/'summary.txt')


def diagnostics():
    selected=verify_selection();evaluation=json.loads((OUT/'evaluation.json').read_text());result={}
    for name,gain in selected['training_level_gains'].items():
        rows=[]
        for row in evaluation['comparisons']:
            m=row['comparisons'][name];a=m['timbre']['reference'];b=m['timbre']['predicted']
            rows.append(dict(id=row['entry']['id'],pitch=row['entry']['pitch'],
                attack_peak_delta_ms=1000*(b['attack']['peakCenterSeconds']-a['attack']['peakCenterSeconds']),
                early_late_centroid_delta_f0=[y['centroidOverF0']-x['centroidOverF0'] for x,y in zip(a['brightness'],b['brightness'])],
                level_matched_rms_error_db=m['rms_error_db']+20*np.log10(gain),
                nominal_minus_reference_cents=m['nominal_minus_reference_cents'],
                decays=[dict(ratio=x['ratio'],reference=x.get('decay',{}),predicted=y.get('decay',{}),
                    reference_band_status=x.get('status'),predicted_band_status=y.get('status')) for x,y in zip(a['partials'],b['partials'])]))
        result[name]=dict(training_gain=gain,training_gain_db=float(20*np.log10(gain)),
            mean_level_matched_rms_error_db=float(np.mean([r['level_matched_rms_error_db'] for r in rows])),rows=rows)
    write(OUT/'diagnostics.json',dict(models=result,
        pitch_qualification='Nominal equal-tempered anchor minus measured reference, not detected synthetic f0. Native Cedar retains pressure and subharmonics; pitch perception is not established by this metric.',
        velocity_normalization='Each note divides every modal velocity by that note fundamental angular frequency. Higher-mode velocity weighting remains. This is pitch-dependent normalized output, not physically calibrated volts.',
        electrical='Finite 128-tap unnormalized one-pole response, DC gain 1-alpha^128. At maximum tau500us omitted mass is exp(-128/12)=0.00002331; fitted14.9us omission is negligible.',
        qualification='Report-only frozen evaluation diagnostics. No tuning, gain reselection, or replacement.'))
    print(json.dumps({name:{k:v for k,v in value.items() if k!='rows'} for name,value in result.items()},indent=2))


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('register')
    for action in ('fetch','prepare'):
        q=sub.add_parser(action);q.add_argument('role',choices=('train','evaluation'))
    q=sub.add_parser('fit');q.add_argument('path',choices=('cedar','scratch'))
    for action in ('freeze','evaluate','audition','report','diagnostics'):sub.add_parser(action)
    for action in ('phrase','handling'):
        q=sub.add_parser(action);q.add_argument('output',type=Path)
    args=parser.parse_args(argv)
    if args.action=='register':register()
    elif args.action=='fetch':fetch(args.role)
    elif args.action=='prepare':prepare(args.role)
    elif args.action=='fit':fit(args.path)
    elif args.action=='freeze':freeze()
    elif args.action=='evaluate':evaluate()
    elif args.action=='audition':audition()
    elif args.action=='report':report()
    elif args.action=='phrase':phrase(args.output)
    elif args.action=='handling':handling(args.output)
    else:diagnostics()
