"""Create and verify pinned-template request bundles before ordinary modeling."""
from pathlib import Path
from hashlib import sha256
import shutil
from submediant.component_model import require
from submediant.instrument_description import parse_json,canonical_json,fields
from submediant.physics_templates import PhysicalModelTemplate,TemplateDerivation,resolved_payload
from submediant.physical_modeler import ModelingRequest
from scripts.auto_modeler import read_json,write_new

def hypothesis(model):
    from submediant.bar_templates import ResolvedBarTemplate
    return model.modeling_hypothesis() if isinstance(model,ResolvedBarTemplate) else model

FILES=('parent.json','derivation.json','request.json','origin.json')
def checksum(path):return sha256(path.read_bytes()).hexdigest()


def from_template(parent_path,derivation_path,output,id,description,method='none'):
    parent=PhysicalModelTemplate.parse(read_json(parent_path));derivation=TemplateDerivation.parse(read_json(derivation_path))
    model=derivation.resolve(parent)
    request=ModelingRequest(id,description,hypothesis(model),
        'Resolved physical template '+parent.identity+'; derivation '+sha256(derivation.to_json().encode()).hexdigest()+
        '. Template lineage requires bundle audit. Effective parameters do not identify physical dimensions.',method,'identity',40)
    require(not output.exists(),'Preserve existing template request bundle')
    origin=dict(parent_identity=parent.identity,derivation_sha256=sha256(derivation.to_json().encode()).hexdigest(),
        resolved_profile_sha256=sha256(canonical_json(resolved_payload(model)).encode()).hexdigest(),request_identity=request.identity)
    output.mkdir(parents=True)
    write_new(output/'parent.json',parse_json(parent.to_json()))
    write_new(output/'derivation.json',derivation.payload())
    write_new(output/'request.json',request.payload());write_new(output/'origin.json',origin)
    write_new(output/'complete.json',dict(format='submediant.template-request-bundle',version=1,status='complete',files={n:checksum(output/n) for n in FILES}))
    audit_template(output);print(output/'request.json')


def audit_template(output):
    completion=parse_json(read_json(output/'complete.json'))
    fields(completion,('format','version','status','files'),'template bundle completion')
    require(completion['format']=='submediant.template-request-bundle' and type(completion['version']) is int and completion['version']==1 and completion['status']=='complete','Incomplete template bundle')
    require(isinstance(completion['files'],dict) and set(completion['files'])==set(FILES),'Invalid template bundle inventory')
    for name in FILES:
        require((output/name).is_file() and (output/name).stat().st_size<=1_000_000,'Missing or oversized bundle file')
        require(checksum(output/name)==completion['files'][name],'Template bundle bytes changed: '+name)
    parent=PhysicalModelTemplate.parse(read_json(output/'parent.json'));derivation=TemplateDerivation.parse(read_json(output/'derivation.json'))
    model=derivation.resolve(parent);request=ModelingRequest.parse(read_json(output/'request.json'))
    require(request.hypothesis==hypothesis(model),'Template replay differs from request hypothesis')
    origin=parse_json(read_json(output/'origin.json'))
    expected=dict(parent_identity=parent.identity,derivation_sha256=sha256(derivation.to_json().encode()).hexdigest(),
        resolved_profile_sha256=sha256(canonical_json(resolved_payload(model)).encode()).hexdigest(),request_identity=request.identity)
    require(origin==expected,'Template origin/request identity mismatch')
    return request


def build_template(bundle,output,corpus=None):
    from scripts.physical_modeler import build
    request=audit_template(bundle);pin=checksum(bundle/'complete.json')
    require(not output.exists(),'Preserve existing template build');output.mkdir(parents=True)
    try:
        (output/'template').mkdir()
        for name in (*FILES,'complete.json'):shutil.copyfile(bundle/name,output/'template'/name)
        require(checksum(output/'template/complete.json')==pin,'Bundle changed during copy')
        audit_template(output/'template')
        build(output/'template/request.json',output/'model',corpus)
        audit_template(output/'template')
        write_new(output/'complete.json',dict(format='submediant.verified-template-build',version=1,status='complete',
            request_identity=request.identity,template_completion_sha256=pin,model_completion_sha256=checksum(output/'model/complete.json')))
    except BaseException as error:
        write_new(output/'failed.json',dict(status='incomplete',error=str(error)));raise
