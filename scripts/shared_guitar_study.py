"""Registered retrospective test of one pooled effective magnetic-string coefficient."""
import argparse,json,zipfile,platform
from pathlib import Path
from dataclasses import replace,asdict
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.guitar_modeling import PHYSICS_PARAMETERS
from submediant.shared_guitar_fit import fit_models,STEPS
from submediant.physical_modeler import PhysicalModeler,PhysicalModelerConfig,ModelingCorpus,CorpusEntry
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new

ROOT=Path(__file__).resolve().parents[1]
SOURCES=('cedar-two-path-v1','solid-guitar-v1')

def read(path):return json.loads(path.read_text())
def pin(path):return sha256(path.read_bytes()).hexdigest()
def mean_by_pitch(rows):
    pitches=sorted({p for p,v in rows})
    return float(np.mean([np.mean([v for p,v in rows if p==pitch]) for pitch in pitches]))
def starts():
    return [GuitarPhysicsModel(),GuitarPhysicsModel(pluck_fraction=.3,pickup_fraction=.28,pickup_width=.04,
        fundamental_t60_seconds=3.5,damping_slope=.025,electrical_tau_seconds=.0001)]

def register(out):
    require(not out.exists(),'Preserve experiment; choose a new directory')
    sources=[]
    for name in SOURCES:
        path=ROOT/'build'/name/'train-corpus/corpus.json';corpus=ModelingCorpus.parse(path.read_text())
        require(all(e.role=='train' for e in corpus.entries),'Only historically exposed training corpus allowed')
        pitches=sorted({e.pitch for e in corpus.entries});held=pitches[2::3]
        require(len(held)>=2 and len(pitches)-len(held)>=3,'Insufficient pitch groups')
        sources.append(dict(name=name,manifest=str(path.relative_to(ROOT)),sha256=pin(path),
            source_protocol=read(ROOT/'build'/name/'protocol.json')['source'],
            entries=[dict(asdict(e),study_role='retrospective-scoring' if e.pitch in held else 'fit') for e in corpus.entries]))
    all_hashes=[e['sha256'] for s in sources for e in s['entries']]
    require(len(all_hashes)==len(set(all_hashes)),'Duplicate recording across registered slots')
    code=snapshot()
    protocol=dict(format='submediant.shared-guitar-development',version=1,sources=sources,
        starts=[m.payload() for m in starts()],shared=['damping_slope'],bounds=PHYSICS_PARAMETERS,steps=STEPS,
        arms=['independent','shared'],coordinate_order='parameter declaration order, specimen order; negative then positive; strict improvement >1e-12',
        objective='Existing guitar feature squared residual; mean takes within pitch, pitches within specimen, then equal specimen mean. No gain fit.',
        selection='Minimum training loss among two authored starts per arm; first start wins ties. Both arms frozen before retrospective scoring.',
        split='Sorted unique original training pitches, zero-based indices 2,5,... retained for retrospective scoring; every take stays with pitch.',
        exposure='All clips previously exposed in historical studies. This new partition is retrospective development, not pristine validation. Original evaluation and reserved clips are not read.',
        interpretation='Pooled effective mode-index damping slope, not an identified material or absolute-frequency law. T60, pickup, excitation and short observation can compensate. Two specimens with correlated takes, not a population estimate.',
        promotion=False,code_sha256={n:sha256(b).hexdigest() for n,b in code.items()})
    out.mkdir(parents=True);write_new(out/'protocol.json',protocol)
    with zipfile.ZipFile(out/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,raw in code.items():z.writestr(name,raw)
    write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json'),source_sha256=pin(out/'source.zip')))
    print(out/'protocol.json',flush=True)

def checked(out):
    p=read(out/'protocol.json');r=read(out/'registered.json')
    require(pin(out/'protocol.json')==r['protocol_sha256'] and pin(out/'source.zip')==r['source_sha256'],'Registration changed')
    require({n:sha256(b).hexdigest() for n,b in snapshot().items()}==p['code_sha256'],'Source changed since registration')
    for s in p['sources']:require(pin(ROOT/s['manifest'])==s['sha256'],'Source corpus manifest changed')
    return p

def load_rows(service,source,role):
    result=[]
    for row in source['entries']:
        require(row['role']=='train','Only original training slots may enter this experiment')
        if row['study_role']!=role:continue
        entry=CorpusEntry(**{k:v for k,v in row.items() if k!='study_role'})
        samples=service.reader.read(entry,(ROOT/source['manifest']).parent,21600)
        service.guitars.validate_entry(GuitarPhysicsModel(),entry)
        result.append((entry,samples))
    require(result,'Empty registered subset');return result

def fit(out):
    p=checked(out);target=out/'fit';require(not target.exists() and not (out/'scoring').exists(),'Preserve prior fitting or scoring attempt');target.mkdir()
    write_new(target/'started.json',dict(protocol_sha256=pin(out/'protocol.json')))
    try:
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        datasets=[load_rows(service,s,'fit') for s in p['sources']]
        targets=[[service.guitars.features.measure(a,e.fundamental_hz)['vector'] for e,a in rows] for rows in datasets]
        render_calls=0
        def objective(index,model):
            nonlocal render_calls
            losses=[]
            for (entry,_),reference in zip(datasets[index],targets[index]):
                audio=service.guitars.factory.render_note(model,entry.pitch,entry.voice);render_calls+=1
                delta=service.guitars.features.measure(audio,entry.fundamental_hz)['vector']-reference
                losses.append((entry.pitch,float(delta@delta)))
            return mean_by_pitch(losses)
        arms={}
        for arm in p['arms']:
            runs=[]
            for number,payload in enumerate(p['starts']):
                start=GuitarPhysicsModel.parse(payload);before=render_calls
                models,report=fit_models((start,start),objective,arm=='shared')
                runs.append(dict(start=number,models=[m.payload() for m in models],report=report,render_calls=render_calls-before))
                print(arm,number,report['loss'],flush=True)
            selected=min(range(len(runs)),key=lambda i:runs[i]['report']['loss'])
            arms[arm]=dict(selected_start=selected,runs=runs,models=runs[selected]['models'])
        shared=tuple(GuitarPhysicsModel.parse(m) for m in arms['shared']['models'])
        # Same concrete models are valid members of the unconstrained space.
        replay=sum(objective(i,m) for i,m in enumerate(shared))/2
        shared_loss=arms['shared']['runs'][arms['shared']['selected_start']]['report']['loss']
        require(abs(replay-shared_loss)<1e-12,'Nested independent replay changed shared predictions')
        independent_loss=arms['independent']['runs'][arms['independent']['selected_start']]['report']['loss']
        checked(out)
        for source in p['sources']:load_rows(service,source,'fit')
        import scipy
        write_new(target/'frozen.json',dict(protocol_sha256=pin(out/'protocol.json'),arms=arms,total_render_calls=render_calls,
            nesting_replay_loss=replay,independent_minus_shared_training_loss=independent_loss-replay,independent_search_gap=max(0,independent_loss-replay),
            environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),
            runtime_identity=service.guitars.factory.implementation_identity(shared[0]),
            qualification='Any independent loss above shared is optimizer limitation; shared feasible in independent space. No scoring rows opened by this fitting stage.'))
        write_new(target/'complete.json',dict(status='complete',frozen_sha256=pin(target/'frozen.json'),started_sha256=pin(target/'started.json')))
    except BaseException as error:
        write_new(target/'failed.json',dict(error=str(error)));raise

def score(out):
    p=checked(out);frozen=out/'fit/frozen.json';freeze_pin=read(out/'fit/complete.json')['frozen_sha256']
    require(pin(frozen)==freeze_pin,'Frozen fits changed');f=read(frozen)
    target=out/'scoring';require(not target.exists(),'Preserve scoring attempt');target.mkdir()
    write_new(target/'opened.json',dict(frozen_sha256=freeze_pin,protocol_sha256=pin(out/'protocol.json'),exposure=p['exposure']))
    try:
        service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);rows=[]
        for index,source in enumerate(p['sources']):
            data=load_rows(service,source,'retrospective-scoring')
            for entry,audio in data:
                comparisons={}
                for arm in p['arms']:
                    model=GuitarPhysicsModel.parse(f['arms'][arm]['models'][index])
                    comparisons[arm]=service.guitars.measure(model,entry,audio)
                rows.append(dict(specimen=source['name'],entry=asdict(entry),comparisons=comparisons))
        summary={}
        for source in p['sources']:
            selected=[r for r in rows if r['specimen']==source['name']]
            summary[source['name']]={arm:mean_by_pitch([(r['entry']['pitch'],r['comparisons'][arm]['loss']) for r in selected]) for arm in p['arms']}
        checked(out);require(pin(frozen)==freeze_pin,'Fits changed during scoring')
        for source in p['sources']:load_rows(service,source,'retrospective-scoring')
        write_new(target/'report.json',dict(summary=summary,rows=rows,exposure=p['exposure'],interpretation=p['interpretation'],promotion=False))
        write_new(target/'complete.json',dict(status='complete',files={n:pin(target/n) for n in ('opened.json','report.json')}))
        print(json.dumps(summary,indent=2),flush=True)
    except BaseException as error:
        write_new(target/'failed.json',dict(error=str(error)));raise

def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('register','fit','score'));parser.add_argument('output',type=Path)
    args=parser.parse_args(argv)
    if args.action=='register':register(args.output)
    elif args.action=='fit':fit(args.output)
    else:score(args.output)
