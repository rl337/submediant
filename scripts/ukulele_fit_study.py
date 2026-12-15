"""Reproducible reference acquisition and prospective ukulele calibration."""
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import urllib.request
import zipfile
import shutil
import platform
import sys
from dataclasses import asdict,replace

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'.env/data/ukulele-freepats-v1'
OUTPUT=ROOT/'build/ukulele-fit-v1'
REPO='https://api.github.com/repos/freepats/ukulele1'
SPLITS={'train':(60,64,67,71,75,79),'validation':(62,69,77),'test':(66,73,81)}
NAMES={60:'C4',62:'D4',64:'E4',66:'F#4',67:'G4',69:'A4',71:'B4',73:'C#5',75:'D#5',77:'F5',79:'G5',81:'A5'}


def download(url,limit):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Submediant-reference-study/1'}),timeout=60) as response:
        value=response.read(limit+1)
    if len(value)>limit:raise ValueError('Reference download exceeds byte budget')
    return value


def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def fetch():
    if (DATA/'manifest.json').exists():
        verify_source()
        print((DATA/'manifest.json').read_text());return
    commit=json.loads(download(REPO+'/commits/main',2000000))['sha']
    if not re.fullmatch('[0-9a-f]{40}',commit):raise ValueError('Invalid source commit')
    url=f'https://codeload.github.com/freepats/ukulele1/zip/{commit}'
    raw=download(url,12000000);records=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries=archive.infolist()
        if len(entries)>64 or sum(e.file_size for e in entries)>24000000:raise ValueError('Reference archive budget exceeded')
        for entry in entries:
            if entry.is_dir():continue
            parts=Path(entry.filename).parts[1:]
            if len(parts)>2 or not parts or any(p in ('.','..') or not re.fullmatch(r'[A-Za-z0-9 _().+#-]+',p) for p in parts):raise ValueError('Unexpected archive path: '+entry.filename)
            if entry.file_size>4000000:raise ValueError('Reference member too large')
            content=archive.read(entry);path=DATA.joinpath(*parts)
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
            records.append(dict(path='/'.join(parts),bytes=len(content),sha256=sha256(content).hexdigest()))
    manifest=dict(repository='https://github.com/freepats/ukulele1',commit=commit,archiveUrl=url,
        archiveSha256=sha256(raw).hexdigest(),files=records,audioDecoded=False,
        publishedLicense='CC0-1.0; see archived LICENSE.txt and README.txt')
    write_json(DATA/'manifest.json',manifest);print(json.dumps(manifest,indent=2))


def verify_source():
    manifest=json.loads((DATA/'manifest.json').read_text())
    for row in manifest['files']:
        path=DATA/row['path']
        if not path.resolve().is_relative_to(DATA.resolve()) or path.stat().st_size!=row['bytes'] or sha256(path.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('Reference manifest mismatch: '+row['path'])
    return manifest


PERFORMANCE_FILES=('song.json','binding.json','warm.equipment.json')


def performance_inputs(directory):
    """Supported closure: inline performance, binding and equipment JSON only."""
    from submediant import MusicalSong,PerformanceBinding,EquipmentStudioDefinition
    if directory is None:raise ValueError('Supply --score-project with song.json, binding.json and warm.equipment.json')
    directory=Path(directory)
    if directory.is_symlink():raise ValueError('Linked score directories are unsupported')
    files={}
    for name in PERFORMANCE_FILES:
        path=directory/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size>2_000_000:raise ValueError('Invalid bounded score input: '+name)
        files[name]=path.read_bytes()
    MusicalSong.from_dict(json.loads(files['song.json']))
    PerformanceBinding.from_dict(json.loads(files['binding.json']))
    EquipmentStudioDefinition.from_dict(json.loads(files['warm.equipment.json']))
    return files


def performance_source(protocol,override=None):
    """Use frozen closure by default; verify explicit overrides using raw hashes."""
    declared=protocol.get('performanceSnapshot')
    if 'performanceSnapshot' in protocol:
        if not isinstance(declared,dict) or set(declared)!=set(PERFORMANCE_FILES) or any(not isinstance(v,str) or len(v)!=64 or any(c not in '0123456789abcdef' for c in v) for v in declared.values()):raise ValueError('Invalid frozen performance inventory')
        directory=Path(override) if override is not None else OUTPUT/'baseline/production-source'
        files=performance_inputs(directory)
        if any(sha256(files[name]).hexdigest()!=declared[name] for name in PERFORMANCE_FILES):raise ValueError('Performance input differs from frozen score closure')
        return directory
    # Historical registrations pinned only the score; other explicitly supplied
    # inputs are validated, not presented as independently frozen historical data.
    files=performance_inputs(override)
    expected=protocol.get('snapshot',{}).get('examples/performance/lanterns-ukulele/song.json')
    if expected is None or sha256(files['song.json']).hexdigest()!=expected:raise ValueError('Performance score differs from historical raw-file pin')
    return Path(override)


def register(score_project=None,baseline_wav=None):
    """Freeze the experiment and archive baseline before any sample decoding."""
    from submediant.ukulele_profile import load_ukulele_profile
    import tempfile,wave,os
    if OUTPUT.exists() or OUTPUT.is_symlink():raise ValueError('Choose a fresh registration output; do not overwrite')
    inputs=performance_inputs(score_project)
    if baseline_wav is None:raise ValueError('Supply --baseline-wav; pairing is recorded, not inferred')
    source=Path(baseline_wav)
    if source.is_symlink() or not source.is_file() or source.stat().st_size>128_000_000:raise ValueError('Invalid bounded baseline WAV')
    for candidate in [source,*(Path(score_project)/name for name in PERFORMANCE_FILES)]:
        if candidate.resolve().is_relative_to(OUTPUT.resolve()):raise ValueError('Registration output aliases an input')
    with wave.open(str(source),'rb') as audio:
        if (audio.getnchannels(),audio.getframerate(),audio.getsampwidth())!=(1,24000,2) or audio.getnframes()<=0:raise ValueError('Baseline must be nonempty mono PCM16 at 24 kHz')
    expected_wav=sha256(source.read_bytes()).hexdigest()
    manifest=verify_source()
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.ukulele-registration-',dir=OUTPUT.parent))
    write_json(stage/'.registration-pending.json',dict(schema='submediant.ukulele-registration-attempt/1',state='preparing incomplete snapshot; inspect before cleanup',files={},output=str(OUTPUT)))
    baseline=stage/'baseline';baseline.mkdir()
    paths=('src/submediant/ukulele_dsp.py','src/submediant/ukulele_profile.py','src/submediant/ukulele_equipment.py',
           'src/submediant/data/ukulele/effective-v1.json',
           'src/submediant/ukulele_calibration.py','scripts/ukulele_fit_study.py')
    files={}
    for name in paths:
        raw=(ROOT/name).read_bytes();dest=baseline/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        files[name]=sha256(raw).hexdigest()
    for name,raw in inputs.items():
        dest=baseline/'production-source'/name;dest.parent.mkdir(exist_ok=True);dest.write_bytes(raw)
        files['production-source/'+name]=sha256(raw).hexdigest()
    shutil.copyfile(source,baseline/'lanterns.wav')
    staged_inputs=performance_inputs(baseline/'production-source')
    if staged_inputs!=inputs or sha256((baseline/'lanterns.wav').read_bytes()).hexdigest()!=expected_wav or performance_inputs(score_project)!=inputs:raise ValueError('Registration inputs changed while snapshotting')
    write_json(stage/'protocol.json',dict(version=1,performanceSnapshot={name:sha256(raw).hexdigest() for name,raw in staged_inputs.items()},baselineProvenance='Caller-supplied score/WAV pairing; rendering correspondence is not independently established by registration.',source=manifest,splits=SPLITS,excluded=['C6 outside native fret range','body-tap','chuck'],
        baselineProfile=asdict(load_ukulele_profile()),baselineWavSha256=expected_wav,snapshot=files,
        decoding='Mono FLAC at 48000 Hz, <=8 seconds and <=4 MB; resample_poly down 2; no SFZ retuning or envelope',
        onset='First sample >=1% of peak in first100ms; require peak>1e-5; onset<=100ms; no candidate-specific shifting',
        fundamental='Prior-conditioned Hann FFT32768 anchor on50–300ms, within50cents MIDI, log-parabolic refinement. Independent autocorrelation pitch gate on same interval: first peak>=90% highest normalized peak over100–2000Hz, correlation>=.6, parabolic lag refinement, within50cents MIDI.',
        observation='Approximate causal Butterworth order6 highpass190Hz at24k on synth analysis ONLY. Source filter phase unknown; this is not exact deconvolution.',
        phaseSensitivity='Evaluate every frozen candidate without refitting under same highpass magnitude with zero phase, FFT padded4096 samples on both sides, cropped to original interval. No reselection.',
        interval='First900ms after onset; require>=25200frames postonset to exclude published final3600frame fade, assuming it ends at file end; later decay unvalidated',
        features='Five windows0–40,40–150,150–300,300–600,600–900ms:11 absolute +11 relative bands(.5..12 f0) using85.3ms centered Hann; temporal shares0–5,5–15,15–40,40–100,100–300,300–600,600–900ms',
        objective='Half weight log10 temporal shares/3 (floor1e-6), quarter each square-root absolute and relative band shares; no amplitude fit',
        stages=['baseline','source:pluck,width,T60,slope','body:source +dry,4 ordered frequencies,3 relative weight logits; total body L1 allocation1'],
        bounds=dict(pluck=[.08,.45],width=[.01,.1],t60=[.2,3],slope=[0,.2],dry=[.05,.95],
            bodyHz=[[120,450],[450,950],[950,1900],[1900,4000]],weightLogits=[-3,3]),
        optimizer='Two deterministic bounded least_squares starts/stage; normalized variables0..1; diff_step.002; ftol/xtol/gtol1e-5; max_nfev70,1100 actual residual calls/start; six native renders/call',
        selection='Lowest validation loss among converged train-fitted candidates, only if>=5% improvement over baseline and no validation-note loss>1.25*baseline; otherwise baseline. Test once after frozen selection, no retuning.',
        unknowns=['physical string/fret assignment','dimensions/tension/density','mic/room response','source says tenor and later soprano','actual dynamics removed by source level matching','recording highpass phase'],
        license='CC0-1.0 per pinned source LICENSE.txt and README.txt; source not redistributed in repository',
        environment=dict(python=sys.version,platform=platform.platform())))
    # Protocol publication is the logical commit point, not a multi-file transaction.
    pending=dict(schema='submediant.ukulele-registration-attempt/1',state='pending',
        files={'baseline/'+name:digest for name,digest in files.items()},
        protocolSha256=sha256((stage/'protocol.json').read_bytes()).hexdigest())
    pending['files']['baseline/lanterns.wav']=expected_wav
    write_json(stage/'.registration-pending.json',pending)
    OUTPUT.mkdir()  # exclusive reservation; never replace a racing directory
    try:
        with (OUTPUT/'.registration-pending.json').open('x') as marker:json.dump(pending,marker)
    except OSError:
        try:OUTPUT.rmdir()  # only a still-empty reservation can be removed
        except OSError:pass
        raise
    try:
        (stage/'baseline').rename(OUTPUT/'baseline')
        os.link(stage/'protocol.json',OUTPUT/'protocol.json')
    except OSError:
        pending['state']='failed; inspect then run ukulele-fit recover'
        write_json(stage/'.registration-pending.json',pending)
        write_json(OUTPUT/'.registration-pending.json',pending)
        raise
    (OUTPUT/'.registration-pending.json').unlink()
    (stage/'protocol.json').unlink();(stage/'.registration-pending.json').unlink();stage.rmdir()
    print(OUTPUT/'protocol.json')


def recover_registration():
    """Explicitly remove unchanged owned incomplete output; keep unrelated files."""
    marker=OUTPUT/'.registration-pending.json'
    if marker.is_symlink() or not marker.is_file() or marker.stat().st_size>100000:raise ValueError('No bounded owned registration marker')
    pending=json.loads(marker.read_text())
    if pending.get('schema')!='submediant.ukulele-registration-attempt/1' or not isinstance(pending.get('files'),dict):raise ValueError('Unknown registration owner')
    protocol=OUTPUT/'protocol.json'
    if protocol.exists():
        if protocol.is_symlink() or sha256(protocol.read_bytes()).hexdigest()!=pending['protocolSha256']:raise ValueError('Published protocol changed')
        marker.unlink();return  # valid completed registration is preserved
    files=[];directories=set()
    for relative,expected in pending['files'].items():
        parts=Path(relative).parts
        if not parts or parts[0]!='baseline' or Path(relative).is_absolute() or '..' in parts:raise ValueError('Unsafe recovery inventory')
        path=OUTPUT/relative
        if any(OUTPUT.joinpath(*parts[:i]).is_symlink() for i in range(1,len(parts)+1)):raise ValueError('Linked recovery path')
        if path.exists():
            if not path.is_file() or sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('Registration output changed; preserve it')
            files.append(path)
        directories.update(OUTPUT.joinpath(*parts[:i]) for i in range(1,len(parts)))
    for path in files:path.unlink()
    for directory in sorted(directories,key=lambda p:len(p.parts),reverse=True):
        try:directory.rmdir()
        except OSError:pass  # unrelated entries stay intact
    marker.unlink()
    try:OUTPUT.rmdir()
    except OSError:pass


def services():
    from pyiv import get_injector
    from submediant.ukulele_calibration import UkuleleCalibrationConfig,UkuleleCalibrationRenderer,UkuleleCalibrationFeatures
    injector=get_injector(UkuleleCalibrationConfig())
    return injector.inject(UkuleleCalibrationRenderer),injector.inject(UkuleleCalibrationFeatures)


def decode_reference(pitch):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly,correlate,find_peaks
    path=DATA/'samples'/f'{NAMES[pitch]}.flac'
    if path.stat().st_size>4000000:raise ValueError('Reference byte budget exceeded')
    with sf.SoundFile(path) as source:
        if source.channels!=1 or source.samplerate!=48000 or not 0<source.frames<=384000 or source.format!='FLAC':
            raise ValueError('Reference header outside decode budget')
        values=source.read(source.frames+1,dtype='float64')
        if len(values)!=source.frames:raise ValueError('Reference decode length mismatch')
    if not np.isfinite(values).all() or np.max(abs(values))>=1:raise ValueError('Invalid/clipped reference')
    values=resample_poly(values,1,2);peak=float(np.max(abs(values[:2400])))
    if peak<1e-5:raise ValueError('Missing early reference attack')
    onset=int(np.flatnonzero(abs(values[:2400])>=peak*.01)[0]);aligned=values[onset:]
    if len(aligned)<25200:raise ValueError('Reference tail fade may overlap analysis interval')
    segment=aligned[1200:7200];segment=segment-segment.mean()
    correlation=correlate(segment,segment,method='fft',mode='full')[len(segment)-1:]
    cumulative=np.r_[0,np.cumsum(segment*segment)];lags=np.arange(12,241)
    normalized=correlation[lags]/np.sqrt((cumulative[len(segment)-lags])*(cumulative[-1]-cumulative[lags]))
    peaks,_=find_peaks(normalized)
    if not len(peaks) or normalized[peaks].max()<.6:raise ValueError('Ambiguous autocorrelation pitch')
    peak_index=int(peaks[normalized[peaks]>=.9*normalized[peaks].max()][0])
    a,b,c=normalized[peak_index-1:peak_index+2];lag=float(lags[peak_index]+.5*(a-c)/(a-2*b+c))
    independent_f0=24000/lag;nominal=440*2**((pitch-69)/12)
    if abs(1200*np.log2(independent_f0/nominal))>50:raise ValueError('Independent pitch gate failed')
    window=segment*np.hanning(6000);power=abs(np.fft.rfft(window,32768))**2
    hz=np.fft.rfftfreq(32768,1/24000);nominal=440*2**((pitch-69)/12)
    selected=np.flatnonzero((hz>=nominal*2**(-50/1200))&(hz<=nominal*2**(50/1200)))
    index=int(selected[np.argmax(power[selected])]);a,b,c=np.log(np.maximum(power[index-1:index+2],1e-30))
    delta=.5*(a-c)/(a-2*b+c);f0=float((index+delta)*24000/32768)
    cents=1200*np.log2(f0/nominal)
    if not np.isfinite(cents) or abs(cents)>50:raise ValueError('Reference tuning outside gate')
    return aligned[:21600],dict(pitch=pitch,file=str(path.relative_to(DATA)),onsetFrame=onset,
        postOnsetFrames=len(aligned),f0=f0,cents=float(cents),independentF0=independent_f0,rawPeak=peak)


def references(split):
    if not (OUTPUT/'protocol.json').exists():raise ValueError('Register protocol before decoding')
    verify_source();_,features=services();hits={};rows=[]
    for pitch in SPLITS[split]:
        try:
            wave,row=decode_reference(pitch);hit=features.measure(wave,row['f0']);hits[pitch]=(wave,row,hit);rows.append(dict(row,status='ok'))
        except Exception as error:rows.append(dict(pitch=pitch,status='failed',error=str(error)))
    write_json(OUTPUT/f'{split}-inventory.json',rows)
    if len(hits)!=len(SPLITS[split]):raise ValueError('Reference failures retained in inventory; experiment incomplete')
    return hits


def profile_from_dict(value):
    from submediant.ukulele_profile import UkuleleProfile,UkuleleBodyMode
    return UkuleleProfile(**dict(value,body_modes=tuple(UkuleleBodyMode(**m) for m in value['body_modes'])))


def measurements(profile,hits,renderer,features,zero_phase=False):
    import numpy as np
    from scripts.instrument_timbre_study import service as timbre_service
    timbre=timbre_service()
    rows=[]
    for pitch,(wave,metadata,reference) in hits.items():
        native=renderer.render(profile,pitch,metadata['f0'])
        observed=features.observe_zero_phase(native) if zero_phase else features.observe(native)
        predicted=features.measure(observed,metadata['f0'])
        residual=predicted['vector']-reference['vector']
        serial=lambda value:{k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in value.items() if k!='vector'}
        rows.append(dict(pitch=pitch,loss=float(residual@residual),
            absoluteL1=float(np.abs(predicted['absolute']-reference['absolute']).sum(axis=1).mean()),
            relativeL1=float(np.abs(predicted['relative']-reference['relative']).sum(axis=1).mean()),
            nativePeak=float(np.max(abs(native))),reference=serial(reference),predicted=serial(predicted),
            timbre=timbre.compare(wave,observed,sample_rate=24000,fundamental_hz=metadata['f0'],
                partial_ratios=tuple(range(1,13)),anchor_source='measured reference f0; harmonic hypothesis; candidate uses declared observation filter')))
    return dict(meanLoss=float(np.mean([r['loss'] for r in rows])),rows=rows)


def fit():
    import numpy as np
    from scipy.optimize import least_squares
    from submediant.ukulele_profile import UkuleleBodyMode
    if (OUTPUT/'selection.json').exists() or (OUTPUT/'test-opened.json').exists():raise ValueError('Selection/test already frozen')
    protocol=json.loads((OUTPUT/'protocol.json').read_text());baseline=profile_from_dict(protocol['baselineProfile'])
    train=references('train');validation=references('validation');renderer,features=services()
    candidates={'baseline':dict(profile=asdict(baseline),converged=True,
        training=measurements(baseline,train,renderer,features),validation=measurements(baseline,validation,renderer,features))}
    lower=np.array([.08,.01,.2,0,.05,120,450,950,1900,-3,-3,-3])
    upper=np.array([.45,.1,3,.2,.95,450,950,1900,4000,3,3,3])
    def unpack(z,stage):
        x=lower[:len(z)]+z*(upper[:len(z)]-lower[:len(z)])
        kwargs=dict(pluck_fraction=float(x[0]),contact_width=float(x[1]),fundamental_t60_seconds=float(x[2]),damping_slope=float(x[3]))
        if stage=='body':
            weights=np.exp(np.r_[x[9:12],0]);weights*=((1-x[4])*(1-1e-14))/weights.sum()
            kwargs.update(body_dry=float(x[4]),body_modes=tuple(UkuleleBodyMode(float(f),m.t60_seconds,float(w)) for f,m,w in zip(x[5:9],baseline.body_modes,weights)))
        return replace(baseline,**kwargs)
    base_x=np.r_[.2,.035,1.8,.025,.65,280,620,1250,2450,np.log(np.array([.12,.1,.08])/.05)]
    starts=(base_x,np.r_[.32,.065,2.5,.008,.3,330,750,1500,3000,0,0,0])
    for stage in ('source','body'):
        count=4 if stage=='source' else 12
        for start_index,start in enumerate(starts):
            key=f'{stage}-{start_index}';calls=0
            def residual(z):
                nonlocal calls
                if calls>=1100:raise ValueError('Actual residual-call budget exhausted')
                calls+=1;profile=unpack(z,stage);rows=[]
                for pitch,(_,metadata,reference) in train.items():
                    predicted=features.measure(features.observe(renderer.render(profile,pitch,metadata['f0'])),metadata['f0'])
                    rows.append((predicted['vector']-reference['vector'])/np.sqrt(len(train)))
                return np.concatenate(rows)
            print('Fitting '+key,flush=True)
            try:
                solved=least_squares(residual,(start[:count]-lower[:count])/(upper[:count]-lower[:count]),
                    bounds=(np.zeros(count),np.ones(count)),max_nfev=70,diff_step=.002,ftol=1e-5,xtol=1e-5,gtol=1e-5)
                profile=unpack(solved.x,stage)
                candidates[key]=dict(profile=asdict(profile),converged=bool(solved.success),termination=solved.message,
                    nfev=int(solved.nfev),residualCalls=calls,nativeFitRenders=calls*len(train),
                    normalizedParameters=solved.x.tolist(),activeBounds=solved.active_mask.tolist(),
                    training=measurements(profile,train,renderer,features),validation=measurements(profile,validation,renderer,features))
            except ValueError as error:
                candidates[key]=dict(converged=False,error=str(error),residualCalls=calls,nativeFitRenders=calls*len(train))
            write_json(OUTPUT/'development.json',candidates)
            print(key+' '+str({k:v for k,v in candidates[key].items() if k in ('converged','termination','error','residualCalls')}),flush=True)
    prior=candidates['baseline']['validation'];eligible=['baseline']
    for key,value in candidates.items():
        if key=='baseline' or not value['converged']:continue
        result=value['validation']
        if result['meanLoss']<=.95*prior['meanLoss'] and all(a['loss']<=1.25*b['loss'] for a,b in zip(result['rows'],prior['rows'])):eligible.append(key)
    selected=min(eligible,key=lambda key:candidates[key]['validation']['meanLoss'])
    write_json(OUTPUT/'selection.json',dict(selected=selected,eligible=eligible,candidates=candidates,
        protocolSha256=sha256((OUTPUT/'protocol.json').read_bytes()).hexdigest(),
        calibrationCodeSha256=sha256((ROOT/'src/submediant/ukulele_calibration.py').read_bytes()).hexdigest(),
        driverCodeSha256=sha256(Path(__file__).read_bytes()).hexdigest()))
    print('Frozen selection: '+selected,flush=True)


def evaluate():
    selection=json.loads((OUTPUT/'selection.json').read_text())
    if sha256((OUTPUT/'protocol.json').read_bytes()).hexdigest()!=selection['protocolSha256'] or sha256((ROOT/'src/submediant/ukulele_calibration.py').read_bytes()).hexdigest()!=selection['calibrationCodeSha256'] or sha256(Path(__file__).read_bytes()).hexdigest()!=selection['driverCodeSha256']:
        raise ValueError('Frozen protocol/code changed before held-out evaluation')
    with (OUTPUT/'test-opened.json').open('x') as marker:
        json.dump(dict(selectionSha256=sha256((OUTPUT/'selection.json').read_bytes()).hexdigest()),marker)
    hits=references('test');renderer,features=services();results={};sensitivity={}
    for key,candidate in selection['candidates'].items():
        if 'profile' in candidate:
            profile=profile_from_dict(candidate['profile'])
            results[key]=measurements(profile,hits,renderer,features)
            sensitivity[key]=measurements(profile,hits,renderer,features,zero_phase=True)
    write_json(OUTPUT/'test-results.json',dict(selected=selection['selected'],results=results,zeroPhaseSensitivity=sensitivity))
    print(json.dumps({k:v['meanLoss'] for k,v in results.items()},indent=2))


def audition(score_project=None):
    import numpy as np
    import soundfile as sf
    from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
    selection=json.loads((OUTPUT/'selection.json').read_text());key=selection['selected']
    profile=profile_from_dict(selection['candidates'][key]['profile']);source=performance_source(json.loads((OUTPUT/'protocol.json').read_text()),score_project)
    definition=EquipmentStudioDefinition.load(source/'warm.equipment.json')
    definition=replace(definition,devices=tuple(replace(d,profile=profile) if d.id=='uke' else d for d in definition.devices))
    song=MusicalSong.load(source/'song.json');binding=PerformanceBinding.load(source/'binding.json')
    with EquipmentStudio(definition).session(song,binding).export(OUTPUT/'lanterns-fitted.wav') as result:
        write_json(OUTPUT/'audition.json',dict(selected=key,wavSha256=result.wav_sha256,renderId=result.render_id,
            frames=result.frames,masterGain=1,source='Same original Lanterns score and expression; no recording observation filter in native output.'))
    write_json(OUTPUT/'fitted-profile.json',dict(format='submediant.effective-ukulele',version=1,
        dimensions=dict(length_m=None,tension_n=None,linear_density_kg_m=None),profile=asdict(replace(profile,
        qualification='Effective fit to processed FreePats ukulele recordings; physical dimensions, string assignment and microphone response unknown. This opt-in profile is not a physical reconstruction.'))))
    # Validation-note audition only; equal first300ms RMS for timbre comparison.
    renderer,features=services();prior=profile_from_dict(selection['candidates']['baseline']['profile']);clips=[]
    for pitch,(wave,metadata,_) in references('validation').items():
        for clip in (wave,features.observe(renderer.render(prior,pitch,metadata['f0'])),features.observe(renderer.render(profile,pitch,metadata['f0']))):
            gain=.035/np.sqrt(np.mean(clip[:7200]**2));matched=clip*gain
            if np.max(abs(matched))>=1:raise ValueError('Comparison level clips')
            clips.extend((matched,np.zeros(7200)))
    sf.write(OUTPUT/'reference-baseline-fitted.wav',np.concatenate(clips),24000,subtype='PCM_16')
    print(OUTPUT/'lanterns-fitted.wav')


def run(action,score_project=None,baseline_wav=None):
    if action=='fetch':fetch()
    elif action=='register':register(score_project,baseline_wav)
    elif action=='recover':recover_registration()
    elif action=='fit':fit()
    elif action=='evaluate':evaluate()
    elif action=='audition':audition(score_project)
    else:raise ValueError('Unknown ukulele fitting action')
