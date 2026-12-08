"""Bounded marimba transfer diagnostics and an original keyboard validation score."""
import argparse
from pathlib import Path
import subprocess
from hashlib import sha256
import json
import platform
import zipfile
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.sonic_model import digest,SonicModel
from scripts.auto_modeler import write_new,wav_file

ROOT=Path(__file__).resolve().parents[1]
SCORE_URL='https://www.mutopiaproject.org/ftp/BachJS/BWV846/wtk1-prelude1/wtk1-prelude1.ly'
SCORE_PATH=ROOT/'.env/data/marimba-validation-v1/wtk1-prelude1.ly'
OUTPUT=ROOT/'build/marimba-validation-v1'
DATA=ROOT/'.env/data/marimba-transfer-v1'
PROTOCOL=ROOT/'docs/inspiration/marimba-validation-v1.protocol.json'
GEOMETRY=ROOT/'build/marimba-geometry-v2'
HARMONY=ROOT/'tests/fixtures/marimba-authored-bars.json'


def inputs():
    import scipy
    protocol=json.loads(PROTOCOL.read_text())
    sources={name:sha256((DATA/name).read_bytes()).hexdigest() for name in protocol['sources']}
    require(sources==protocol['sources'],'Reference bytes changed')
    paths=sorted((ROOT/'src/submediant').rglob('*.py'))+[Path(__file__),ROOT/'scripts/instrument_study.py',ROOT/'scripts/auto_modeler.py']
    return dict(protocol=protocol,source_sha256=sources,
        request_template_sha256=sha256((ROOT/'.env/data/marimba-auto-modeler-v1/request.json').read_bytes()).hexdigest(),
        geometry_sha256=sha256((GEOMETRY/'fit.json').read_bytes()).hexdigest(),
        peaks_sha256=sha256((GEOMETRY/'peaks.json').read_bytes()).hexdigest(),
        code_sha256={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in paths},
        environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__))


def references():
    from submediant.marimba_reference import read_marimba_scale
    hits=[];sources=[]
    for name,pitch in (('C3B3',48),('C4B4',60)):
        notes,source=read_marimba_scale(DATA/f'Marimba.yarn.mf.{name}.aif',pitch);hits.extend(notes);sources.append(source)
    return hits,sources


def service():
    from submediant.register_bar_model import RegisterBarConfig,RegisterBarFitter
    return get_injector(RegisterBarConfig()).inject(RegisterBarFitter)


def fit():
    from submediant.bar_auto_modeler import ModelRequest
    from scripts.report_marimba_geometry import verify
    verify(GEOMETRY);registration=inputs();protocol=registration['protocol']
    OUTPUT.mkdir(parents=True,exist_ok=True)
    write_new(OUTPUT/'registration.json',registration)
    with zipfile.ZipFile(OUTPUT/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name in registration['code_sha256']:archive.write(ROOT/name,name)
    hits,sources=references()
    request=json.loads((ROOT/'.env/data/marimba-auto-modeler-v1/request.json').read_text())
    request['modelId']='marimba-register-diagnostic';request['initialAcoustics']=protocol['initialAcoustics']
    request['initialEvidence']='Authored initial coefficients specified before this conditional cross-pitch diagnostic.'
    request['notes']=[dict(pitch=h.pitch,fundamentalHz=h.measured_f0,frequencyEvidence='Measured source anchor; pitch is not predicted in this acoustic diagnostic.',reference=None) for h in hits]
    request=ModelRequest(json.dumps(request));engine=service()
    require(engine.options.max_nfev==protocol['maxNfevPerStart'] and engine.options.max_render_calls==protocol['actualTrainingRenderBudget'],'Protocol budget mismatch')
    result=engine.fit(request,{h.pitch:h.samples for h in hits},protocol['training'])
    require(inputs()==registration,'Inputs changed during training')
    document=dict(registration=registration,source_conversion=sources,request=request.data,fit=result,
        qualification='Post-exploration conditional acoustic cross-pitch diagnostic. Geometry and all recordings previously examined.')
    document['freeze_sha256']=digest(document);write_new(OUTPUT/'fit.json',document)
    print('Frozen training result '+document['freeze_sha256'])


def checked_fit():
    result=json.loads((OUTPUT/'fit.json').read_text());expected=result.pop('freeze_sha256')
    require(digest(result)==expected,'Training freeze changed');require(inputs()==result['registration'],'Study inputs changed')
    result['freeze_sha256']=expected;return result


def evaluate():
    from submediant.register_bar_model import RegisterBarLaw
    frozen=checked_fit();write_new(OUTPUT/'prediction-access.json',dict(freeze_sha256=frozen['freeze_sha256']))
    hits,_=references();training=set(frozen['fit']['training']);engine=service();ratios=frozen['fit']['geometry']['ratios'];rows={}
    for name,item in frozen['fit']['candidates'].items():
        law=RegisterBarLaw(**item['law'])
        rows[name]=dict(training=engine.evaluate(law,ratios,[h for h in hits if h.pitch in training]),
                       prediction=engine.evaluate(law,ratios,[h for h in hits if h.pitch not in training]))
        model=engine.model(law,ratios,frozen['freeze_sha256'],'marimba-'+name+'-law')
        with (OUTPUT/(name+'-model.json')).open('x') as out:out.write(model.to_json()+'\n')
        rows[name]['model_identity']=model.identity
    write_new(OUTPUT/'evaluation.json',dict(freeze_sha256=frozen['freeze_sha256'],candidates=rows,
        primary='register',qualification=frozen['qualification'],actual_metric_render_calls=48))
    print(json.dumps({name:{split:item[split]['mean_loss'] for split in ('training','prediction')} for name,item in rows.items()}))


def fourth_match(predicted,row):
    width=max(2.,predicted*(2**(50/1200)-1))
    candidates=sorted([p for p in row['stable'] if abs(p['hz']-predicted)<=width],key=lambda p:abs(p['hz']-predicted))
    nearest=min(row['stable'],key=lambda p:abs(p['hz']-predicted),default=None)
    status='not-observed';selected=None
    if candidates:
        selected=candidates[0]
        unresolved=any(0<abs(p['hz']-selected['hz'])<2*24000/3360 for p in row['early'])
        competing=any(p is not selected and p['relative_db']>=selected['relative_db']-6 for p in candidates)
        status='ambiguous' if unresolved or competing else 'candidate-match-not-mode-identification'
    return dict(predicted_hz=predicted,search_halfwidth_hz=width,status=status,candidates=candidates,
        nearest_stable_peak=nearest,nearest_error_cents=None if nearest is None else float(1200*np.log2(nearest['hz']/predicted)),
        selected_hz=None if selected is None else selected['hz'])


def resonances():
    from submediant.bar_geometry import FreeBarSolver,UndercutShape
    frozen=checked_fit();geometry=json.loads((GEOMETRY/'fit.json').read_text())
    peaks={r['pitch']:r for r in json.loads((GEOMETRY/'peaks.json').read_text())['notes']};rows=[]
    solver=service().modeler.solver
    for note in geometry['notes']:
        if 'fit' not in note:continue
        fundamental=note['modes'][0]['hz'];families=[]
        for fit in note['families'][1:]:
            shape=UndercutShape(**fit['best']['shape']);fine=solver.solve(shape,128,4);coarse=solver.solve(shape,64,4)
            mesh=float(1200*np.log2(fine.ratios[3]/coarse.ratios[3]))
            families.append(dict(flat_fraction=shape.flat_fraction,mesh_cents=mesh,mesh_qualified=abs(mesh)<3,
                **fourth_match(float(fine.ratios[3]*fundamental),peaks[note['pitch']])))
        matches={str(f['selected_hz']):[g['flat_fraction'] for g in families if g['selected_hz']==f['selected_hz']] for f in families if f['selected_hz'] is not None}
        rows.append(dict(pitch=note['pitch'],families=families,shared_peak_evidence=matches))
    write_new(OUTPUT/'fourth-mode.json',dict(freeze_sha256=frozen['freeze_sha256'],notes=rows,
        qualification='Unfitted fourth flexural-mode predictions against previously inventoried peaks. Search windows are heuristic; shared matches are not independent evidence. No geometry reselection. Missing modes do not falsify geometry without excitation/observability information.'))
    print(json.dumps([dict(pitch=r['pitch'],families=[dict(q=f['flat_fraction'],status=f['status'],error_cents=f['nearest_error_cents']) for f in r['families']]) for r in rows]))


def performance_wire(title,beats,notes):
    from submediant.phrase_directions import BeatClock
    return dict(format='submediant.performance',version=1,title=title,sampleRate=24000,tempoBpm=84,
        durationFrames=BeatClock(84).frame(beats),parts=[dict(id='marimba',family='percussion',notes=notes)])


def arrange():
    from submediant.phrase_directions import BeatClock
    from submediant.performance_model import MusicalSong
    harmony=json.loads(HARMONY.read_text());clock=BeatClock(84);notes=[];mapping=[]
    OUTPUT.mkdir(parents=True,exist_ok=True)
    if 'sourceSha256' in harmony:
        require(sha256(SCORE_PATH.read_bytes()).hexdigest()==harmony['sourceSha256'],'Inspected score changed')
    def strike(beat,pitch,velocity,voice,duration=.5):
        notes.append(dict(id='strike-'+str(len(notes)),startFrame=clock.frame(beat),durationFrames=clock.frame(beat+duration)-clock.frame(beat),pitch=pitch,velocity=float(velocity),voice=voice))
    for bar,source in enumerate(harmony['bars']+[[50,53,57,62,65],[55,59,62,65,67]]):
        lower=[48+p%12 for p in source[:2]];upper=[60+p%12 for p in source[2:]]
        mapping.append(dict(arrangementBar=bar+1,sourceBar=bar+1 if bar<16 and 'sourceSha256' in harmony else None,sourcePitches=source,
            lower=lower,upper=upper,octave_collisions=len(set(upper))<len(upper)))
        # Authored dynamic arch, not an inferred physical strike law.
        swell=.92+.08*np.sin(np.pi*(bar%8)/7)
        for step,index in enumerate((0,1,2,0,1,2,1,2)):
            strike(4*bar+step*.5,lower[step%2],float(.42*swell),'left')
            strike(4*bar+step*.5,upper[index],float((.67 if step in (0,4) else .60)*swell),'right')
    # Explicit new coda: alternating single-note roll, then sparse cadence.
    for i in range(16):strike(72+i*.25,60 if i%2==0 else 64,.42+.12*np.sin(np.pi*i/15),'left' if i%2==0 else 'right',.25)
    strike(76,48,.56,'left');strike(76,67,.64,'right')
    strike(76.5,52,.42,'left');strike(76.5,64,.56,'right')
    strike(77,48,.52,'left');strike(77,60,.62,'right')
    song=performance_wire(harmony['title'],80,notes);MusicalSong.from_dict(song)
    write_new(OUTPUT/'marimba-arrangement.json',song)
    write_new(OUTPUT/'arrangement-provenance.json',dict(source=harmony,barMapping=mapping,
        ending=dict(arrangementBars=[17,18,19,20],sourceBar=None,authored=True),master_gain=.55,
        arrangement_script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),harmony_sha256=sha256(HARMONY.read_bytes()).hexdigest()))
    notes=[]
    # Diagnostic attacks at0,1,2 seconds; rings expire before a true quiet gap.
    for i in range(3):strike(i*1.4,60,.6,'right',.5)
    for i in range(16):strike(12+i*.25,60 if i%2==0 else 64,.5,'left' if i%2==0 else 'right',.25)
    for i in range(4):
        strike(24+i,48,.5,'left');strike(24+i,67,.6,'right')
    diagnostic=performance_wire('Marimba repeated strikes, roll and two-note decay probe',36,notes)
    MusicalSong.from_dict(diagnostic);write_new(OUTPUT/'diagnostic-score.json',diagnostic)
    print('Wrote original marimba arrangement and explicit repeated-strike/roll/rest diagnostic.')


def render():
    from submediant.sonic_score import SonicScoreConfig,SonicScoreRenderer
    from submediant.performance_model import MusicalSong
    renderer=get_injector(SonicScoreConfig()).inject(SonicScoreRenderer);records=[]
    for name in ('constant','register'):
        model=SonicModel.parse((OUTPUT/(name+'-model.json')).read_text())
        for score_name in ('marimba-arrangement','diagnostic-score'):
            score_path=OUTPUT/(score_name+'.json');song=MusicalSong.load(score_path)
            rendered=renderer.render(model,song)
            repeated=renderer.render(SonicModel.parse(model.to_json()),song)
            require(np.array_equal(rendered.samples,repeated.samples),'Repeated model/score render changed')
            if score_name=='diagnostic-score':
                require(np.max(abs(rendered.samples[6*24000:8*24000]))==0,'Natural tails did not leave the declared silent interval')
            target=OUTPUT/(name+'-'+score_name+'.wav');wav_file(target,rendered.samples)
            records.append(dict(model=name,score=score_name,model_identity=model.identity,score_sha256=sha256(score_path.read_bytes()).hexdigest(),
                render_identity=rendered.render_identity,wav_sha256=sha256(target.read_bytes()).hexdigest(),frames=len(rendered.samples),
                peak=float(max(abs(rendered.samples))),max_simultaneous_rings=rendered.max_simultaneous_rings,prepared_pitches=rendered.prepared_pitches))
    paths=sorted((ROOT/'src/submediant').rglob('*.py'))+[Path(__file__),ROOT/'scripts/instrument_study.py',HARMONY]
    with zipfile.ZipFile(OUTPUT/'performance-source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:archive.write(path,str(path.relative_to(ROOT)))
    write_new(OUTPUT/'renders.json',dict(master_gain=.55,normalization='none',renders=records,
        code_sha256={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in paths}))
    print(json.dumps(records))


def fetch_score():
    SCORE_PATH.parent.mkdir(parents=True,exist_ok=True)
    if not SCORE_PATH.exists():
        data=subprocess.run(['curl','--fail','--location','--silent','--show-error','--max-time','60',
            '--max-filesize','1048576',SCORE_URL],check=True,capture_output=True).stdout
        if not 0<len(data)<=1048576:raise ValueError('Score exceeds bound')
        with SCORE_PATH.open('xb') as out:out.write(data)
    print(str(SCORE_PATH),sha256(SCORE_PATH.read_bytes()).hexdigest())


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('fetch-score','fit','evaluate','resonances','arrange','render'))
    args=parser.parse_args(argv)
    if args.action=='fetch-score':fetch_score()
    elif args.action=='fit':fit()
    elif args.action=='evaluate':evaluate()
    elif args.action=='resonances':resonances()
    elif args.action=='arrange':arrange()
    elif args.action=='render':render()


if __name__=='__main__':main()
