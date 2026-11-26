"""Registered factorial map of legacy-body replacement and physical observations."""
import argparse
import csv
import json
import zipfile
from itertools import product
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy import signal,optimize,stats
from pyiv import get_injector
from scripts import luthier_assembly_study as assembly
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest
from submediant.component_model import identity
from submediant.luthier_body_assembly import AssemblyOptions,BodyAssembler,RadiationCompiler,RadiationSnapshot,combine_radiation
from submediant.luthier_geometry_body import CompiledGeometryBody
from submediant.luthier_body_response import ReducedBowedBody,BodyResponseOptions
from submediant.luthier_error_landscape import LandscapeOptions,LandscapeSpectra
from submediant.reference_energy_bands import ReferenceBandAnalyzer,ReferenceSpectrum,ReferenceBandSchema,canonical
from submediant.luthier_feature_analysis import FeatureContributionAnalyzer

geo=assembly.geo;prior=assembly.prior;read=assembly.read;RATE=24000
AXES=dict(method=['iir','aligned-fir'],cutoff=[450.,700.,900.],scope=['low-band','whole-body'],
    legacy=[0.,.125,.25,.5,.75,1.,1.25],physical=[0.,.125,.25,.5,.75,1.,1.5],
    back=[0.,.5,1.,2.],aperture=[0.,.25,.5,1.,2.])


class LandscapeConfig(assembly.AssemblyStudyConfig):
    def get_landscape_options(self):return LandscapeOptions()
    def configure(self):
        super().configure();self.register_instance(LandscapeOptions,self.get_landscape_options())
        self.register(LandscapeSpectra,LandscapeSpectra,singleton=True)


def structural_key(c):
    if c['physical']==0:
        if c['legacy']==1:return ('baseline',)
        if c['scope']=='whole-body':return ('whole-legacy',c['legacy'])
        return (c['method'],c['cutoff'],'low-legacy',c['legacy'])
    return (c['method'],c['cutoff'],'neutral-scope' if c['legacy']==1 else c['scope'],
            c['legacy'],c['physical'],c['back'],c['aperture'])


def inventory(axes):
    neutral=dict(method='aligned-fir',cutoff=700.,scope='whole-body',legacy=1.,physical=0.,back=1.,aperture=1.)
    candidates=[dict(id=0,**neutral)];keys={structural_key(neutral):0};cells=[]
    for values in product(*axes.values()):
        c=dict(zip(axes,values));key=structural_key(c)
        if key not in keys:keys[key]=len(candidates);candidates.append(dict(id=len(candidates),**c))
        cells.append(dict(candidate=keys[key],**c))
    return candidates,cells


def register(parent,out):
    if out.exists():raise ValueError('Choose a new matrix directory')
    parent=parent.resolve();prior.audit(parent);p=prior.protocol(parent,False)
    candidates,cells=inventory(AXES)
    defaults=dict(method='aligned-fir',cutoff=700.,scope='whole-body',legacy=1.,physical=0.,back=1.,aperture=1.)
    specs=dict(baseline=defaults,direct_only=dict(defaults,legacy=0.),legacy_half=dict(defaults,legacy=.5),
        full_replacement=dict(defaults,legacy=0.,physical=1.),half_replacement=dict(defaults,legacy=.5,physical=.5),
        additive=dict(defaults,physical=.5),low_replacement=dict(defaults,scope='low-band',legacy=0.,physical=.5),
        iir_replacement=dict(defaults,method='iir',legacy=.5,physical=.5))
    lookup={structural_key(c):c['id'] for c in candidates};representatives={n:lookup[structural_key(c)] for n,c in specs.items()}
    files=snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    inputs={**p['inputs'],**{str(parent/n):digest(parent/n) for n in ('protocol.json','complete.json','components.json','frozen.json')}}
    save(out/'protocol.json',dict(version=1,parent=str(parent),track=p['track'],roles=p['roles'],base=p['base'],physical=p['physical'],pressureScale=p['pressureScale'],license=p['license'],
        inputs=inputs,code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),
        axes=AXES,candidates=candidates,cells=cells,representatives=representatives,
        formula='direct + legacy + (legacyWeight-1)*A(legacy) + physicalGain*L(Ptop+backWeight*Pback+apertureWeight*Pair); A=L for low-band, identity for whole-body. Direct source fixed exactly. L=IIR or common-delay compensated513tap FIR.',
        objective='body-landscape-v1: equal-note mean of sum((sqrt(meanPSDref)-sqrt(meanPSDmodel))²)/sum(meanPSDref). EXACT existing spectral analyzer: centered2048 symmetricHann,240hop,zero clip-boundary padding,per-window demeaning,one-sided Parseval meanPSD before square root. FullDC–Nyquist; sum percentile-band losses equals objective. Fixed inherited audio gain.',
        secondary='Centered-meanPSD normalized Hellinger scaled0–100, power ratio, per-note regressions and band missing/excess. Centered shape is not the previous fully-contained-Hann shape metric.',
        dedup='Exact structural coefficient and basis identity only; no approximate waveform merging. Retain every labeled cell. Physical0 makes observation weights unidentifiable; legacy1 removes scope distinction; baseline first then deterministic product order.',
        selection='Training ranks unique grid-screen-passing candidates by(loss,id), exact neutral retained. Refine all local transfer peaks for ranked candidate before freezing; onfailure record and continue ranking. Separate best physicalGain>0. Refine preregistered representatives; omit failed representatives without substitution. Development matrix NEVER reselects winners.',
        map='Evaluate all frozen unique candidates on previously examined development notes, including infeasible cells visibly flagged. Full grid available. Spearman correlation uses unique grid-screen-passing candidates; not duplicated labels. Fixed slices and profiled minima separate.',
        contours=dict(nearOptimalRelativeSquaredLoss=.05,nearOptimalErrorPoints=1.,fixedSlice=dict(method='aligned-fir',cutoff=700.,scope='whole-body',back=1.,aperture=1.)),
        gates=dict(transferPeak=8.,cacheScoreError=1e-10,defaultTransferError=1e-8),
        budget=dict(labeledCells=len(cells),uniqueCandidates=len(candidates),scoreCandidateRoles=2*len(candidates),nativePreparation=6,flatNative=1,totalNativeRenders=8,maxAuditions=12),
        controls='Source, reference timing/pitch/AM/contact0,mechanics,damping,modalpoles,calibration fixed. Only observation/assembly coefficients vary. Original old+mixL(physical-old) remains separately labeled historical control, not a fixed-direct grid cell.',
        limits=[*p['limits'],'Entire development partition has been examined and now mapped exhaustively. No fresh validation, population confidence, physical parameter identification or automatic promotion.',
            'Direct pitched path is retained. This replaces the inherited body contribution, not all sound radiation.',
            'FIR outputs are offline known-delay compensated; no zero-latency native implementation. Numerical grid screening is distinct from refined peak acceptance.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))


def group(c):return (c['method'],c['cutoff'],c['scope'])
def coefficients(c):return [1.,c['legacy']-1.,c['physical'],c['physical']*c['back'],c['physical']*c['aperture']]


def basis_for(stems,g):
    method,cutoff,scope=g;assembler=BodyAssembler(AssemblyOptions(crossover_hz=cutoff))
    affected=stems['legacy'] if scope=='whole-body' else assembler.low(stems['legacy'],method)
    return np.array([stems['base'],affected,*[assembler.low(stems[n],method) for n in ('top','back','aperture')]])


def transfer_basis(p,g,definition,parts,hz):
    method,cutoff,scope=g;assembler=BodyAssembler(AssemblyOptions(crossover_hz=cutoff));low=assembler.transfer(hz,method)
    old=ReducedBowedBody(definition,BodyResponseOptions.parse(p['base'])).transfer(hz)
    legacy=old-1
    return np.array([old,legacy if scope=='whole-body' else low*legacy,*[low*p['pressureScale']*parts[n].transfer(hz) for n in ('top','back','aperture')]])


def prepare(out,p,inj):
    ctx=geo.context(p);parts=inj.inject(RadiationCompiler).compile(RadiationSnapshot.from_evidence(p['physical']['evidence']))
    hz=np.linspace(0,12000,12001)
    reconstruction=float(np.max(abs(combine_radiation(parts).transfer(hz)-CompiledGeometryBody.parse(p['physical']['compiled']).transfer(hz))))
    if reconstruction>p['gates']['defaultTransferError']:raise ValueError('Archived physical transfer changed')
    save(out/'preparation-proof.json',dict(defaultTransferError=reconstruction,nativePreparationExecutions=6))
    stems=dict(base=ctx['base']*ctx['gain'],direct=ctx['drive']*ctx['gain'],legacy=(ctx['base']-ctx['drive'])*ctx['gain'],
        **{n:p['pressureScale']*geo.physical_wave(ctx['drive'],c)*ctx['gain'] for n,c in parts.items()})
    np.savez_compressed(out/'stems.npz',**stems,reference=ctx['reference'])
    save(out/'components.json',{n:c.payload() for n,c in parts.items()})
    save(out/'source-model.json',ctx['seed'].payload())
    training=[n for n in p['track']['notes'] if n['index'] in p['roles']['fit']]
    bands=inj.inject(ReferenceBandAnalyzer)
    refs=[bands.energy.analyze_samples(ctx['reference'][n['start_frame']:n['start_frame']+n['duration_frames']],sample_rate=RATE) for n in training]
    reference=ReferenceSpectrum.from_analysis(refs[0])
    aggregate=ReferenceSpectrum(np.mean([r.mean_power_spectrum for r in refs],axis=0),reference.protocol_json,
        identity(dict(reference=p['track']['reference'],notes=p['roles']['fit'],inputs=p['inputs'])),
        canonical(dict(aggregation='equal-note mean training reference PSD',noteIds=p['roles']['fit'])),RATE,2048)
    save(out/'schema.json',bands.fit_spectrum(aggregate).to_json())
    return ctx,parts,stems


def score_role(p,inj,stems,reference,role,schema):
    candidates=p['candidates'];n=len(candidates);notes=[note for note in p['track']['notes'] if note['index'] in p['roles'][role]]
    b=len(schema.bin_edges)-1;service=inj.inject(LandscapeSpectra);energy=service.energy
    outputs=dict(loss=np.zeros(n),shape=np.zeros(n),power_ratio=np.zeros(n),bands=np.zeros((n,b)),excess=np.zeros((n,b)),missing=np.zeros((n,b)),notes=np.zeros((n,len(notes))))
    targets=[energy.analyze_samples(reference[note['start_frame']:note['start_frame']+note['duration_frames']],sample_rate=RATE).mean_power_spectrum for note in notes]
    grouped={}
    for c in candidates:grouped.setdefault(group(c),[]).append(c)
    parity=[]
    for g,items in grouped.items():
        basis=basis_for(stems,g);cs=np.array([coefficients(c) for c in items]);ids=np.array([c['id'] for c in items])
        for j,(note,target) in enumerate(zip(notes,targets)):
            sl=slice(note['start_frame'],note['start_frame']+note['duration_frames']);gram=service.prepare(basis[:,sl])
            for first in range(0,len(items),service.options.batch_size):
                coeff=cs[first:first+service.options.batch_size];indices=ids[first:first+service.options.batch_size]
                scores=service.scores(gram,coeff,target,schema.weights())
                for name,value in scores.items():outputs[name][indices]+=value/len(notes)
                outputs['notes'][indices,j]=scores['loss']
            # Independent direct waveform/analyzer parity on fixed first/middle/last cells.
            if j==0:
                for pos in sorted({0,len(items)//2,len(items)-1}):
                    y=cs[pos]@basis[:,sl]
                    if abs(y).max()>1:continue # report-only cache also covers infeasible overrange cells
                    direct=energy.analyze_samples(y,sample_rate=RATE).mean_power_spectrum
                    expected=np.sum((np.sqrt(target)-np.sqrt(direct))**2)/target.sum()
                    actual=service.scores(gram,cs[pos:pos+1],target,schema.weights())['loss'][0]
                    error=abs(float(expected-actual));parity.append(error)
                    if error>p['gates']['cacheScoreError']:raise ValueError('Cached score disagrees with direct analysis')
        print(role,g,len(items),'unique candidates scored',flush=True)
    return outputs,dict(maximumDirectScoreError=max(parity),checks=len(parity),noteIds=[n['index'] for n in notes])


def cap_screen(p,definition,parts):
    candidates=p['candidates'];peaks=np.zeros(len(candidates));branch=np.zeros(len(candidates));hz=np.linspace(0,12000,4001)
    grouped={}
    for c in candidates:grouped.setdefault(group(c),[]).append(c)
    for g,items in grouped.items():
        bank=transfer_basis(p,g,definition,parts,hz)
        for first in range(0,len(items),128):
            batch=items[first:first+128];cs=np.array([coefficients(c) for c in batch]);ids=[c['id'] for c in batch]
            peaks[ids]=np.max(abs(cs@bank),axis=1)
            branch[ids]=np.max(abs(cs[:,2:])*np.max(abs(bank[2:]),axis=1),axis=1)
    return peaks,branch


def refine_cap(p,c,definition,parts):
    hz=np.linspace(0,12000,12001)
    for part in parts.values():
        for row in part.filters:
            for pole in np.roots(row[3:]):
                center=abs(np.angle(pole))*RATE/(2*np.pi);width=max(.1,-np.log(abs(pole))*RATE/(2*np.pi))
                hz=np.r_[hz,center+np.arange(-4,5)*width/2]
    hz=np.unique(np.clip(hz,0,12000));coeff=np.array(coefficients(c))
    def response(f):return coeff@transfer_basis(p,group(c),definition,parts,f)
    y=abs(response(hz));peak=float(y.max())
    for i in np.where((y[1:-1]>y[:-2])&(y[1:-1]>y[2:]))[0]+1:
        result=optimize.minimize_scalar(lambda f:-float(abs(response(np.array([f]))[0])),bounds=(hz[i-1],hz[i+1]),method='bounded')
        peak=max(peak,-float(result.fun))
    return peak


def fit(out):
    p=prior.protocol(out)
    if (out/'fit-started.json').exists():raise ValueError('Preserve fit attempt')
    save(out/'fit-started.json',dict(protocolHash=digest(out/'protocol.json')))
    inj=get_injector(LandscapeConfig());ctx,parts,stems=prepare(out,p,inj);schema=ReferenceBandSchema.parse(read(out/'schema.json'))
    scores,parity=score_role(p,inj,stems,ctx['reference'],'fit',schema)
    peaks,branch=cap_screen(p,ctx['definition'],parts);np.savez_compressed(out/'training.npz',**scores,screenPeak=peaks,physicalBranchPeak=branch)
    ranking=sorted(range(len(p['candidates'])),key=lambda i:(scores['loss'][i],i));refined={};rejections=[]
    def accept(i):
        if i not in refined:refined[i]=refine_cap(p,p['candidates'][i],ctx['definition'],parts)
        if refined[i]>p['gates']['transferPeak']:rejections.append(i);return False
        return True
    def winner(active):
        for i in ranking:
            if active and p['candidates'][i]['physical']==0:continue
            if peaks[i]<=p['gates']['transferPeak'] and accept(i):return i
        return None
    best=winner(False);physical=winner(True)
    if best is None:raise ValueError('No feasible incumbent')
    reps={}
    for name,i in p['representatives'].items():
        if peaks[i]<=p['gates']['transferPeak'] and accept(i):reps[name]=i
    save(out/'frozen.json',dict(best=best,bestPhysical=physical,representatives=reps,refinedPeaks={str(k):v for k,v in refined.items()},refinedRejections=sorted(set(rejections)),
        trainingParity=parity,eligibility='Other candidates are dense-grid screened only. Refined peaks required for selected and auditioned candidates.'))
    save(out/'fit-complete.json',{n:digest(out/n) for n in ('training.npz','frozen.json','stems.npz','schema.json','components.json','source-model.json','preparation-proof.json')})
    prior.protocol(out);print('Frozen winners',best,physical,'of',len(p['candidates']),flush=True)


def evaluate(out):
    p=prior.protocol(out)
    for n,h in read(out/'fit-complete.json').items():
        if digest(out/n)!=h:raise ValueError('Frozen fitting artifact changed')
    if (out/'evaluation-started.json').exists():raise ValueError('Preserve evaluation attempt')
    save(out/'evaluation-started.json',dict(fitCompleteHash=digest(out/'fit-complete.json')))
    data=np.load(out/'stems.npz');stems={n:data[n] for n in ('base','direct','legacy','top','back','aperture')}
    inj=get_injector(LandscapeConfig());schema=ReferenceBandSchema.parse(read(out/'schema.json'))
    scores,parity=score_role(p,inj,stems,data['reference'],'validation',schema)
    np.savez_compressed(out/'development.npz',**scores)
    training=np.load(out/'training.npz');frozen=read(out/'frozen.json');eligible=training['screenPeak']<=p['gates']['transferPeak']
    best=frozen['best'];error=100*np.sqrt(training['loss']);dev=100*np.sqrt(scores['loss'])
    near=eligible & (training['loss']<=training['loss'][best]*(1+p['contours']['nearOptimalRelativeSquaredLoss']))
    near_points=eligible & (error<=error[best]+p['contours']['nearOptimalErrorPoints'])
    report=dict(labeledCells=len(p['cells']),uniqueCandidates=len(p['candidates']),gridScreenPassed=int(eligible.sum()),
        bestTraining=summary_row(p,training,scores,best),bestPhysical=summary_row(p,training,scores,frozen['bestPhysical']) if frozen['bestPhysical'] is not None else None,
        baseline=summary_row(p,training,scores,0),developmentParity=parity,
        rankCorrelation=float(stats.spearmanr(training['loss'][eligible],scores['loss'][eligible]).statistic),
        nearOptimal=dict(relativeSquaredLossCount=int(near.sum()),withinOneErrorPointCount=int(near_points.sum()),
            parameterValues={a:sorted({p['candidates'][i][a] for i in np.where(near)[0] if a not in ('back','aperture') or p['candidates'][i]['physical']>0}) for a in AXES},
            qualification='Observation-weight ranges include physically active candidates only; empty ranges mean unidentifiable, not zero.'),
        limits=p['limits'],scope='Training-selected model fixed before entire previously examined development matrix. Development is mapped, not reselected.')
    save(out/'report.json',report)
    with (out/'matrix.csv').open('w',newline='') as file:
        names=[*AXES,'candidate','trainError','developmentError','centeredShapeTrain','centeredShapeDevelopment','trainPowerRatio','developmentPowerRatio','gridScreenPassed','refinedPeak']
        writer=csv.DictWriter(file,fieldnames=names);writer.writeheader()
        for cell in p['cells']:
            i=cell['candidate'];writer.writerow(dict(cell,trainError=error[i],developmentError=dev[i],centeredShapeTrain=100*np.sqrt(training['shape'][i]),centeredShapeDevelopment=100*np.sqrt(scores['shape'][i]),
                trainPowerRatio=training['power_ratio'][i],developmentPowerRatio=scores['power_ratio'][i],gridScreenPassed=bool(eligible[i]),refinedPeak=frozen['refinedPeaks'].get(str(i),'')))
    save(out/'evaluated-complete.json',{n:digest(out/n) for n in ('development.npz','report.json','matrix.csv')})
    print(json.dumps(report,indent=2),flush=True)


def summary_row(p,train,dev,i):
    baseline=dev['notes'][0];notes=dev['notes'][i]
    return dict(candidate=p['candidates'][i],trainError=100*np.sqrt(float(train['loss'][i])),developmentError=100*np.sqrt(float(dev['loss'][i])),
        centeredShapeTrain=100*np.sqrt(float(train['shape'][i])),centeredShapeDevelopment=100*np.sqrt(float(dev['shape'][i])),
        developmentPowerRatio=float(dev['power_ratio'][i]),notesImproved=int(np.sum(notes<baseline-1e-12)),notesRegressed=int(np.sum(notes>baseline+1e-12)),
        worstNoteSquaredErrorRegression=float(np.max(notes-baseline)))


def deliver(out):
    from scripts.luthier_landscape_report import deliver as run
    run(out)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('out',type=Path)
    for n in ('fit','evaluate','deliver','run','audit'):sub.add_parser(n).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':register(a.parent,a.out)
    elif a.action=='fit':fit(a.out)
    elif a.action=='evaluate':evaluate(a.out)
    elif a.action=='deliver':deliver(a.out)
    elif a.action=='audit':prior.audit(a.out)
    else:fit(a.out);evaluate(a.out);deliver(a.out);prior.audit(a.out)


if __name__=='__main__':main()
