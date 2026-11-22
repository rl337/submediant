"""Exploratory effective-geometry study on previously examined marimba notes."""
import json
from pathlib import Path
from hashlib import sha256
import numpy as np
import math
from itertools import product
from scipy.signal import find_peaks
from submediant.component_model import RATE,require
from submediant.marimba_reference import read_marimba_scale

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'build/marimba-geometry-v2'
DATA=ROOT/'.env/data/marimba-transfer-v1'


def peaks(samples,first,last):
    values=samples[first:last];values=values-values.mean()
    magnitude=np.abs(np.fft.rfft(values*np.hanning(len(values)),n=65536))
    hz=np.fft.rfftfreq(65536,1/RATE)
    db=20*np.log10(np.maximum(magnitude,1e-15)/max(magnitude.max(),1e-15))
    indices,_=find_peaks(db,height=-65,distance=20)
    result=[]
    for index in indices:
        if not 80<hz[index]<10000:continue
        distance=np.abs(hz-hz[index]);floor=np.median(db[(distance>20)&(distance<70)])
        if db[index]-floor<12:continue
        # Quadratic interpolation is for locating a peak, not extra resolution.
        a,b,c=db[index-1:index+2];offset=.5*(a-c)/(a-2*b+c)
        frequency=float((index+offset)*RATE/65536)
        result.append(dict(hz=frequency,relative_db=float(db[index]),local_contrast_db=float(db[index]-floor)))
    return sorted(result,key=lambda p:p['hz'])


def inspect():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    rows=[];sources=[]
    for register,first in (('C3B3',48),('C4B4',60)):
        path=DATA/f'Marimba.yarn.mf.{register}.aif'
        hits,source=read_marimba_scale(path,first);sources.append(source)
        for hit in hits:
            early=peaks(hit.samples,240,3600);later=peaks(hit.samples,960,7200)
            stable=[]
            for p in early:
                nearest=min(later,key=lambda q:abs(q['hz']-p['hz']),default=None)
                if nearest and abs(nearest['hz']-p['hz'])<=max(3,p['hz']*.005):
                    stable.append(dict(p,ratio=p['hz']/hit.measured_f0,later_hz=nearest['hz'],later_db=nearest['relative_db']))
            rows.append(dict(pitch=hit.pitch,fundamental_hz=hit.measured_f0,early=early,later=later,stable=stable))
    result=dict(status='exploratory-already-examined-recordings',sources=sources,notes=rows,
        qualification='Spectral peaks are candidate resonances, not identified flexural modes. No geometry fit or held-out claim yet.')
    (OUTPUT/'peaks.json').write_text(json.dumps(result,indent=2)+'\n')
    for row in rows:
        print(row['pitch'],[(round(p['ratio'],3),round(p['relative_db'],1)) for p in row['stable'] if 2<p['ratio']<12])


def assign(row):
    """Conditional hypothesis, not an automated identification of bending modes."""
    assigned=[];reasons=[]
    for mode,(lower,upper) in enumerate(((2**(-50/1200),2**(50/1200)),(3.6,4.4),(9.,11.)),start=1):
        candidates=sorted((p for p in row['stable'] if lower<=p['ratio']<=upper),key=lambda p:-p['relative_db'])
        if not candidates:
            reasons.append(f'mode {mode}: missing persistent peak in prior window {lower:g}..{upper:g} f0');continue
        best=candidates[0]
        if len(candidates)>1 and best['relative_db']-candidates[1]['relative_db']<6:
            reasons.append(f'mode {mode}: ambiguous competing peaks');continue
        # Resolution of the shorter window, not zero-padded FFT bin spacing.
        if any(0<abs(p['hz']-best['hz'])<2*RATE/(3600-240) for p in row['early']):
            reasons.append(f'mode {mode}: unresolved neighboring peak');continue
        assigned.append(dict(mode=mode,hz=(best['hz']+best['later_hz'])/2,
            heuristic_allowance_hz=max(2.,abs(best['hz']-best['later_hz'])/2),peak=best,
            prior_ratio_window=[lower,upper]))
    return dict(pitch=row['pitch'],status='qualified-conditional-triplet' if len(assigned)==3 else 'insufficient-or-ambiguous',
        modes=assigned,reasons=reasons,hypothesis='Peaks assigned to first three planar flexural modes using explicit near-1,4,10 prior windows; not mode identification.')


def fit():
    from pyiv import get_injector
    from submediant.bar_geometry import BarGeometryConfig,GeometryFitter,GeometryFitOptions,UndercutShape,illustrative_dimensions
    require(not (OUTPUT/'fit.json').exists(),'Geometry result exists; preserve it rather than silently replacing evidence')
    inventory=json.loads((OUTPUT/'peaks.json').read_text())
    for source in inventory['sources']:
        require(sha256((DATA/source['file']).read_bytes()).hexdigest()==source['sha256'],'Reference source changed')
    class FamilyConfig(BarGeometryConfig):
        def __init__(self,q):self.q=q;super().__init__()
        def get_geometry_fit_options(self):return GeometryFitOptions(flat_fraction=self.q)
    fitters=[get_injector(FamilyConfig(q)).inject(GeometryFitter) for q in (0.,.25,.5,.7)]
    def family_fits(targets):
        results=[fitter.fit(targets) for fitter in fitters]
        acceptable=[i for i,r in enumerate(results) if r['mesh_qualified'] and r['ratio_fit_within_10_cents'] and r['best']['converged']]
        chosen=acceptable[0] if acceptable else min(range(len(results)),key=lambda i:np.max(np.abs(results[i]['verified_residual_cents'])))
        return results,chosen
    rows=[];triplets=[]
    for note in inventory['notes']:
        assignment=assign(note)
        if assignment['status']!='qualified-conditional-triplet':rows.append(assignment);continue
        target=np.array([m['hz'] for m in assignment['modes']]);triplets.append(target)
        print('Fitting effective geometry for MIDI '+str(note['pitch']),flush=True)
        families,chosen=family_fits([target]);result=families[chosen];fitter=fitters[chosen]
        shape=UndercutShape(**result['best']['shape'])
        coefficient=result['effective_scale_coefficient']
        representatives=[illustrative_dimensions(shape,coefficient,float(target[0]),thickness_m=h) for h in (.015,.02,.025)]
        # Correlated ratio perturbations: change f1 once for both ratios.
        allowance=np.array([m['heuristic_allowance_hz'] for m in assignment['modes']]);sensitivity=[]
        for signs in product((-1,1),repeat=3):
            perturbed=target+allowance*np.array(signs)
            alternative=fitter.optimize(perturbed[None,:],result['best']['coordinates'],64)
            sensitivity.append(dict(frequency_offsets_hz=(allowance*signs).tolist(),**alternative))
        result.update(illustrative_dimensions=representatives,measurement_sensitivity=sensitivity,
            sensitivity_qualification='Eight correlated-frequency perturbation corners using heuristic allowances; not confidence intervals or exhaustive solution ranges.')
        assignment['fit']=result;assignment['families']=families;assignment['selected_family_index']=chosen;rows.append(assignment)
        print(json.dumps(dict(pitch=note['pitch'],shape=result['best']['shape'],verified_residual_cents=result['verified_residual_cents'],
                              mesh_qualified=result['mesh_qualified'])),flush=True)
    require(triplets,'No qualified triplets; geometry fitting is unsupported by these windows')
    shared_families,shared_index=family_fits(triplets);shared=shared_families[shared_index]
    paths=[ROOT/'src/submediant/bar_geometry.py',ROOT/'src/submediant/marimba_reference.py',
           ROOT/'src/submediant/reference_audio.py',ROOT/'scripts/marimba_geometry_study.py']
    result=dict(status='exploratory-in-sample-effective-geometry',notes=rows,shared_shape=shared,shared_families=shared_families,
        representative_policy='Smallest searched flat fraction with converged, mesh-qualified fit within 10 cents; otherwise smallest maximum verified residual. A regularization preference, not physical identification.',
        qualified_count=len(triplets),total_count=len(rows),peaks_sha256=sha256((OUTPUT/'peaks.json').read_bytes()).hexdigest(),
        code_sha256={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in paths},
        solver=fitter.solver.implementation_id,
        objective='Equal-weight cents residuals of f2/f1 and f3/f1. Two optimized parameters per fixed flat fraction; searching the third shape parameter is underdetermined, not predictive validation.',
        limits=dict(depth_fraction=[0,.8],span_fraction=[.2,.9],flat_fractions=[0,.25,.5,.7],starts=9,fit_elements=32,refine_elements=64,verify_elements=128,max_nfev=60),
        qualification='Conditional bending-mode assignment; metric examples use arbitrary outer thickness and E=12GPa,rho=750kg/m3. No identified material, physical dimensions, supports or resonator coupling.')
    with (OUTPUT/'fit.json').open('x') as target:target.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('Shared shape: '+json.dumps(dict(shape=shared['best']['shape'],residual_cents=shared['verified_residual_cents'])))


def audition():
    import wave
    from pyiv import get_injector
    from submediant.marimba_transfer import MarimbaStudyConfig,MarimbaStudy,MarimbaProfile
    from submediant.struck_bar_response import EffectiveMode,StruckBarResponse
    document=json.loads((OUTPUT/'fit.json').read_text())
    frozen=json.loads((ROOT/'build/marimba-transfer-v1/fit.freeze.json').read_text())
    profile=MarimbaProfile(**frozen['fit']['candidates']['tuned-marimba']['profile'])
    renderer=get_injector(MarimbaStudyConfig()).inject(MarimbaStudy).renderer
    selected=[r for r in document['notes'] if r.get('fit',{}).get('mesh_qualified') and r['fit']['ratio_fit_within_10_cents']]
    require(selected,'No mesh-qualified notes')
    events=[(i*18000,row['pitch'],.8) for i,row in enumerate(selected)]
    kernels={};baseline={}
    for row in selected:
        pitch=row['pitch'];original=profile.response(pitch);f0=original.modes[0].frequency_hz
        modes=tuple(EffectiveMode(float(f0*ratio),old.amplitude,old.t60_seconds)
                    for ratio,old in zip(row['fit']['verified_ratios'],original.modes))
        candidate=StruckBarResponse(modes,original.contact_tau_seconds,
            'Frequency-substituted effective-geometry demonstration; gains/decays/contact retained from prior tuned fit. Not waveform-refitted or validated.')
        kernels[pitch]=renderer.render(candidate).samples;baseline[pitch]=renderer.render(original).samples
    outputs={}
    for name,bank in (('geometry',kernels),('fixed-ratios',baseline)):
        values=np.zeros(max(start+len(bank[p]) for start,p,_ in events))
        for start,p,velocity in events:values[start:start+len(bank[p])]+=velocity*bank[p]
        require(np.max(np.abs(values))<1,'Demonstration exceeds fixed-gain headroom')
        destination=OUTPUT/f'{name}.wav'
        with wave.open(str(destination),'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(RATE);out.writeframes(np.rint(values*32767).astype('<i2').tobytes())
        outputs[name]=dict(path=str(destination),wav_sha256=sha256(destination.read_bytes()).hexdigest(),frames=len(values),peak=float(np.max(np.abs(values))))
    (OUTPUT/'auditions.json').write_text(json.dumps(dict(events=events,outputs=outputs,
        qualification='Only upper-mode frequencies change; common pitch anchor, gains, decays, contact and score; no normalization or new fitting.'),indent=2)+'\n')
    print(json.dumps(outputs,indent=2))


def run(action):
    if action=='inspect':inspect()
    elif action=='fit':fit()
    elif action=='audition':audition()
    else:raise ValueError('Unknown geometry action')
