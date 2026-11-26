"""Auditions and self-contained exploration of the frozen factorial matrix."""
from pathlib import Path
import numpy as np
from pyiv import get_injector
from scripts import luthier_landscape_study as study
from scripts.urmp_phrase_study import save,digest
from submediant.reference_energy_bands import ReferenceBandAnalyzer,ReferenceBandSchema
from submediant.luthier_feature_analysis import FeatureContributionAnalyzer
from submediant.luthier_geometry_body import CompiledGeometryBody,GeometryBodyOptions
from submediant.luthier_body_response import BodyResponseOptions
from submediant.bowed_contact import parse_contact_candidate
from submediant.bowed_physics import definition
from submediant.instrument_description import canonical_json
from submediant.luthier_body_assembly import BodyAssembler,AssemblyOptions


def waveform(stems,c):
    if c['legacy']==1 and c['physical']==0:return stems['base'].copy()
    return np.array(study.coefficients(c))@study.basis_for(stems,study.group(c))


def features(stems,c):
    method,cutoff,scope=study.group(c);a=BodyAssembler(AssemblyOptions(crossover_hz=cutoff))
    affected=stems['legacy'] if scope=='whole-body' else a.low(stems['legacy'],method)
    return dict(direct=stems['direct'],legacy=stems['legacy']+(c['legacy']-1)*affected,
        top=c['physical']*a.low(stems['top'],method),back=c['physical']*c['back']*a.low(stems['back'],method),
        aperture=c['physical']*c['aperture']*a.low(stems['aperture'],method))


def deliver(out):
    import soundfile as sf
    from dataclasses import replace
    from submediant.bowed_performance import BowTechnique,BowedPerformer,BowedInterpretationOptions
    from submediant.phrase_directions import PerformanceMode,BeatClock
    from submediant.bowed_dsp import BowedInstrumentFactory
    p=study.prior.protocol(out)
    for manifest in ('fit-complete.json','evaluated-complete.json'):
        for n,h in study.read(out/manifest).items():
            if digest(out/n)!=h:raise ValueError('Frozen artifact changed')
    if (out/'delivery-started.json').exists():raise ValueError('Preserve delivery attempt')
    save(out/'delivery-started.json',dict(evaluationHash=digest(out/'evaluated-complete.json')))
    train=np.load(out/'training.npz');dev=np.load(out/'development.npz');data=np.load(out/'stems.npz')
    stems={n:data[n] for n in ('base','direct','legacy','top','back','aperture')};reference=data['reference']
    frozen=study.read(out/'frozen.json');chosen=dict(frozen['representatives'],selected=frozen['best'])
    if frozen['bestPhysical'] is not None:chosen['physical-selected']=frozen['bestPhysical']
    if len(chosen)+2>p['budget']['maxAuditions']:raise ValueError('Audition budget exceeded')
    inj=get_injector(study.LandscapeConfig());bands=inj.inject(ReferenceBandAnalyzer);analyzer=inj.inject(FeatureContributionAnalyzer)
    schema=ReferenceBandSchema.parse(study.read(out/'schema.json'));sl=slice(p['track']['start_frame'],p['track']['stop_frame'])
    waves={};proofs={};selected_details={}
    notes_by_role={role:[n for n in p['track']['notes'] if n['index'] in p['roles'][role]] for role in ('fit','validation')}
    for name,i in chosen.items():
        c=p['candidates'][i];y=waveform(stems,c)
        np.testing.assert_array_equal(y,waveform(stems,c))
        if not np.isfinite(y).all() or abs(y[-240:]).max()>1e-8:raise ValueError('Nonfinite or unbounded tail')
        if abs(y).max()>1:raise ValueError('Selected waveform exceeds normalized analysis range')
        waves[name]=y;details={};max_error=0.
        for role,notes in notes_by_role.items():
            rows=[]
            for j,n in enumerate(notes):
                section=slice(n['start_frame'],n['start_frame']+n['duration_frames'])
                r=bands.compare_samples(reference[section],y[section],sample_rate=24000,schema=schema)
                score=sum(b['squaredDiscrepancy'] for b in r['bands'])/r['reference']['totalPower']
                cached=(train if role=='fit' else dev)['notes'][i,j]
                max_error=max(max_error,abs(score-cached))
                rows.append(dict(noteId=n['index'],pitch=n['pitch'],fundamentalHz=n['hz'],errorPercent=100*np.sqrt(score),percentile=r))
            details[role]=rows
        if max_error>p['gates']['cacheScoreError']:raise ValueError('Selected direct score disagrees with cache')
        proofs[name]=dict(repeatedOfflineRenderExact=True,maximumScoreError=max_error,tailPeak=float(abs(y[-240:]).max()),waveformPeak=float(abs(y).max()),refinedTransferPeak=frozen['refinedPeaks'][str(i)])
        selected_details[name]=details
        if name in ('baseline','selected','physical-selected'):
            f=features(stems,c);np.testing.assert_allclose(sum(f.values()),y,atol=2e-14,rtol=0)
            save(out/(name+'-features.json'),analyzer.analyze(reference[sl],{n:v[sl] for n,v in f.items()},schema=schema))
        save(out/(name+'-candidate.json'),dict(format='submediant.experimental-body-overlap',version=1,parent=None,parameters=c,
            base=p['base'],source=study.read(out/'source-model.json'),components=study.read(out/'components.json'),pressureScale=p['pressureScale'],
            performancePreparation='Same frozen reference timing/pitch/AM; contact0',
            qualification='Fixed-direct offline assembly. Aligned FIR has declared256frame common delay compensation. No native replacement or hierarchy promotion.'))
    # Earlier crossfade is retained as a separate control: it also changes direct sound.
    parts={n:CompiledGeometryBody.parse(v) for n,v in study.read(out/'components.json').items()}
    old=BodyAssembler(AssemblyOptions());physical=stems['top']+stems['back']+stems['aperture']
    waves['previous-crossfade']=stems['base']+.5*old.low(physical-stems['base'],'iir')
    # One native flat-source execution; same selected assembly afterward.
    from submediant.luthier_body_assembly import combine_radiation
    seed=parse_contact_candidate(canonical_json(study.read(out/'source-model.json')));d=definition(seed)
    authored=study.prior.texture.notes_for(p['track'])
    flat=tuple(replace(n,bends=(),bow=BowTechnique(string=n.bow.string)) for n in authored)
    performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    resolved=performer.resolve(d,flat,(),BeatClock(120));opts=GeometryBodyOptions(base=BodyResponseOptions.parse(p['base']))
    native=get_injector(study.geo.config(opts)()).inject(BowedInstrumentFactory).create(d).process(resolved,{},len(reference)).outputs
    gain=p['track']['fixed_model_gain'];drive=native['pitched']*d.level.as_dsp_float()
    flat_stems=dict(base=native['out']*gain,direct=drive*gain,legacy=(native['out']-drive)*gain,
        **{n:p['pressureScale']*study.geo.physical_wave(drive,c)*gain for n,c in parts.items()})
    waves['flat-counterfactual']=waveform(flat_stems,p['candidates'][frozen['best']]);waves['reference']=reference
    def training_power(y):
        return float(np.mean([np.mean(y[n['start_frame']:n['start_frame']+n['duration_frames']]**2) for n in notes_by_role['fit']]))
    power=training_power(reference);rms={n:float(np.sqrt(power/training_power(y))) for n,y in waves.items()}
    clip=slice(p['track']['start_frame'],p['track']['start_frame']+6*24000)
    orders=dict(comparison=['reference','baseline','selected'],physical=['reference','baseline','physical-selected'] if 'physical-selected' in waves else ['reference','baseline'],
        replacement=[n for n in ('baseline','legacy_half','half_replacement','full_replacement') if n in waves],performance=['reference','flat-counterfactual','selected'])
    listening={}
    for mode in ('common-gain','rms-matched'):
        gains={n:1. if n=='reference' else rms[n] if mode=='rms-matched' else rms['baseline'] for n in waves}
        headroom=min(1.,.9/max(float(abs(y[clip]*gains[n]).max()) for n,y in waves.items()));clips={}
        for name,y in waves.items():
            z=y[clip].copy()*gains[name]*headroom;z[-120:]*=np.linspace(1,0,120);clips[name]=z
            sf.write(out/(mode+'-'+name+'.wav'),z,24000,subtype='PCM_24')
        for name,order in orders.items():sf.write(out/(mode+'-'+name+'.wav'),np.concatenate([v for n in order for v in (clips[n],np.zeros(12000))]),24000,subtype='PCM_24')
        listening[mode]=dict(gains=gains,headroom=headroom,orders=orders,support='First6seconds, same mixed-development performance; common generated gain primary, training-RMS-match supplemental.')
    for name,y in waves.items():sf.write(out/(name+'-full-phrase.wav'),y[sl],24000,subtype='FLOAT')
    save(out/'selected-details.json',selected_details);save(out/'proofs.json',proofs)
    save(out/'listening.json',dict(listening=listening,nativeExecutions=dict(preparation=6,flat=1,total=7,budget=p['budget']['totalNativeRenders']),
        qualification='All new matrix assemblies are offline; exact repeat and direct analyzer parity checked. Existing native instruments untouched.'))
    summarize(out,p,train,dev,frozen)
    plot(out,p,train,dev)
    interactive(out,p,train,dev,frozen)
    study.prior.protocol(out);save(out/'complete.json',study.prior.pins(out))


def summarize(out,p,train,dev,frozen):
    eligible=train['screenPeak']<=p['gates']['transferPeak'];profiles={}
    for axis,levels in p['axes'].items():
        rows=[]
        for value in levels:
            indices=sorted({cell['candidate'] for cell in p['cells'] if cell[axis]==value and eligible[cell['candidate']]})
            if not indices:rows.append(dict(value=value,available=False));continue
            i=min(indices,key=lambda i:(train['loss'][i],i))
            rows.append(dict(value=value,candidate=i,trainError=100*np.sqrt(float(train['loss'][i])),developmentErrorAtTrainingMinimum=100*np.sqrt(float(dev['loss'][i]))))
        profiles[axis]=rows
    selected=p['candidates'][frozen['best']]
    identifiable={a:True for a in p['axes']}
    if selected['physical']==0:
        identifiable['back']=identifiable['aperture']=False
        if selected['scope']=='whole-body':identifiable['method']=identifiable['cutoff']=False
    if selected['legacy']==1:identifiable['scope']=False
    boundaries={a:dict(value=selected[a],identifiable=identifiable[a],atGridBoundary=selected[a] in (levels[0],levels[-1]) if identifiable[a] and isinstance(levels[0],(int,float)) else None) for a,levels in p['axes'].items()}
    save(out/'contours.json',dict(profiledTrainingMinima=profiles,boundaries=boundaries,
        qualification='Profiled minima allow all other axes to change. They are not fixed-parameter sensitivity curves. Gray/infeasible cells remain in the matrix; only training-selected minima are profiled, not development winners.'))


def plot(out,p,train,dev):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    legacy=p['axes']['legacy'];physical=p['axes']['physical']
    fig,axes=plt.subplots(2,2,figsize=(12,10),layout='constrained')
    for ax,(role,data,scope) in zip(axes.ravel(),[('training',train,'low-band'),('development',dev,'low-band'),('training',train,'whole-body'),('development',dev,'whole-body')]):
        z=np.full((len(physical),len(legacy)),np.nan)
        for cell in p['cells']:
            if cell['method']=='aligned-fir' and cell['cutoff']==700 and cell['scope']==scope and cell['back']==1 and cell['aperture']==1:
                i=cell['candidate']
                if train['screenPeak'][i]<=p['gates']['transferPeak']:z[physical.index(cell['physical']),legacy.index(cell['legacy'])]=100*np.sqrt(data['loss'][i])
        im=ax.pcolormesh(legacy,physical,z,shading='nearest',cmap='viridis',vmin=20,vmax=100)
        finite=z[np.isfinite(z)]
        if len(finite) and finite.min()<100*np.sqrt(data['loss'][0])<finite.max():
            ax.contour(legacy,physical,z,levels=[100*np.sqrt(data['loss'][0])],colors='white',linewidths=1)
        ax.set(title=role+' · '+scope,xlabel='Inherited body coefficient (1 = unchanged)',ylabel='Physical-body coefficient (fixed calibration)')
        fig.colorbar(im,ax=ax,label='Reference-percentile magnitude error (%)')
    fig.suptitle('Fixed slices · aligned FIR ·700Hz · top/back/aperture weights1\nWhite contour = incumbent error; color saturates at100%; blank = cap screen failed')
    fig.savefig(out/'fixed-error-slices.png',dpi=150);plt.close(fig)
    profiles=study.read(out/'contours.json')['profiledTrainingMinima'];fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for ax,axis in zip(axes,('legacy','physical')):
        rows=[r for r in profiles[axis] if r.get('available',True)]
        ax.plot([r['value'] for r in rows],[r['trainError'] for r in rows],'o-',label='Training minimum')
        ax.plot([r['value'] for r in rows],[r['developmentErrorAtTrainingMinimum'] for r in rows],'o-',label='Development at that training minimum')
        ax.set(title='Profiled '+axis+' coefficient',xlabel=axis+' coefficient',ylabel='Reference-percentile magnitude error (%)');ax.legend();ax.grid(alpha=.2)
    fig.suptitle('Other parameters may change at every point · unique grid-screened candidates')
    fig.savefig(out/'profiled-error-curves.png',dpi=150);plt.close(fig)


def interactive(out,p,train,dev,frozen):
    import json
    axes=p['axes'];fields=list(axes);baseline=100*np.sqrt(float(dev['loss'][0]))
    cells=[[c['candidate'],*[axes[a].index(c[a]) for a in fields]] for c in p['cells']]
    scores=[]
    for i in range(len(p['candidates'])):
        scores.append([round(100*np.sqrt(float(train['loss'][i])),5),round(100*np.sqrt(float(dev['loss'][i])),5),
            round(100*np.sqrt(float(dev['shape'][i])),5),round(float(dev['power_ratio'][i]),5),bool(train['screenPeak'][i]<=p['gates']['transferPeak']),
            frozen['refinedPeaks'].get(str(i)),int(np.sum(dev['notes'][i]<dev['notes'][0]-1e-12)),int(np.sum(dev['notes'][i]>dev['notes'][0]+1e-12))])
    payload=dict(axes=axes,fields=fields,cells=cells,scores=scores,best=frozen['best'],bestPhysical=frozen['bestPhysical'],baseline=baseline,
        bands=np.round(dev['bands'],7).tolist(),excess=np.round(dev['excess'],7).tolist(),missing=np.round(dev['missing'],7).tolist(),
        edges=study.read(out/'schema.json')['frequencyEdgesHz'],summary=study.read(out/'report.json'))
    html=HTML.replace('__DATA__',json.dumps(payload,separators=(',',':'),allow_nan=False).replace('<','\\u003c'))
    (out/'error-landscape.html').write_text(html)


HTML='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Luthier body-error landscape</title>
<style>body{font:15px system-ui;margin:28px auto;padding:0 24px;max-width:1200px;color:#202736;background:#fafaf8}h1{font-size:24px}h2{font-size:18px}p{line-height:1.5}.controls{display:flex;gap:14px;flex-wrap:wrap;margin:22px 0}label{display:flex;flex-direction:column;gap:5px}select,button{font:inherit;padding:7px;border:1px solid #adb3bd;background:white;border-radius:3px}table{border-collapse:collapse;width:100%;margin:12px 0}th,td{padding:9px;border-bottom:1px solid #d4d7de;text-align:right}th{font-weight:500}td button{width:100%;border:0;color:#182437;font-size:14px}.invalid{background:#ddd!important;color:#555!important}.chosen{outline:3px solid #162e59}.note{font-size:13px;color:#535d6d}#detail{border-top:2px solid #253b60;margin-top:24px;padding-top:12px}.summary{display:flex;gap:32px;flex-wrap:wrap}.summary strong{display:block;font-size:21px}a{color:#204d81}audio{width:100%}</style>
<h1>Luthier: how body contributions combine</h1>
<p>11,760 registered combinations. The direct pitched signal, component mechanics, performance controls and calibration stay fixed. This is an offline assembly experiment on one previously examined violin recording.</p>
<div class="summary" id="summary"></div>
<p class="note">Training winners were frozen before the entire development matrix was scored. Development is exposed research data, not fresh validation. All scores use centered mean-power spectra and include DC–Nyquist excess energy.</p>
<h2>Fixed slice</h2><div class="controls" id="controls"></div>
<p id="caption"></p><div id="matrix"></div>
<p class="note">Rows: physical-body coefficient. Columns: inherited-body coefficient (1 = unchanged; 0 = removed in the selected scope). Color scale adapts to this slice; printed values are authoritative. Gray cells failed the transfer screen. A border marks the training-selected candidate. Click a cell for its band breakdown.</p>
<div id="detail"></div>
<h2>Audition: reference → incumbent → training-selected assembly</h2><audio controls src="common-gain-comparison.wav"></audio>
<p><a href="matrix.csv">Complete matrix CSV</a> · <a href="fixed-error-slices.png">Fixed-slice figure</a> · <a href="profiled-error-curves.png">Profiled minima (other axes vary)</a> · <a href="report.json">Numerical report</a></p>
<p class="note">Zero physical gain makes back/aperture weights unidentifiable. A neutral inherited-body coefficient removes the scope distinction. Whole-body removal with zero physical gain also makes crossover settings irrelevant. Structural duplicate cells share a candidate ID; no approximate merging was used. FIR has a known compensated256-frame delay; no native zero-latency model is claimed.</p>
<script>const D=__DATA__;const state={method:1,cutoff:1,scope:1,back:2,aperture:3,metric:0};
const labels={method:'Assembly',cutoff:'Crossover (Hz)',scope:'Removal scope',back:'Back observation weight',aperture:'Aperture observation weight'};
document.getElementById('summary').innerHTML=`<div>Unique candidates<strong>${D.scores.length}</strong></div><div>Incumbent development error<strong>${D.baseline.toFixed(2)}%</strong></div><div>Training-selected development error<strong>${D.scores[D.best][1].toFixed(2)}%</strong></div>`;
for(const key of ['method','cutoff','scope','back','aperture','metric']){const label=document.createElement('label');label.textContent=labels[key]||'Displayed metric';const select=document.createElement('select');const values=key==='metric'?['Training error (%)','Development error (%)','Development change from incumbent (points)']:D.axes[key];values.forEach((v,i)=>{const option=document.createElement('option');option.value=i;option.textContent=v;select.append(option)});select.value=state[key];select.onchange=()=>{state[key]=Number(select.value);render()};label.append(select);document.getElementById('controls').append(label)}
function value(id){return state.metric===2?D.scores[id][1]-D.baseline:D.scores[id][state.metric]}
function selectedCells(){return D.cells.filter(c=>['method','cutoff','scope','back','aperture'].every(k=>c[D.fields.indexOf(k)+1]===state[k]))}
function render(){const cells=selectedCells();const vals=cells.filter(c=>D.scores[c[0]][4]).map(c=>value(c[0]));const lo=Math.min(...vals),hi=Math.max(...vals);const table=document.createElement('table');const head=document.createElement('tr');head.innerHTML='<th>Physical ↓ / legacy →</th>'+D.axes.legacy.map(x=>`<th>${x}</th>`).join('');table.append(head);D.axes.physical.forEach((y,yi)=>{const row=document.createElement('tr');row.innerHTML=`<th>${y}</th>`;D.axes.legacy.forEach((x,xi)=>{const cell=cells.find(c=>c[4]===xi&&c[5]===yi);const td=document.createElement('td');const b=document.createElement('button');const id=cell[0],s=D.scores[id];b.textContent=value(id).toFixed(2)+(s[4]?'':' ×');b.title='Candidate '+id+'; '+(s[5]===null?'grid screen only':'refined peak '+s[5].toFixed(3));b.style.background=`rgba(45,100,170,${.05+.42*(value(id)-lo)/Math.max(hi-lo,1e-9)})`;if(!s[4])b.className='invalid';if(id===D.best)b.classList.add('chosen');b.onclick=()=>detail(cell);td.append(b);row.append(td)});table.append(row)});document.getElementById('matrix').replaceChildren(table);document.getElementById('caption').textContent='Fixed source and mechanics; '+D.axes.method[state.method]+', '+D.axes.cutoff[state.cutoff]+'Hz, '+D.axes.scope[state.scope]+'.';detail(cells.find(c=>c[0]===D.best)||cells[0])}
function detail(c){const id=c[0],s=D.scores[id];const parameters=D.fields.map((k,i)=>k+'='+D.axes[k][c[i+1]]).join(', ');let html=`<h2>Candidate ${id}</h2><p>${parameters}</p><p>Training ${s[0].toFixed(2)}%; development ${s[1].toFixed(2)}%; centered shape ${s[2].toFixed(2)}%; power/reference ${s[3].toFixed(3)}. Development notes: ${s[6]} improve, ${s[7]} regress.</p><p class="note">${s[4]?'Passed dense transfer screen':'Failed dense transfer screen'}. ${s[5]===null?'Peak not independently refined.':'Refined complete transfer peak '+s[5].toFixed(4)+'.'} Band contributions below are equal-note means using one frozen training-reference partition. They sum in squared-error units, not percentage-error units.</p><table><tr><th>Band (Hz)</th><th>Squared error / ref</th><th>Missing / ref</th><th>Excess / ref</th></tr>`;D.bands[id].forEach((v,i)=>{html+=`<tr><td>${D.edges[i].toFixed(0)}–${D.edges[i+1].toFixed(0)}</td><td>${v.toFixed(5)}</td><td>${D.missing[id][i].toFixed(5)}</td><td>${D.excess[id][i].toFixed(5)}</td></tr>`});document.getElementById('detail').innerHTML=html+'</table>'}render();</script></html>'''
