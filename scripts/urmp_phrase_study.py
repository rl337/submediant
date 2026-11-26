"""Acquire and compare short URMP bowed performances without fitting models."""
import argparse,json,math,tarfile,shutil
from pathlib import Path,PurePosixPath
from hashlib import sha256

TRACKS=(('violin','08_Spring_fl_vn','2_vn_08_Spring'),('viola','13_Hark_vn_vn_va','3_va_13_Hark'),('cello','01_Jupiter_vn_vc','2_vc_01_Jupiter'))

def digest(path):
    h=sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2);f.write('\n')

def acquire(archive,out):
    if out.exists():raise ValueError('Preserve existing acquisitions')
    wanted={'Dataset/Supplementary_Files/URMP_doc.pdf'}
    for family,folder,track in TRACKS:
        wanted.update(f'Dataset/{folder}/{prefix}_{track}.{suffix}' for prefix,suffix in (('AuSep','wav'),('Notes','txt'),('F0s','txt')))
        wanted.update(f'Dataset/{folder}/Sco_{folder}.{suffix}' for suffix in ('mid','pdf'))
    before=archive.stat();out.mkdir(parents=True);manifest=[]
    with tarfile.open(archive,'r:*') as tar:
        members=tar.getmembers();names=[m.name for m in members]
        if len(names)!=len(set(names)):raise ValueError('Duplicate archive names')
        selected=[m for m in members if m.name in wanted]
        if {m.name for m in selected}!=wanted:raise ValueError('Missing requested members')
        if sum(m.size for m in selected)>100_000_000:raise ValueError('Extraction byte budget')
        for m in selected:
            relative=PurePosixPath(m.name)
            if not m.isfile() or relative.is_absolute() or '..' in relative.parts or m.size>30_000_000:raise ValueError('Unsafe member')
            path=out/relative;path.parent.mkdir(parents=True,exist_ok=True)
            with tar.extractfile(m) as src,path.open('xb') as dst:shutil.copyfileobj(src,dst)
            if path.stat().st_size!=m.size:raise ValueError('Short member')
            manifest.append(dict(member=m.name,bytes=m.size,sha256=digest(path)))
    archive_hash=digest(archive);after=archive.stat()
    if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Archive changed during acquisition')
    save(out/'acquired.json',dict(archive=str(archive),archive_bytes=before.st_size,archive_sha256=archive_hash,files=manifest,
        source='https://doi.org/10.5061/dryad.ng3r749',attribution='Li, Liu, Dinesh, Duan and Sharma (2019), URMP, Dryad.',
        transport='User supplied local tar; published gzip checksum cannot be compared to decompressed tar.',
        role='Report-only performance benchmark; no training',license='Pending pinned source metadata verification',waveforms_decoded=False))
    print('Extracted',len(manifest),'files;',sum(m['bytes'] for m in manifest),'bytes; archive preserved',flush=True)

def verify_acquisition(out):
    a=json.loads((out/'acquired.json').read_text())
    for r in a['files']:
        if digest(out/r['member'])!=r['sha256']:raise ValueError('Acquired member changed')
    return a

def parse_notes(path):
    notes=[]
    for i,line in enumerate(path.read_text().splitlines()):
        if not line.strip():continue
        values=[float(v) for v in line.split()]
        if len(values)!=3 or not all(math.isfinite(v) for v in values):raise ValueError('Invalid note annotation')
        onset,hz,duration=values
        if onset<0 or hz<=0 or duration<=0:raise ValueError('Invalid note bounds')
        pitch=round(69+12*math.log2(hz/440))
        if not 0<=pitch<=127:raise ValueError('Invalid MIDI pitch')
        notes.append(dict(index=i,onset=onset,hz=hz,duration=duration,pitch=pitch,cents=1200*math.log2(hz/(440*2**((pitch-69)/12)))))
    if not notes or any(b['onset']<a['onset'] for a,b in zip(notes,notes[1:])):raise ValueError('Empty or unordered notes')
    return notes

def inspect(out):
    verify_acquisition(out)
    for family,folder,track in TRACKS:
        ns=parse_notes(out/f'Dataset/{folder}/Notes_{track}.txt')
        print(family,'notes',len(ns),'range',min(n['pitch'] for n in ns),max(n['pitch'] for n in ns))
        print(json.dumps(ns[:45]))

def choose_excerpt(notes):
    """First entry to strongest annotated rest within15–25seconds; no audio/model input."""
    start=max(0,notes[0]['onset']-.15);candidates=[]
    for i,n in enumerate(notes[:-1]):
        end=n['onset']+n['duration'];gap=notes[i+1]['onset']-end
        stop=end+min(.15,max(0,gap)/2)
        if 15<=stop-start<=25 and gap>=.10:candidates.append((gap,-abs(stop-start-20),-i,i,stop))
    if not candidates:raise ValueError('No bounded phrase boundary; explicit selection needed')
    _,_,_,last,stop=max(candidates)
    return start,stop,last


def event_rows(notes,family):
    from submediant.bowed_physics import TUNINGS
    result=[]
    for i,n in enumerate(notes):
        choices=[(j+1,p) for j,p in enumerate(TUNINGS[family]) if p<=n['pitch']<=p+24]
        if not choices:raise ValueError('Unsupported pitch')
        string,open_pitch=choices[-1];start=round(n['onset']*24000);end=round((n['onset']+n['duration'])*24000);original_end=end
        if i+1<len(notes):
            next_start=round(notes[i+1]['onset']*24000)
            if end>next_start:
                if end-next_start>49:raise ValueError('Substantial annotation overlap requires review')
                end=next_start
        if end<=start:raise ValueError('Collapsed note')
        result.append(dict(**n,start_frame=start,duration_frames=end-start,original_end_frame=original_end,
            overlap_repair_frames=original_end-end,string=f'string-{string}',semitones_above_open=n['pitch']-open_pitch))
    return result


def register(source,study,out):
    import soundfile as sf
    from scripts.physical_modeler import snapshot
    from submediant.bowed_contact import parse_contact_candidate,BowedContactConfig
    from submediant.instrument_description import canonical_json
    import zipfile
    if out.exists():raise ValueError('Preserve registered runs')
    a=verify_acquisition(source);meta=json.loads((source/'zenodo-record.json').read_text())
    if meta['id']!=5034983 or meta['doi']!='10.5061/dryad.ng3r749' or meta['metadata']['license']['id']!='cc-zero' or 'Dataset.tar.gz' not in {f['key'] for f in meta['files']}:raise ValueError('Unverified repository license')
    complete=json.loads((study/'complete.json').read_text());frozen=study/'frozen.json'
    if digest(frozen)!=complete['frozen_sha256']:raise ValueError('Changed models')
    models=json.loads(frozen.read_text())['models'];tracks=[]
    for family,folder,track in TRACKS:
        path=source/f'Dataset/{folder}/AuSep_{track}.wav';notes=parse_notes(source/f'Dataset/{folder}/Notes_{track}.txt')
        info=sf.info(path)
        if info.samplerate!=48000 or info.channels!=1 or info.subtype!='PCM_24' or info.duration>120:raise ValueError('Unexpected audio format')
        if any(n['onset']+n['duration']>info.duration for n in notes):raise ValueError('Annotations exceed audio')
        start,stop,last=choose_excerpt(notes);events=event_rows(notes[:last+1],family)
        for arm in ('parent','fitted'):
            m=parse_contact_candidate(canonical_json(models[family][arm]))
            if m.family!=family:raise ValueError('Family mismatch')
        tracks.append(dict(family=family,folder=folder,track=track,audio=str(path),audio_sha256=digest(path),
            start_frame=round(start*24000),stop_frame=round(stop*24000),notes=events,source_note_count=len(notes),
            next_onset=notes[last+1]['onset'],header=dict(sample_rate=info.samplerate,channels=info.channels,frames=info.frames,subtype=info.subtype)))
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    p=dict(format='submediant.urmp-phrase-comparison',version=1,tracks=tracks,models=models,
        input_sha256={str(path):digest(path) for path in (source/'acquired.json',source/'zenodo-record.json',frozen,study/'complete.json')},
        source=str(source),source_sha256={name:sha256(data).hexdigest() for name,data in files.items()},source_zip_sha256=digest(out/'source.zip'),
        selection='First entry to largest annotated rest within15–25seconds; ties nearest20seconds then earliest. Frozen before candidate listening.',
        license=dict(id='CC0-1.0',evidence='Pinned official Zenodo metadata of Dryad deposit',doi=meta['doi'],attribution=a['attribution'],record_id=meta['id'],title=meta['metadata']['title'],files=meta['files'],identity_limit='Local tar contents consistent with published URMP layout; not byte-verified against published gzip. User-supplied origin plus pinned repository metadata, not independent authentication.'),
        roles='Report-only external-source pilot; URMP absent from the bowed-position training corpus; no optimization/promotion.',
        performance='Annotation onset/offset rounded to nearest24k frame; up to49frames at24kHz monophonic overlap compatibility adjustment explicitly logged, not established annotation rounding; larger overlaps reject. Constant per-note annotated Hz represented by cents bend in both models. No frame-F0 tracking. Highest playable string inferred; neutral non-expressive detache arco, velocity.7, pressure.6, no slurs or added vibrato.',
        listening='One annotation-active RMS gain per model relative to reference, then common headroom<=.9 and identical10ms edge fades. Raw float audio and raw diagnostics retained. RMS is not perceptual loudness.',
        limits=['Unknown specimen geometry, strings, fingering, bow position/force/speed, bow changes, dynamics and vibrato remain confounds.',
            'Room/microphone coloration differs from previous isolated-note corpora; no observation-chain inverse fit.',
            'Only3selected short excerpts, not a corpus-wide instrument ranking.',
            'Per-note diagnostic windows include possible preceding release/room sound; onset/release error is not timbre alone.',
            'Reference-conditioned average pitch and performance timing are shared by both arms; this is performance reconstruction, not blind prediction.'])
    save(out/'protocol.json',p);save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
    for t in tracks:print(t['family'],len(t['notes']),'notes',t['start_frame']/24000,'to',t['stop_frame']/24000,'overlap repairs',sum(n['overlap_repair_frames']>0 for n in t['notes']),flush=True)


def load_protocol(out):
    p=json.loads((out/'protocol.json').read_text())
    if digest(out/'protocol.json')!=json.loads((out/'registered.json').read_text())['protocol_sha256']:raise ValueError('Protocol changed')
    for name,h in p['input_sha256'].items():
        if digest(Path(name))!=h:raise ValueError('Input changed')
    verify_acquisition(Path(p['source']))
    return p



def alignment_probe(reference,events,lo):
    import numpy as np
    from scripts.fit_cello_reference import pitch
    checks=[]
    for n in sorted(events,key=lambda n:-n['duration_frames'])[:12]:
        center=n['start_frame']+n['duration_frames']//2-lo;left=center-1024;right=center+1024
        if left<0 or right>len(reference) or n['duration_frames']<4096:continue
        f0=pitch(reference[left:right]);cents=None if f0 is None else 1200*math.log2(float(f0)/n['hz'])
        checks.append(dict(index=n['index'],source_center_seconds=(center+lo)/24000,estimated_hz=None if f0 is None else float(f0),annotation_hz=n['hz'],difference_cents=cents,within_semitone=cents is not None and abs(cents)<=100))
    if len(checks)<3 or sum(c['within_semitone'] for c in checks)<len(checks)/2:raise ValueError('Reference/annotation pitch alignment needs review')
    return dict(checks=checks,scope='Independent center-window pitch sanity check, not proof of exact onset alignment; published timestamps retained without shifting.')



def studio_replay(definition,notes,frames,config,folder):
    import numpy as np
    import tempfile
    from submediant.component_model import InstrumentFamily,SignalRef
    from submediant.performance_model import MusicalSong,MusicalPart,PerformanceBinding,PartAssignment
    from submediant.equipment_model import EquipmentStudioDefinition,Endpoint
    from submediant.equipment_studio import EquipmentStudio
    from submediant.phrase_directions import PerformanceMode
    name=definition.id
    song=MusicalSong('URMP '+name,frames,(MusicalPart(name,InstrumentFamily.STRING,notes),))
    studio=EquipmentStudioDefinition('urmp-'+name,(definition,),(),Endpoint(name,'out'))
    binding=PerformanceBinding((PartAssignment(name,name),))
    session=EquipmentStudio(studio,config).session(song,binding,performance_mode=PerformanceMode.NON_EXPRESSIVE)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        with session.export(Path(tmp)/'replay.wav') as result:
            return np.concatenate(list(result.signals[SignalRef((name,),'out')].iter_chunks()))[:frames]


def render(out):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    from pyiv import get_injector
    from scripts.bowed_contact_study import ContactStudyConfig
    from submediant.bowed_contact import parse_contact_candidate,BowedContactConfig
    from submediant.bowed_physics import definition
    from submediant.bowed_performance import BowedPerformer,BowedInterpretationOptions,BowedNote,BowTechnique
    from submediant.phrase_directions import PerformanceMode,BeatClock
    from submediant.performance_model import BendPoint
    from submediant.bowed_dsp import BowedInstrumentFactory
    from submediant.instrument_description import canonical_json
    from submediant.instrument_timbre import InstrumentTimbreAnalyzer
    from submediant.audio_component import BlockOptions
    from submediant.component_model import identity
    class PhraseConfig(ContactStudyConfig):
        def configure(self):
            super().configure();self.register_instance(BowedInterpretationOptions,BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    class TinyPhraseConfig(BowedContactConfig):
        def get_block_options(self):return BlockOptions(137)
        def get_bowed_interpretation_options(self):return BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE)
    p=load_protocol(out)
    for name,h in p['source_sha256'].items():
        if digest(Path(__file__).resolve().parents[1]/name)!=h:raise ValueError('Registered implementation changed')
    save(out/'started.json',dict(protocol_sha256=digest(out/'protocol.json')))
    injector=get_injector(PhraseConfig());factory=injector.inject(BowedInstrumentFactory);performer=injector.inject(BowedPerformer);analyzer=injector.inject(InstrumentTimbreAnalyzer)
    reports=[]
    for t in p['tracks']:
        family=t['family'];folder=out/family;folder.mkdir();lo,hi=t['start_frame'],t['stop_frame'];events=t['notes']
        with sf.SoundFile(t['audio']) as f:reference=resample_poly(f.read(dtype='float64'),1,2)
        if not np.isfinite(reference).all():raise ValueError('Nonfinite reference')
        reference=reference[lo:hi];alignment=alignment_probe(reference,events,lo);audio={'reference':reference};mask=np.zeros(hi-lo,dtype=bool)
        for n in events:mask[max(0,n['start_frame']-lo):min(hi-lo,n['start_frame']+n['duration_frames']-lo)]=True
        if not mask.any():raise ValueError('Empty active mask')
        reference_rms=float(np.sqrt(np.mean(reference[mask]**2)))
        if reference_rms<=1e-8:raise ValueError('Silent active reference')
        notes=tuple(BowedNote(f"note-{n['index']}",n['start_frame'],n['duration_frames'],n['pitch'],.7,'melody',
            bends=(BendPoint(0,n['cents']/100),),bow=BowTechnique(string=n['string'])) for n in events)
        frames=max(hi,max(n.start_frame+n.duration_frames for n in notes))+24000*4
        signatures={};arms={}
        for arm in ('parent','fitted'):
            model=parse_contact_candidate(canonical_json(p['models'][family][arm]));d=definition(model);resolved=performer.resolve(d,notes,(),BeatClock(120));signatures[arm]=identity(resolved)
            full=factory.create(d).process(resolved,{},frames).outputs['out']
            replay=studio_replay(d,notes,frames,TinyPhraseConfig,folder)
            np.testing.assert_array_equal(full,replay)
            if not np.isfinite(full).all():raise ValueError('Nonfinite render')
            audio[arm]=full[lo:hi]
            sf.write(folder/(arm+'-full-prefix.wav'),full,24000,subtype='FLOAT')
            diagnostics=[]
            for i,n in enumerate(events):
                left=n['start_frame']-lo;right=min(len(reference),left+n['duration_frames'])
                if n['overlap_repair_frames'] or i and events[i-1]['overlap_repair_frames']:
                    diagnostics.append(dict(index=n['index'],unavailable='Monophonic overlap compatibility adjustment; excluded'));continue
                if left<0 or right-left<1440:
                    diagnostics.append(dict(index=n['index'],unavailable='Less than60ms common support'));continue
                diagnostics.append(dict(index=n['index'],frames=[left,right],seconds=(right-left)/24000,approximate_cycles=(right-left)/24000*n['hz'],hz=n['hz'],report=analyzer.compare(reference[left:right],audio[arm][left:right],sample_rate=24000,fundamental_hz=n['hz'],partial_ratios=tuple(range(1,13)),anchor_source='URMP per-note mean Hz shared by both models; note-window may contain preceding release/room sound')))
            save(folder/(arm+'-diagnostics.json'),diagnostics)
            arms[arm]=dict(model_identity=model.identity,performance_identity=signatures[arm],block137_exact=True,raw_peak=float(np.max(np.abs(full))),tail_peak_last10ms=float(np.max(np.abs(full[-240:]))),diagnostic_notes=sum('report' in d for d in diagnostics))
        if signatures['parent']!=signatures['fitted']:raise ValueError('Model changed performance')
        gains={name:reference_rms/float(np.sqrt(np.mean(y[mask]**2))) for name,y in audio.items()}
        peak=max(float(np.max(np.abs(y*gains[name]))) for name,y in audio.items());headroom=min(1.,.9/peak)
        fade=np.ones(len(reference));fade[:240]=np.linspace(0,1,240);fade[-240:]=np.linspace(1,0,240)
        clips=[]
        for name,y in audio.items():
            sf.write(folder/(name+'-raw.wav'),y,24000,subtype='FLOAT')
            listening=y*gains[name]*headroom*fade
            if not np.isfinite(listening).all() or np.max(np.abs(listening))>.9000001:raise ValueError('Invalid listening audio')
            sf.write(folder/(name+'.wav'),listening,24000,subtype='PCM_24');clips.append(listening)
        gap=np.zeros(24000)
        sf.write(folder/'comparison.wav',np.concatenate([clips[0],gap,clips[1],gap,clips[2]]),24000,subtype='PCM_24')
        report=dict(family=family,notes=len(events),seconds=(hi-lo)/24000,source_seconds=[lo/24000,hi/24000],
            inferred_strings=sorted({n['string'] for n in events}),overlap_repairs=[dict(index=n['index'],frames=n['overlap_repair_frames']) for n in events if n['overlap_repair_frames']],
            alignment=alignment,reference_active_rms=reference_rms,listen_gains=gains,common_headroom=headroom,arms=arms,comparison_order=['reference','parent','fitted'],gaps_seconds=1)
        save(folder/'report.json',report);reports.append(report);print(family,'rendered',len(events),'notes;',report['seconds'],'seconds',flush=True)
    load_protocol(out);save(out/'report.json',dict(tracks=reports,limits=p['limits']))
    save(out/'complete.json',{str(path.relative_to(out)):digest(path) for path in sorted(out.rglob('*')) if path.is_file()})


def audit(out):
    p=load_protocol(out);c=json.loads((out/'complete.json').read_text())
    for name,h in c.items():
        if digest(out/name)!=h:raise ValueError('Artifact changed: '+name)
    for r in json.loads((out/'report.json').read_text())['tracks']:
        if r['arms']['parent']['performance_identity']!=r['arms']['fitted']['performance_identity']:raise ValueError('Performance mismatch')
        print(r['family'],r['notes'],'notes',r['seconds'],'seconds; gains',r['listen_gains'])
    print('All artifact/input hashes and matched performance identities passed; no fitting or promotion.')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
    a=s.add_parser('acquire');a.add_argument('archive',type=Path);a.add_argument('output',type=Path)
    a=s.add_parser('inspect');a.add_argument('source',type=Path)
    a=s.add_parser('register');a.add_argument('source',type=Path);a.add_argument('study',type=Path);a.add_argument('output',type=Path)
    for name in ('render','audit'):s.add_parser(name).add_argument('output',type=Path)
    args=p.parse_args(argv)
    if args.command=='acquire':acquire(args.archive.resolve(),args.output.resolve())
    elif args.command=='inspect':inspect(args.source.resolve())
    elif args.command=='register':register(args.source.resolve(),args.study.resolve(),args.output.resolve())
    elif args.command=='render':render(args.output.resolve())
    else:audit(args.output.resolve())

if __name__=='__main__':main()
