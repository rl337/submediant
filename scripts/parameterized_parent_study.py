"""Extract supported parameterized parents and verify the guitar correction."""
import json,platform,zipfile
from pathlib import Path
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.instrument_description import parse_json
from submediant.parameterized_parents import extract_parameterized
from submediant.physics_templates import resolved_payload
from submediant.instrument_candidate import InstrumentCandidate
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.physical_modeler import PhysicalModeler,PhysicalModelerConfig
from scripts.auto_modeler import write_new
from scripts.physical_modeler import snapshot
from scripts.shared_guitar_study import load_rows,mean_by_pitch


def pin(path):return sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())
def write_extraction(out,models):
    parent,children=extract_parameterized(models,'parameterized-physics-parent-v1')
    write_new(out/'parent.json',parse_json(parent.to_json()))
    for i,child in enumerate(children):
        write_new(out/f'leaf-{i}.json',child.payload())
        write_new(out/f'resolved-{i}.json',resolved_payload(child.resolve(parent)))
    return parent,children

def parameterize(paths,out):
    input_bytes=[p.read_bytes() for p in paths]
    input_pins=[sha256(raw).hexdigest() for raw in input_bytes]
    candidates=[InstrumentCandidate.parse(raw.decode('utf8')) for raw in input_bytes]
    require(all(c.resonance is None for c in candidates),'Candidate resonance requires an explicit extraction adapter')
    from submediant.instrument_candidate import CandidateFactory,CandidateConfig
    factory=get_injector(CandidateConfig()).inject(CandidateFactory)
    require(all(c.runtime_identity==factory.runtime_identity(c.model) for c in candidates),'Unsupported candidate runtime for extraction')
    models=tuple(c.model for c in candidates)
    # Validate all families before claiming the output directory.
    extract_parameterized(models,'parameterized-physics-parent-v1')
    require(not out.exists(),'Preserve existing extraction');out.mkdir(parents=True)
    try:
        write_extraction(out,models)
        write_new(out/'evidence.json',dict(scope='Exact profile resolution; audio parity requires separate rendering verification',
            sources=[dict(path=str(p),sha256=digest,candidate_identity=c.identity,runtime_identity=c.runtime_identity) for p,c,digest in zip(paths,candidates,input_pins)],
            method='parameterized-parent-extraction-v1',render_verified=False))
        require(all(pin(p)==digest for p,digest in zip(paths,input_pins)),'Candidate changed during extraction')
        write_new(out/'complete.json',dict(status='complete',files={p.name:pin(p) for p in out.iterdir()}))
    except BaseException as error:
        write_new(out/'failed.json',dict(error=str(error)));raise
    print(out/'complete.json')

def verify(study,out):
    # Verify immutable historical records, not equality to today's entire source tree.
    inputs=[study/'protocol.json',study/'source.zip',study/'registered.json',study/'fit/frozen.json',study/'fit/complete.json',study/'scoring/report.json',study/'scoring/complete.json']
    pins={str(p):pin(p) for p in inputs}
    protocol=read(study/'protocol.json');registration=read(study/'registered.json')
    require(pin(study/'protocol.json')==registration['protocol_sha256'] and pin(study/'source.zip')==registration['source_sha256'],'Historical registration changed')
    frozen=read(study/'fit/frozen.json')
    require(pin(study/'fit/frozen.json')==read(study/'fit/complete.json')['frozen_sha256'] and frozen['protocol_sha256']==registration['protocol_sha256'],'Historical fit changed')
    for name,digest in read(study/'scoring/complete.json')['files'].items():
        require(name in ('opened.json','report.json') and pin(study/'scoring'/name)==digest,'Historical scoring changed')
    require(set(read(study/'scoring/complete.json')['files'])=={'opened.json','report.json'},'Incomplete historical scoring')
    opening=read(study/'scoring/opened.json')
    require(opening['frozen_sha256']==pin(study/'fit/frozen.json') and opening['protocol_sha256']==pin(study/'protocol.json'),'Historical scoring uses different freeze')
    current=snapshot()
    # The new extraction is different; the original synthesis/analysis path must not be.
    for name,digest in protocol['code_sha256'].items():
        if name.startswith('src/submediant/'):
            require(name in current and sha256(current[name]).hexdigest()==digest,'Historical runtime/analysis code changed: '+name)
    import scipy
    environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__)
    require(environment==frozen['environment'],'Historical numerical environment changed')
    models=tuple(GuitarPhysicsModel.parse(m) for m in frozen['arms']['independent']['models'])
    extract_parameterized(models,'parameterized-physics-parent-v1')
    require(not out.exists(),'Preserve existing verification');out.mkdir(parents=True)
    try:
        parent,children=write_extraction(out,models)
        with zipfile.ZipFile(out/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,raw in current.items():z.writestr(name,raw)
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        require(json.loads(json.dumps(service.guitars.factory.implementation_identity(models[0])))==frozen['runtime_identity'],'Historical renderer identity changed')
        old=read(study/'scoring/report.json');rows=[];float_pins=[]
        expected={(r['specimen'],r['entry']['id']):r for r in old['rows']}
        seen=set()
        for i,source in enumerate(protocol['sources']):
            from scripts.shared_guitar_study import ROOT
            require(pin(ROOT/source['manifest'])==source['sha256'],'Historical corpus manifest changed')
            resolved=children[i].resolve(parent)
            for role in ('fit','retrospective-scoring'):
                for entry,samples in load_rows(service,source,role):
                    original=service.guitars.factory.render_note(models[i],entry.pitch,entry.voice)
                    restored=service.guitars.factory.render_note(resolved,entry.pitch,entry.voice)
                    require(np.array_equal(original,restored),'Parameterized parent changed floating rendering')
                    require(np.array_equal(np.rint(original*32767).astype('<i2'),np.rint(restored*32767).astype('<i2')),'PCM changed')
                    float_pins.append(dict(specimen=source['name'],id=entry.id,role=role,float64le_sha256=sha256(restored.astype('<f8').tobytes()).hexdigest()))
                    if role=='retrospective-scoring':
                        key=(source['name'],entry.id);seen.add(key)
                        require(key in expected and expected[key]['entry']['sha256']==entry.sha256,'Scoring inventory drift')
                        actual=service.guitars.measure(resolved,entry,samples)
                        require(actual==expected[key]['comparisons']['independent'],'Historical diagnostics changed')
                        rows.append(dict(specimen=source['name'],id=entry.id,pitch=entry.pitch,reference_loss=actual['loss'],parent_induced_loss_delta=0))
        require(seen==set(expected),'Incomplete historical score replay')
        for source in protocol['sources']:
            require(pin(ROOT/source['manifest'])==source['sha256'],'Corpus changed during verification')
            for role in ('fit','retrospective-scoring'):load_rows(service,source,role)
        require(snapshot()==current and all(pin(Path(p))==digest for p,digest in pins.items()),'Inputs changed during verification')
        summary={s['name']:mean_by_pitch([(r['pitch'],r['reference_loss']) for r in rows if r['specimen']==s['name']]) for s in protocol['sources']}
        write_new(out/'report.json',dict(method='parameterized-parent-extraction-v1',historical_inputs=pins,environment=environment,
            structural_model_equality=True,current_float_and_pcm_equality=True,historical_diagnostics_equal=True,
            parent_induced_loss_delta=0,reference_loss=summary,rows=rows,render_pins=float_pins,
            coefficients=[dict(damping_slope=m.damping_slope,fundamental_t60_seconds=m.fundamental_t60_seconds) for m in models],
            scope='Replaces the experimental tied constraint with complete independent leaf bindings. Reference mismatch remains; no native default changed, no refit, no new generalization claim.'))
        write_new(out/'complete.json',dict(status='complete',files={p.name:pin(p) for p in out.iterdir()}))
        print(json.dumps(dict(parent_induced_loss_delta=0,reference_loss=summary,verified_renders=len(float_pins)),indent=2))
    except BaseException as error:
        write_new(out/'failed.json',dict(error=str(error)));raise
