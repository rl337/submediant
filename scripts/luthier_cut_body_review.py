"""Read-only numerical sidecar for a completed cut-body audition."""
from pathlib import Path
import numpy as np
from scipy import linalg, signal, optimize
from scripts import luthier_cut_body_study as study
from scripts.urmp_phrase_study import save, digest
from submediant.luthier_fholes import FHoleShape
from submediant.luthier_geometry_body import CompiledGeometryBody, GeometryBodyOptions, GeometryBowedBody
from submediant.bowed_contact import parse_contact_candidate
from submediant.bowed_physics import definition
from submediant.instrument_description import canonical_json
from submediant.luthier_cut_body import response_error


def review(parent, out):
    study.prior.audit(parent)
    if out.exists(): raise ValueError('Preserve prior review')
    p=study.prior.protocol(parent,False); models=study.read(parent/'physical-models.json')
    out.mkdir(parents=True); compiler=study.compiler_for(p); shape=FHoleShape(**p['shape'])
    records={}; dense=np.geomspace(30,900,2000)
    for kind,name in (('uncut','stiff-control'),('f','f'),('circle','circle')):
        system=compiler.plate_solver.assemble(shape,kind,p['meshStepsM'][-1],p['areaReferenceM2'])
        r=compiler.reduce(system); raw=r.basis.T@(system.stiffness@r.basis)
        mass_error=float(np.max(abs(r.basis.T@(system.mass@r.basis)-np.eye(r.basis.shape[1]))))
        asymmetry=float(np.linalg.norm(raw-raw.T)/np.linalg.norm(raw))
        rebuilt,evidence=compiler.compile(r,models[name]['evidence']['conductanceM'])
        original=CompiledGeometryBody.parse(models[name]['compiled'])
        replay=response_error(rebuilt.transfer(dense),original.transfer(dense))
        if mass_error>1e-8 or asymmetry>1e-8 or replay['aggregate']>1e-8: raise ValueError('Reduction replay failed')
        hz=np.array(study.read(parent/('numerical-'+kind+'.json'))['checkpointsHz'])
        prediction=original.transfer(hz)
        analog=np.array(evidence['assembledHz']); mapped=24000/np.pi*np.arctan(np.pi*analog/24000)
        records[kind]=dict(rank=r.basis.shape[1],massOrthogonalityError=mass_error,rawStiffnessRelativeAsymmetry=asymmetry,
            minimumReducedStiffnessEigenvalue=float(linalg.eigvalsh(r.stiffness)[0]),
            staticPorts=r.static_ports.tolist(),staticNormalizedErrors=r.static_error.tolist(),
            rebuiltPressureError=replay,analogHz=analog.tolist(),mappedHz=mapped.tolist(),
            directCheckpointPredictionReal=prediction.real.tolist(),directCheckpointPredictionImag=prediction.imag.tolist())
        print('Reviewed',kind,'rank',r.basis.shape[1],'analog range',analog[[0,-1]],flush=True)
    peaks={}
    for name,payload in study.read(parent/'frozen.json').items():
        options=GeometryBodyOptions.parse(payload)
        candidate=study.read(parent/(name+'-candidate.json'))
        d=definition(parse_contact_candidate(canonical_json(candidate['model'])))
        body=GeometryBowedBody(d,options)
        points=list(np.linspace(0,12000,12001))
        if options.compiled:
            for row in options.compiled.filters:
                for pole in np.roots(row[3:]):
                    center=abs(np.angle(pole))*24000/(2*np.pi)
                    width=max(.01,-np.log(abs(pole))*24000/(2*np.pi))
                    points.extend(center+np.arange(-4,5)*width/2)
        hz=np.unique(np.clip(points,0,12000)); response=abs(body.transfer(hz));peak=float(response.max())
        for i in np.where((response[1:-1]>response[:-2])&(response[1:-1]>response[2:]))[0]+1:
            result=optimize.minimize_scalar(lambda f:-float(abs(body.transfer(np.array([f]))[0])),bounds=(hz[i-1],hz[i+1]),method='bounded')
            peak=max(peak,-float(result.fun))
        if not np.isfinite(peak) or peak>p['gates']['completeTransferPeak']:raise ValueError('Pole-neighborhood transfer guard failed')
        peaks[name]=peak
    responses={name:CompiledGeometryBody.parse(model['compiled']).transfer(dense) for name,model in models.items()}
    contrasts={name:response_error(responses[name],responses['f']) for name in ('circle','stiff-control','air-control')}
    executions=2*len(study.read(parent/'frozen.json'))+1
    render_inventory=[dict(arm=name,purpose=purpose) for name in study.read(parent/'frozen.json')
                      for purpose in ('whole native candidate','137-frame studio replay')]
    render_inventory.append(dict(arm='flat-counterfactual',purpose='timing-only native counterfactual'))
    preparation_inventory=['Historical dry-source preparation','Historical tagged-source preparation',
        'Historical original-expression WAV oracle','Original body-response stem preparation',
        'Inherited richer-body baseline preparation','Contact-free geometry baseline preparation']
    save(out/'review.json',dict(parent=str(parent.resolve()),parentCompleteHash=digest(parent/'complete.json'),
        sourceSha256={name:digest(Path(__file__).resolve().parents[1]/name) for name in
            ('scripts/luthier_cut_body_review.py','src/submediant/luthier_cut_body.py','src/submediant/luthier_geometry_body.py')},
        reductions=records,completeHybridPeaks=peaks,mechanismContrastsRelativeToF=contrasts,
        renderAccounting=dict(candidateExecutions=executions,preparationExecutions=6,totalExecutions=executions+6,
            registeredNativeBudget=p['budget']['nativeRenders'],
            totalWithinRegisteredBudget=executions+6<=p['budget']['nativeRenders'],
            originalProtocolHash=digest(parent/'protocol.json'),candidateInventory=render_inventory,preparationInventory=preparation_inventory,
            qualification='Operational protocol deviation: the initial protocol omitted six existing preparation/oracle executions from its budget. No added candidates, adaptive fitting or evaluation-driven changes. Numerical/replay passes do not establish budget compliance. Future registrations count and check preparation before any render.'),
        portErrorDefinition='L2 norm of (H_reduced-H_full)/sqrt(Hstatic_ii Hstatic_jj), divided by norm of H_full scaled the same way; uniform weights over all checkpoint and port-pair entries.',
        qualification='Numerical sidecar only, no model/gain changes, fitting, evaluation selection or source audio access. Compare mechanism contrasts with the separately reported mesh errors.'))
    study.prior.audit(parent);save(out/'complete.json',study.prior.pins(out))
