"""Reconcile frozen ukulele evidence and extract an endpoint/body parent."""
import json,math
from pathlib import Path
from hashlib import sha256
from submediant.component_model import require
from submediant.instrument_description import canonical_json
from submediant.instrument_candidate import parse_ukulele_profile
from submediant.physics_templates import PhysicalModelTemplate,TemplateDerivation,ACOUSTIC_FAMILY,resolved_payload

ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads(path.read_text())
def checksum(path):return sha256(path.read_bytes()).hexdigest()


def reconcile(output):
    require(not output.exists(),'Preserve existing reconciliation')
    study=ROOT/'build/ukulele-fit-v1';transfer=ROOT/'build/ukulele-reference-expansion/transfer-v1'
    report=read(study/'report.json');selection=read(study/'selection.json');held=read(study/'test-results.json')
    for name,pin in report['provenance'].items():require(checksum(study/name)==pin,'Historical report evidence changed: '+name)
    require(read(study/'test-opened.json')['selectionSha256']==checksum(study/'selection.json'),'Selection changed after holdout exposure')
    require(selection['protocolSha256']==checksum(study/'protocol.json'),'Historical calibration protocol changed')
    results=read(transfer/'results.json');protocol=read(transfer/'protocol.json')
    require(results['protocolSha256']==checksum(transfer/'protocol.json'),'Transfer protocol changed')
    for name,pin in protocol['inputs'].items():require(checksum(transfer.parent/name)==pin,'Transfer metadata changed')
    native_path=ROOT/'src/submediant/data/ukulele/effective-v1.json';native=parse_ukulele_profile(read(native_path)['profile'])
    originals=[('native',native,native_path)];records={}
    for name in ('baseline','source-1','body-1'):
        path=study/(name+'.profile.json');require(checksum(path)==report['candidates'][name]['profileSha256'],'Exported profile changed: '+name)
        model=parse_ukulele_profile(read(path)['profile']);original=parse_ukulele_profile(selection['candidates'][name]['profile'])
        require(all(getattr(model,k)==getattr(original,k) for k in model.__dataclass_fields__ if k!='qualification'),'Qualified export altered audio parameters')
        mean=sum(r['loss'] for r in held['results'][name]['rows'])/len(held['results'][name]['rows'])
        require(math.isclose(mean,report['candidates'][name]['heldoutLoss'],rel_tol=1e-12),'Held-out report differs from raw rows')
        transfer_rows=[r['candidates'][name] for r in results['rows'] if r['status']=='ok' and r['candidates'][name]['status']=='ok']
        require(len(transfer_rows)==results['accepted']==16,'Transfer audit coverage changed')
        left=sum(r['leftLoss'] for r in transfer_rows)/len(transfer_rows)
        require(math.isclose(left,results['summary'][name]['leftLoss'],rel_tol=1e-12),'Transfer summary differs from slots')
        if name=='baseline':require(all(getattr(native,k)==getattr(original,k) for k in native.__dataclass_fields__),'Native ukulele differs from the historical prior')
        else:originals.append((name,model,path))
        records[name]=dict(profile_sha256=checksum(path),profile_identity=model.identity,
            evidence_basis='authored physical prior' if name=='baseline' else 'audio-calibrated effective parameters',
            historical_validation_selected=name==selection['selected'],heldout_loss=mean,transfer_left_loss=left,
            transfer_right_loss=results['summary'][name]['rightLoss'],
            deployment='native prior retained' if name=='baseline' else 'experimental; not promoted',
            conclusion='Selected body regression prevented promotion' if name=='body-1' else 'Post-hoc favorable alternative, not a newly selected winner' if name=='source-1' else 'Physics-based native prior, not a legacy recipe')
    shared={k:resolved_payload(native)[k] for k in ('tuning','frets','modes','force_scale','release_frames','body_frames')}
    require(all(all(resolved_payload(model)[k]==value for k,value in shared.items()) for name,model,path in originals),'Shared acoustic setup differs')
    parent=PhysicalModelTemplate('normalized-endpoint-body-string-v1',ACOUSTIC_FAMILY,canonical_json(shared),
        'Shared ukulele experiment configuration; endpoint-force proxy plus one-way body observation, not magnetic pickup parameters or measured geometry.')
    output.mkdir(parents=True);(output/'parent.json').write_text(parent.to_json()+'\n')
    for name,model,path in originals:
        child=TemplateDerivation(parent.identity,canonical_json({k:v for k,v in resolved_payload(model).items() if k not in shared}),
            'Exact existing profile reconstruction; status remains separate from template lineage',ACOUSTIC_FAMILY)
        resolved=child.resolve(parent);require(resolved==model,'Endpoint template changed profile')
        (output/(name+'-derivation.json')).write_text(child.to_json()+'\n')
        (output/(name+'-resolved.json')).write_text(canonical_json(resolved_payload(resolved))+'\n')
    pins={str(path.relative_to(ROOT)):checksum(path) for path in (native_path,study/'report.json',study/'selection.json',study/'test-results.json',transfer/'protocol.json',transfer/'results.json')}
    reconciliation=dict(parent_identity=parent.identity,profiles=records,evidence_pins=pins,native_change=False,
        decision='Retain current native physics prior. Do not promote the historical body fit or select source-1 using already exposed holdouts.',
        next_experiment='Register a comparison on still-unopened recording groups before any new fit or default replacement. Same-specimen validation does not identify physical dimensions.',
        limitation='Metadata/evidence reconciliation only, no new corpus audio opened. Historical licensing and unknown dimensions remain attached to original studies.')
    (output/'reconciliation.json').write_text(json.dumps(reconciliation,indent=2)+'\n')
    (output/'complete.json').write_text(json.dumps(dict(status='complete',files={p.name:checksum(p) for p in output.iterdir() if p.is_file()}),indent=2)+'\n')
    print(output/'reconciliation.json')
