"""Open only registered evaluation clips after verifying all frozen hypotheses."""
import json,math,zipfile,urllib.parse
from pathlib import Path
from hashlib import sha256,sha1
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.instrument_candidate import InstrumentCandidate
from submediant.physical_modeler import ModelingRequest,ModelingCorpus,CorpusEntry,PhysicalModeler,PhysicalModelerConfig
from scripts.physical_modeler import audit,snapshot
from scripts.solid_guitar_study import ROOT,OUT,SOURCE,write,decode
from scripts.guitar_reference_sources import fetch_bytes,save_new
from scripts.auto_modeler import wav_file

METHOD_FILES=('src/submediant/guitar_candidate.py','src/submediant/guitar_modeling.py',
    'src/submediant/ukulele_calibration.py','src/submediant/instrument_timbre.py','scripts/cedar_guitar_study.py')
def checksum(path):return sha256(path.read_bytes()).hexdigest()


def verify_freeze(root=OUT,source=SOURCE):
    protocol=json.loads((root/'protocol.json').read_text());frozen=json.loads((root/'training-audition/freeze.json').read_text())
    require(checksum(root/'protocol.json')==frozen['protocol_sha256'],'Frozen protocol changed')
    require(set(frozen['paths'])=={'inherited','scratch'},'Expected both frozen paths')
    selected=[r for r in protocol['files'] if r['role']=='evaluation']
    require(len(selected)==6 and {(r['pitch'],r['take']) for r in selected}=={(p,t) for p in (45,57,69) for t in (1,2)},'Registered evaluation inventory changed')
    require(len({r['path'] for r in selected})==6,'Duplicate evaluation source')
    for name,pin in protocol['metadata_sha256'].items():
        path=(source/'metadata'/name).resolve();require(path.is_relative_to((source/'metadata').resolve()),'Invalid metadata path')
        require(checksum(path)==pin,'Pinned source metadata changed')
    service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);candidates={};pins={}
    for name in ('inherited','scratch'):
        folder=root/(name+'-fit');audit(folder)
        require(checksum(folder/'candidate.json')==frozen['paths'][name]['candidate_sha256'],'Frozen candidate changed')
        candidate=InstrumentCandidate.parse((folder/'candidate.json').read_text());service.factory.check(candidate)
        require(candidate.identity==frozen['paths'][name]['candidate_identity'],'Candidate identity differs from freeze')
        report=json.loads((folder/'analysis.json').read_text())
        require(all(r['entry']['role']=='train' for r in report['comparisons']) and len(report['comparisons'])==14,'Frozen gain was not training-only')
        gain=10**(-float(np.mean([r['candidate']['rms_error_db'] for r in report['comparisons']]))/20)
        require(math.isclose(gain,frozen['paths'][name]['training_gain'],rel_tol=1e-12,abs_tol=0),'Frozen training gain mismatch')
        for file in METHOD_FILES:require(checksum(ROOT/file)==report['code_sha256'][file],'Frozen scoring/render/decode implementation changed: '+file)
        request=ModelingRequest.parse((folder/'request.json').read_text())
        require(request.method=='guitar-physics-grid-v1' and request.observation=='identity','Unexpected frozen method')
        prior=InstrumentCandidate('solid-'+name+'-prior',request.hypothesis,request.identity,
            service.factory.runtime_identity(request.hypothesis),'Original prior from frozen request, not current defaults')
        candidates[name+'-fit']=candidate;candidates[name+'-prior']=prior
        pins[name]=dict(fit_completion_sha256=checksum(folder/'complete.json'),request_sha256=checksum(folder/'request.json'),
            fit_identity=candidate.identity,prior_identity=prior.identity,training_gain=gain)
    return protocol,frozen,candidates,pins


def evaluate():
    protocol,frozen,candidates,pins=verify_freeze();target=OUT/'evaluation'
    require(not target.exists(),'Evaluation already opened or attempted; preserve exposure history')
    source=snapshot();target.mkdir();(target/'models').mkdir();(target/'corpus').mkdir()
    for name,candidate in candidates.items():(target/'models'/(name+'.json')).write_text(candidate.to_json()+'\n')
    with zipfile.ZipFile(target/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,raw in source.items():archive.writestr(name,raw)
    selected=[r for r in protocol['files'] if r['role']=='evaluation']
    write(target/'opened.json',dict(protocol_sha256=checksum(OUT/'protocol.json'),training_freeze_sha256=checksum(OUT/'training-audition/freeze.json'),
        hypotheses=pins,models={name:checksum(target/'models'/(name+'.json')) for name in candidates},requested=selected,
        source_revision=protocol['source']['commit'],source_archive_sha256=checksum(target/'source.zip'),
        policy='Evaluation exposure begins before fetching. No optimizer, candidate reselection or threshold invented from results. Reserved groups remain unopened.'))
    inventory=[];entries=[]
    try:
        for row in selected:
            try:
                path=(SOURCE/'audio'/row['path']).resolve();require(path.is_relative_to((SOURCE/'audio').resolve()),'Invalid source path')
                url=f'https://raw.githubusercontent.com/{protocol["source"]["repository"]}/{protocol["source"]["commit"]}/'+urllib.parse.quote(row['path'])
                raw=path.read_bytes() if path.exists() else fetch_bytes(url,8000000)
                require(len(raw)==row['bytes'] and sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob'],'Source bytes differ from registration')
                save_new(path,raw);samples,metadata=decode(row,source_root=SOURCE)
                name=f'note-{row["pitch"]}-take-{row["take"]}';audio=target/'corpus'/(name+'.wav');wav_file(audio,samples,4)
                voice=max(i for i,pitch in enumerate((40,45,50,55,59,64),1) if pitch<=row['pitch'])
                entries.append(CorpusEntry(name,audio.name,checksum(audio),row['pitch'],f'string-{voice}',metadata['fundamental_hz'],'evaluation',
                    url,protocol['source']['license'],protocol['preprocessing'],'Registered pitch-group holdout; exposure recorded in opened.json'))
                inventory.append(dict(row,**metadata,status='accepted'));print(name,'qualified',flush=True)
            except Exception as error:
                inventory.append(dict(row,status='failed',error=str(error)));print(row['path'],str(error),flush=True)
        write(target/'inventory.json',inventory)
        require(len(entries)==6,'Qualification failed; primary evaluation incomplete, no silent replacement')
        corpus=ModelingCorpus(tuple(entries));write(target/'corpus/corpus.json',corpus.payload())
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);comparisons=[]
        for entry in entries:
            samples=service.reader.read(entry,target/'corpus',21600);scores={}
            for name,candidate in candidates.items():
                service.guitars.validate_entry(candidate.model,entry)
                scores[name]=service.guitars.measure(candidate.model,entry,samples)
            comparisons.append(dict(entry=entry.__dict__,comparisons=scores));print('evaluated',entry.id,flush=True)
        summary={name:dict(mean_loss=float(np.mean([r['comparisons'][name]['loss'] for r in comparisons])),
            mean_rms_error_db=float(np.mean([r['comparisons'][name]['rms_error_db'] for r in comparisons])),
            per_pitch={str(p):float(np.mean([r['comparisons'][name]['loss'] for r in comparisons if r['entry']['pitch']==p])) for p in (45,57,69)}) for name in candidates}
        for name in ('inherited','scratch'):
            summary[name+'-fit']['training_gain_corrected_rms_error_db']=summary[name+'-fit']['mean_rms_error_db']+20*math.log10(frozen['paths'][name]['training_gain'])
        verify_freeze();require(snapshot()==source,'Evaluation source changed during run')
        report=dict(summary=summary,comparisons=comparisons,coverage=dict(requested=6,qualified=6,pitch_groups=3),
            opened_sha256=checksum(target/'opened.json'),selection='none; frozen descriptive comparison',
            limitation='Two correlated takes at three unseen pitches of one specimen, not independent-instrument validation. No registered promotion threshold; neither candidate promoted. All shared timbre diagnostics included per note.')
        write(target/'report.json',report)
        files=[p for p in target.rglob('*') if p.is_file()]
        write(target/'complete.json',dict(status='complete',files={str(p.relative_to(target)):checksum(p) for p in files}))
        print(json.dumps(summary,indent=2),flush=True)
    except BaseException as error:
        write(target/'failed.json',dict(status='incomplete',error=str(error),requested=6,qualified=len(entries),inventory=inventory));raise
