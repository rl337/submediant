"""Prospective solid-body study: pinned Emily DI samples, no evaluation leakage."""
import argparse,json,re
from pathlib import Path
from hashlib import sha256,sha1
import urllib.parse
from dataclasses import replace
from submediant.component_model import require
from submediant.physical_modeler import ModelingRequest,ModelingCorpus,CorpusEntry
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.cedar_native import release_data
from scripts.guitar_reference_sources import DATA,fetch_bytes,save_new
from scripts.cedar_guitar_study import write,decode
from scripts.auto_modeler import wav_file
from scripts.physical_modeler import build
ROOT=Path(__file__).resolve().parents[1];SOURCE=DATA/'emily';OUT=ROOT/'build/solid-guitar-v1'
SPLITS={'train':(42,48,54,60,66,72,78),'evaluation':(45,57,69),'reserved':(51,63,75)}

def rows():
    text=(SOURCE/'metadata/emily_clean.sfz').read_text();group={};result=[]
    for section in re.finditer(r'<(group|region)>(.*?)(?=<|\Z)',text,re.S):
        kind,body=section.groups()
        if kind=='group':group={k:int(v) for k,v in re.findall(r'\b(pitch_keycenter|key|lovel|hivel)=(\d+)',body)}
        else:
            match=re.search(r'sample=([^\r\n]+)',body)
            if not match:continue
            path=match.group(1).strip().replace('\\','/')
            take=re.search(r'_mf_rr([12])\.wav$',path);pitch=group.get('pitch_keycenter',60)
            role=next((role for role,ps in SPLITS.items() if pitch in ps),None)
            if take and role:result.append(dict(path=path,pitch=pitch,take=int(take.group(1)),role=role,velocity_range=[group.get('lovel',0),group.get('hivel',127)]))
    require(len(result)==26 and len({r['path'] for r in result})==26,'Unexpected Emily selection; inspect metadata before registration')
    return sorted(result,key=lambda r:(r['pitch'],r['take']))

def register():
    require(not OUT.exists(),'Preserve registered protocol')
    cat=json.loads((SOURCE/'catalog.json').read_text());index={e['path']:e for e in cat['files']}
    selected=[dict(row,bytes=index[row['path']]['bytes'],git_blob=index[row['path']]['git_blob']) for row in rows()]
    protocol=dict(format='submediant.solid-guitar-study',version=1,files=selected,splits=SPLITS,
        source=dict(repository=cat['repository'],commit=cat['commit'],license='CC0-1.0 pinned LICENSE; creator free-sample license declaration',
        documentation='https://github.com/sfzinstruments/karoryfer.emilyguitar',instrument='Epiphone Emily the Strange (SG family); model identity from creator; specimen geometry unmeasured',
        strings='Creator reports dAddario Chromes flatwounds, 11 gauge; do not reuse roundwound roughness',chain='Direct, both pickups, all knobs ten; interface and exact pickup transfer unmeasured'),
        metadata_sha256={e['path']:e['sha256'] for e in cat['metadata']},
        preprocessing='Reuse Cedar bounded mono44100 PCM24 decoding, resample80/147 to24k,1% earlypeak onset,900ms prefix,no normalization/filter; FFT and independent ACF pitch gates within50cents.',
        training='mf velocity81–120; takes1/2 grouped by pitch. Start separately from accepted Cedar tonal profile and independent physics prior; handling and weak coupling omitted from both fits because corpus does not identify them.',
        objective='Existing five-window 11 absolute + 11 note-relative energy bands, seven temporal shares; pitch/RMS/brightness/decay independently reported.',
        search='guitar-physics-grid-v1;160 trial cap per path, fixed schedule; strict train improvements only. No optimizer convergence claim.',
        evaluation='Freeze both paths and training-only gain before any evaluation download/decode; reserve remaining pitch groups and take3. No evaluation tuning or candidate reselection.',
        limits='One specimen, correlated round robins. Both-pickup observation currently approximated by one effective aperture; no recovered geometry, wood, impedance or exact hardware position. Solid-body classification follows model identity; verify manufacturer provenance before any dimensional claims.')
    OUT.mkdir();write(OUT/'protocol.json',protocol)
    inherited=replace(GuitarPhysicsModel.parse(release_data()['model']),handling=None)
    for name,model in (('inherited',inherited),('scratch',GuitarPhysicsModel())):
        request=ModelingRequest('solid-'+name,'Emily DI / '+name,model,protocol['limits'],'guitar-physics-grid-v1','identity',40)
        write(OUT/(name+'-request.json'),request.payload())
    print(OUT/'protocol.json',flush=True)

def prepare():
    p=json.loads((OUT/'protocol.json').read_text());target=OUT/'train-corpus';require(not target.exists(),'Preserve corpus audit');target.mkdir()
    inventory=[];entries=[]
    for row in p['files']:
        if row['role']!='train':continue
        path=SOURCE/'audio'/row['path'];url=f'https://raw.githubusercontent.com/{p["source"]["repository"]}/{p["source"]["commit"]}/'+urllib.parse.quote(row['path'])
        raw=path.read_bytes() if path.exists() else fetch_bytes(url,8000000)
        require(len(raw)==row['bytes'] and sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob'],'Source bytes changed');save_new(path,raw)
        try:
            samples,metadata=decode(row,source_root=SOURCE);name=f'note-{row["pitch"]}-take-{row["take"]}'
            audio=target/(name+'.wav');wav_file(audio,samples,4)
            voice=max(i for i,pitch in enumerate((40,45,50,55,59,64),1) if pitch<=row['pitch'])
            entries.append(CorpusEntry(name,audio.name,sha256(audio.read_bytes()).hexdigest(),row['pitch'],f'string-{voice}',metadata['fundamental_hz'],'train',url,p['source']['license'],p['preprocessing'],'Registered whole-pitch training group'))
            inventory.append(dict(row,**metadata,status='accepted'));print(name,'accepted',flush=True)
        except Exception as error:inventory.append(dict(row,status='rejected',error=str(error)));print(row['path'],str(error),flush=True)
    write(target/'inventory.json',inventory)
    require(len(entries)==len(inventory),'Qualification failed; no silent replacement or fit')
    write(target/'corpus.json',ModelingCorpus(tuple(entries)).payload())

def audition():
    import numpy as np
    from pyiv import get_injector
    from submediant.instrument_candidate import CandidateFactory,CandidateConfig,InstrumentCandidate
    from submediant.performance_model import Note
    from scripts.physical_modeler import audit
    target=OUT/'training-audition';require(not target.exists(),'Preserve training audition')
    phrase=json.loads((ROOT/'build/cedar-two-path-v1/extended-phrase/manifest.json').read_text())
    notes=tuple(Note(**n) for n in phrase['notes']);factory=get_injector(CandidateConfig()).inject(CandidateFactory)
    rows={};signals={}
    for name in ('inherited','scratch'):
        folder=OUT/(name+'-fit');audit(folder)
        candidate=InstrumentCandidate.parse((folder/'candidate.json').read_text())
        report=json.loads((folder/'analysis.json').read_text());fit=report['fit']
        gain=10**(-float(np.mean([r['candidate']['rms_error_db'] for r in report['comparisons']]))/20)
        signals[name]=factory.create_audio_component(candidate).process(notes,{},phrase['frames']).outputs['out']*gain
        rows[name]=dict(candidate_identity=candidate.identity,candidate_sha256=sha256((folder/'candidate.json').read_bytes()).hexdigest(),
            baseline_loss=fit['baseline_loss'],training_loss=fit['selected_training_loss'],training_gain=gain,
            actual_trials=fit['actual_candidate_evaluations'],termination=fit['termination'],bound_contacts=fit['bound_contacts'])
    common=min(1,.9/max(float(abs(a).max()) for a in signals.values()))
    target.mkdir()
    for name,signal in signals.items():wav_file(target/(name+'.wav'),signal*common,4)
    write(target/'freeze.json',dict(paths=rows,common_listening_attenuation=common,notes=phrase['notes'],frames=phrase['frames'],
        protocol_sha256=sha256((OUT/'protocol.json').read_bytes()).hexdigest(),
        evaluation_opened=False,reserved_opened=False,
        limitation='Training-only comparison. Same phrase, per-path training-only RMS gain and common final attenuation. Both aperture widths reached lower bound; no dimension inference or promotion. Both candidates remain frozen for future evaluation.'))
    print(json.dumps(rows,indent=2),flush=True)


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('register');sub.add_parser('prepare');sub.add_parser('audition');sub.add_parser('evaluate');p=sub.add_parser('fit');p.add_argument('path',choices=('inherited','scratch'))
    a=parser.parse_args(argv)
    if a.action=='register':register()
    elif a.action=='prepare':prepare()
    elif a.action=='audition':audition()
    elif a.action=='evaluate':
        from scripts.solid_guitar_evaluation import evaluate
        evaluate()
    else:build(OUT/(a.path+'-request.json'),OUT/(a.path+'-fit'),OUT/'train-corpus/corpus.json')
