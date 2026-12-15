"""Build auditable standalone candidates without placing or promoting equipment."""
import argparse
from dataclasses import asdict
from pathlib import Path
from hashlib import sha256
import json
import platform
import zipfile
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.instrument_candidate import InstrumentCandidate,CandidateConfig,CandidateFactory
from submediant.physical_modeler import ModelingRequest,ModelingCorpus,PhysicalModeler,PhysicalModelerConfig
from scripts.auto_modeler import read_json,write_new,wav_file

ROOT=Path(__file__).resolve().parents[1]


def snapshot():
    paths=sorted((ROOT/'src/submediant').rglob('*.py'))+sorted((ROOT/'scripts').rglob('*.py'))+sorted((ROOT/'src/submediant/data').rglob('*.json'))
    return {str(p.relative_to(ROOT)):p.read_bytes() for p in paths}


def build(request_path,output,corpus_path=None):
    request=ModelingRequest.parse(read_json(request_path))
    corpus=ModelingCorpus.parse(read_json(corpus_path)) if corpus_path else None
    require(not output.exists(),'Output exists; use a new experiment directory')
    source=snapshot();output.mkdir(parents=True,exist_ok=False)
    write_new(output/'request.json',request.payload())
    if corpus:write_new(output/'corpus.json',corpus.payload())
    with zipfile.ZipFile(output/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,raw in source.items():archive.writestr(name,raw)
    try:
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        candidate,report=service.run(request,corpus,corpus_path.parent if corpus_path else None)
        require(snapshot()==source,'Source changed during modeling')
        require(ModelingRequest.parse(read_json(request_path)).identity==request.identity,'Request changed during modeling')
        if corpus:
            require(ModelingCorpus.parse(read_json(corpus_path))==corpus,'Corpus manifest changed during modeling')
            for e in corpus.entries:
                if e.role!='reserved':service.reader.read(e,corpus_path.parent,48000 if candidate.family=='struck-bar' else 21600)
        import scipy
        report['environment']=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
        report['code_sha256']={name:sha256(raw).hexdigest() for name,raw in source.items()}
        report['runtime_identity']=candidate.runtime_identity
        restored=InstrumentCandidate.parse(candidate.to_json())
        require(restored==candidate,'Candidate reload changed executable data')
        with (output/'candidate.json').open('x') as stream:stream.write(candidate.to_json()+'\n')
        write_new(output/'analysis.json',report)
        summary=[f'Candidate: {candidate.id}',f'Identity: {candidate.identity}',f'Family: {candidate.family}',
            f'Method: {request.method}',f'Observation model: {request.observation}',
            f'Compared recordings: {len(report["comparisons"])}',f'Reserved recordings unopened: {len(report["reserved"])}',
            'Full equations, parameters, bounds, trials and per-note diagnostics: analysis.json',
            'Concrete executable responses/parameters: candidate.json','',*report['limitations']]
        for row in report['comparisons']:
            summary.append(f'{row["entry"]["id"]} ({row["entry"]["role"]}): loss {row["baseline"]["loss"]:.8g} -> {row["candidate"]["loss"]:.8g}')
        with (output/'analysis.txt').open('x') as stream:stream.write('\n'.join(summary)+'\n')
        paths=('request.json','candidate.json','analysis.json','analysis.txt','source.zip')+(('corpus.json',) if corpus else ())
        write_new(output/'complete.json',dict(status='complete',candidate_identity=candidate.identity,
            files={name:sha256((output/name).read_bytes()).hexdigest() for name in paths}))
        print(output/'candidate.json')
    except BaseException as exc:
        write_new(output/'failed.json',dict(status='incomplete',error=str(exc)));raise


def audit(output):
    require(not (output/'failed.json').exists(),'Failed experiment cannot be audited as complete')
    from submediant.instrument_description import parse_json
    completion=parse_json(read_json(output/'complete.json'))
    require(completion.get('status')=='complete','Incomplete experiment')
    files=completion.get('files',{})
    require(set(files) in ({'request.json','candidate.json','analysis.json','analysis.txt','source.zip'},
        {'request.json','candidate.json','analysis.json','analysis.txt','source.zip','corpus.json'}),'Invalid completion inventory')
    for name,expected in files.items():require(sha256((output/name).read_bytes()).hexdigest()==expected,'Artifact hash mismatch: '+name)
    candidate=InstrumentCandidate.parse(read_json(output/'candidate.json'))
    require((output/'analysis.json').stat().st_size<=128*1024*1024,'Analysis exceeds audit byte budget')
    report=json.loads((output/'analysis.json').read_text())
    require(candidate.identity==completion['candidate_identity']==report['candidate_identity'],'Candidate/report identity mismatch')
    require(ModelingRequest.parse(read_json(output/'request.json')).identity==candidate.request_identity,'Request/candidate identity mismatch')
    print('Verified artifact integrity; acoustic acceptance and provenance claims require review.')


def audition(candidate_path,output,controls_path=None,pedals_path=None):
    from submediant.performance_model import Note
    from submediant.marimba_profile import response_frames
    from submediant.sonic_model import SonicModel
    from submediant.struck_string_keyboard import StruckStringKeyboardProfile
    candidate=InstrumentCandidate.parse(read_json(candidate_path));factory=get_injector(CandidateConfig()).inject(CandidateFactory)
    from submediant.instrument_description import parse_json,fields,canonical_json
    pedals = ()
    if pedals_path is not None:
        from submediant.piano_action import PianoPedal
        require(isinstance(candidate.model, StruckStringKeyboardProfile) and candidate.model.action is not None,
                'Piano pedals require a piano action profile')
        data = parse_json(read_json(pedals_path))
        require(isinstance(data,list) and len(data)<=512, 'Expected bounded piano pedal events')
        pedals = tuple(PianoPedal.parse(row) for row in data)
    if isinstance(candidate.model,SonicModel):
        notes=tuple(Note(f'n-{i}',i*18000,6000,n.pitch,.7,f'bar-{n.pitch}') for i,n in enumerate(candidate.model.notes))
        frames=max(n.start_frame+response_frames(row.response) for n,row in zip(notes,candidate.model.notes))
    elif isinstance(candidate.model, StruckStringKeyboardProfile):
        profile = candidate.model
        width = profile.high_pitch - profile.low_pitch
        # Separate registers, followed by an overlapping chord and key release.
        events = [(i * 18000, 12000, profile.low_pitch + width * step // 5, velocity)
                  for i, (step, velocity) in enumerate(((0, .72), (2, .34), (2, .9), (5, .72)))]
        chord = sorted({profile.low_pitch + width * step // 12 for step in (5, 6, 7, 8)})
        events.extend((72000 + i * 280, 36000 - i * 280, pitch, .65) for i, pitch in enumerate(chord))
        notes = tuple(Note(f'n-{i}', start, gate, pitch, velocity, f'key-{pitch}')
                      for i, (start, gate, pitch, velocity) in enumerate(events))
        keyboard = factory.create_audio_component(candidate, piano_pedals=pedals)
        frames = max(n.end_frame + keyboard.tail_frames(n.pitch) for n in notes)
        if pedals:
            frames = max(frames, max(p.frame for p in pedals) + keyboard.tail_frames(profile.low_pitch))
    else:
        notes=tuple(Note(f'n-{i}',i*36000,24000,p,.7,f'string-{i+1}') for i,p in enumerate(candidate.model.tuning))
        from submediant.guitar_candidate import GuitarPhysicsModel
        tail=candidate.model.release_frames+127 if isinstance(candidate.model,GuitarPhysicsModel) else factory.create_equipment_definition(candidate,candidate.id,candidate.id).tail_frames
        frames=max(n.end_frame for n in notes)+tail
    from submediant.sympathetic_resonance import ResonanceControl
    controls=[]
    if controls_path is not None:
        data=parse_json(read_json(controls_path));require(isinstance(data,list) and len(data)<=4096,'Expected bounded availability controls')
        for row in data:
            fields(row,('frame','voice','open'),'availability control');controls.append(ResonanceControl(**row))
    if candidate.resonance is not None:frames+=candidate.resonance.tail_frames
    require(frames<=24000*94,'Audition exceeds output budget')
    component=factory.create_audio_component(candidate,tuple(controls),piano_pedals=pedals)
    samples=component.process(notes,{},frames).outputs['out']
    wav_file(output,samples)
    print(json.dumps(dict(candidate_identity=candidate.identity,performance_identity=sha256(canonical_json(dict(candidate=candidate.identity,notes=[asdict(n) for n in notes],controls=[asdict(c) for c in controls],frames=frames,**({'piano_pedals':[asdict(p) for p in pedals]} if pedals else {}))).encode()).hexdigest(),frames=frames,peak=float(abs(samples).max()),wav_sha256=sha256(output.read_bytes()).hexdigest())))


def example(family,output):
    from submediant.bar_auto_modeler import ModelRequest,UNKNOWN
    from submediant.ukulele_profile import load_ukulele_profile
    if family == 'piano':
        from submediant.struck_string_keyboard import piano_profile
        request = ModelingRequest(
            'experimental-piano', 'Acoustic piano with hammer-excited stiff strings', piano_profile(),
            'Illustrative effective coefficients and standard 88-key compass. Physical dimensions and material properties are unknown.',
            'none', 'identity', 1)
        write_new(output, request.payload())
        print(output)
        return
    if family=='bar':
        hypothesis=ModelRequest(json.dumps(dict(format='submediant.bar-model-request',version=1,modelId='experimental-bar',
            physicalModel=dict(family='undercut-elastic-bar',boundary='free-free',shape=dict(depth_fraction=.58,span_fraction=.64,flat_fraction=.25),
                shapeEvidence=dict(unit='fraction',classification='authored-prior',source='Illustrative normalized undercut, not a measured specimen'),
                scalePolicy='declared-fundamental',unknownDimensions={key:None for key in UNKNOWN}),
            notes=[dict(pitch=p,fundamentalHz=440*2**((p-69)/12),frequencyEvidence='Authored equal-tempered anchor',reference=None) for p in (48,55,60)],
            initialAcoustics=dict(gains=[1,.02,.01],t60_seconds=[1.2,.4,.2],contact_tau_seconds=.0001,level=.1),
            initialEvidence='Illustrative effective acoustic prior',maxEvaluations=40)))
    else:hypothesis=load_ukulele_profile()
    request=ModelingRequest('experimental-'+family,'Standalone '+family+' hypothesis for audition',hypothesis,
        'Unknown physical dimensions. Normalized bar geometry is illustrative; string coefficients are the current effective ukulele starting point.',
        'none','identity',40)
    write_new(output,request.payload());print(output)


def seed(kind,output,candidate_path=None):
    resonance=None
    if kind=='marimba':
        from submediant.marimba_profile import load_marimba_profile
        profile=load_marimba_profile();hypothesis=profile.model;origin=profile.id+' / '+hypothesis.identity
    elif kind=='ukulele':
        from submediant.ukulele_profile import load_ukulele_profile
        hypothesis=load_ukulele_profile();origin='Current ukulele / '+hypothesis.identity
    elif kind=='cedar':
        from submediant.cedar_native import release_data
        from submediant.guitar_candidate import GuitarPhysicsModel
        from submediant.sympathetic_resonance import ResonanceProfile
        data=release_data();hypothesis=GuitarPhysicsModel.parse(data['model']);resonance=ResonanceProfile.parse(data['resonance']);origin='Accepted current physical Cedar '+data['source_candidate']
    elif kind=='guitar-physics':
        from submediant.guitar_candidate import GuitarPhysicsModel
        hypothesis=GuitarPhysicsModel();origin='Independent authored normalized string/pickup hypothesis, no Cedar coefficients'
    else:
        require(candidate_path is not None,'Candidate seed requires --candidate')
        candidate=InstrumentCandidate.parse(read_json(candidate_path));hypothesis=candidate.model;origin='Candidate '+candidate.identity
    request=ModelingRequest('seed-'+kind,'Snapshot of '+kind+' for independent modeling',hypothesis,
        'Inherited effective parameters from '+origin+'. Physical dimensions remain unknown; this does not reconstruct geometry.',
        'none','identity',40,resonance=resonance)
    write_new(output,request.payload());print(output)


def derive(base_path,overrides_path,output):
    request=ModelingRequest.parse(read_json(base_path))
    from submediant.instrument_description import parse_json
    derived=request.derive(parse_json(read_json(overrides_path)))
    write_new(output,derived.payload());print(output)


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='action',required=True)
    p=commands.add_parser('example');p.add_argument('family',choices=('bar','ukulele','piano'));p.add_argument('output',type=Path)
    p=commands.add_parser('seed');p.add_argument('kind',choices=('marimba','ukulele','candidate','cedar','guitar-physics'));p.add_argument('output',type=Path);p.add_argument('--candidate',type=Path)
    p=commands.add_parser('derive');p.add_argument('base',type=Path);p.add_argument('overrides',type=Path);p.add_argument('output',type=Path)
    p=commands.add_parser('validate');p.add_argument('request',type=Path)
    p=commands.add_parser('build');p.add_argument('request',type=Path);p.add_argument('output',type=Path);p.add_argument('--corpus',type=Path)
    p=commands.add_parser('audit');p.add_argument('output',type=Path)
    p=commands.add_parser('audition');p.add_argument('candidate',type=Path);p.add_argument('output',type=Path);p.add_argument('--resonance-controls',type=Path);p.add_argument('--piano-pedals',type=Path)
    p=commands.add_parser('from-template');p.add_argument('parent',type=Path);p.add_argument('derivation',type=Path);p.add_argument('output',type=Path);p.add_argument('--id',required=True);p.add_argument('--description',required=True);p.add_argument('--method',choices=('none','guitar-physics-grid-v1','ukulele-source-v1'),default='none')
    p=commands.add_parser('piano-score');p.add_argument('candidate',type=Path);p.add_argument('score',type=Path);p.add_argument('pedals',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--performance-mode',choices=('normal','non-expressive','awkward','goat'),default='normal')
    p=commands.add_parser('piano-action-study');p.add_argument('candidate',type=Path);p.add_argument('output',type=Path)
    p=commands.add_parser('audit-template');p.add_argument('bundle',type=Path)
    p=commands.add_parser('build-template');p.add_argument('bundle',type=Path);p.add_argument('output',type=Path);p.add_argument('--corpus',type=Path)
    args=parser.parse_args(argv)
    if args.action=='from-template':
        from scripts.template_requests import from_template
        from_template(args.parent,args.derivation,args.output,args.id,args.description,args.method)
    elif args.action=='audit-template':
        from scripts.template_requests import audit_template
        print(audit_template(args.bundle).identity)
    elif args.action=='build-template':
        from scripts.template_requests import build_template
        build_template(args.bundle,args.output,args.corpus)
    elif args.action=='piano-score':
        from scripts.piano_score import render_score
        from submediant.phrase_directions import PerformanceMode
        render_score(args.candidate,args.score,args.pedals,args.output,PerformanceMode(args.performance_mode))
    elif args.action=='piano-action-study':
        from scripts.piano_action_study import action_study
        action_study(args.candidate,args.output)
    elif args.action=='example':example(args.family,args.output)
    elif args.action=='seed':seed(args.kind,args.output,args.candidate)
    elif args.action=='derive':derive(args.base,args.overrides,args.output)
    elif args.action=='validate':
        request=ModelingRequest.parse(read_json(args.request));print(request.identity)
    elif args.action=='build':build(args.request,args.output,args.corpus)
    elif args.action=='audit':audit(args.output)
    else:audition(args.candidate,args.output,args.resonance_controls,args.piano_pedals)
