"""Explore absolute-Hz and note-relative spectral views on controlled signals.

This research probe does not change the production analyzer or fitting objective.
Reference pitches are known by construction, not inferred from MIDI labels.
"""
import json
from pathlib import Path
import numpy as np
from pyiv import get_injector
from submediant.spectral_energy import BandAnalysisConfig,BandEnergyAnalyzer,RATE

RATIO_CENTERS=(.5,1.,1.5,2.,3.,4.,6.,8.,10.,12.,16.)
RATIO_LIMITS=(.5,16.)


def relative_view(analysis,reference_f0):
    power=analysis.mean_power_spectrum
    ratios=np.fft.rfftfreq(analysis.options.window_frames,1/RATE)/reference_f0
    lo,hi=RATIO_LIMITS
    assert hi*reference_f0<RATE/2,'Use ratio coverage observable at every compared pitch'
    covered=(ratios>=lo)&(ratios<=hi)
    weights=np.zeros((len(RATIO_CENTERS),len(ratios)))
    weights[0,ratios<=RATIO_CENTERS[0]]=1
    weights[-1,ratios>=RATIO_CENTERS[-1]]=1
    for i,(left,right) in enumerate(zip(RATIO_CENTERS[:-1],RATIO_CENTERS[1:])):
        mask=(ratios>left)&(ratios<right)
        u=np.log(ratios[mask]/left)/np.log(right/left)
        weights[i,mask]=1-u;weights[i+1,mask]=u
        weights[i,ratios==left]=1;weights[i+1,ratios==right]=1
    weights[:,~covered]=0
    np.testing.assert_allclose(weights.sum(0),covered.astype(float),atol=2e-15,rtol=0)
    total=float(power.sum());bands=weights@power;inside=float(bands.sum())
    assert total>0 and inside>0,'Synthetic probe must contain analyzed energy'
    below=float(power[ratios<lo].sum()/total);above=float(power[ratios>hi].sum()/total)
    return dict(reference_f0_hz=reference_f0,f0_origin='known synthetic reference; common anchor within each reference/render pair',
        centers_ratio=RATIO_CENTERS,coverage_ratio=RATIO_LIMITS,
        conditional_shares=(bands/inside).tolist(),fractions_of_total=(bands/total).tolist(),
        covered_fraction=inside/total,excluded_below_fraction=below,excluded_above_fraction=above,
        bin_resolution_ratio=RATE/analysis.options.window_frames/reference_f0)


def l1_pp(a,b): return float(100*np.abs(np.asarray(a)-np.asarray(b)).sum())


def run_probe():
    analyzer=get_injector(BandAnalysisConfig()).inject(BandEnergyAnalyzer)
    time=np.arange(2*RATE)/RATE;pitches=(187.5,375.)
    def source(f0,ratios,gains):
        return sum(g*np.sin(2*np.pi*f0*r*time) for r,g in zip(ratios,gains))
    def describe(samples,f0,name):
        analysis=analyzer.analyze_samples(samples,sample_rate=RATE,source_name=name)
        return dict(absolute_shares=analysis.composition_share.tolist(),relative=relative_view(analysis,f0),
                    rms=float(np.sqrt(np.mean(samples**2))),analysis_id=analysis.analysis_id)
    cases=[]
    for name,ratios,gains in (
        ('proportional harmonic partials',(1,2,3,5,8),(.45,.2,.1,.04,.02)),
        ('proportional inharmonic modes',(1,2.7565385,5.4039176,8.9329504),(.45,.2,.1,.04))):
        a,b=[describe(source(f,ratios,gains),f,name) for f in pitches]
        absolute=l1_pp(a['absolute_shares'],b['absolute_shares'])
        relative=l1_pp(a['relative']['conditional_shares'],b['relative']['conditional_shares'])
        assert relative<absolute/5,'Relative view should retain proportional structure more closely in this fixture'
        cases.append(dict(case=name,notes=[a,b],absolute_l1_pp=absolute,relative_l1_pp=relative))
    fixed=.2*np.sin(2*np.pi*900*time)
    hybrid=[describe(source(f,(1,2,3,5,8),(.45,.2,.1,.04,.02))+fixed,f,'fixed-Hz component plus moving partials') for f in pitches]
    component=[describe(fixed,f,'known fixed-Hz component associated with note') for f in pitches]
    assert l1_pp(component[0]['absolute_shares'],component[1]['absolute_shares'])==0
    assert l1_pp(component[0]['relative']['conditional_shares'],component[1]['relative']['conditional_shares'])>20
    cases.append(dict(case='900 Hz component stays fixed while the note changes',notes=hybrid,component_only=component,
        absolute_l1_pp=l1_pp(hybrid[0]['absolute_shares'],hybrid[1]['absolute_shares']),
        relative_l1_pp=l1_pp(hybrid[0]['relative']['conditional_shares'],hybrid[1]['relative']['conditional_shares'])))
    reference_f0=pitches[0];detuned_f0=reference_f0*2**(50/1200)
    ref=describe(source(reference_f0,(1,2,3,5,8),(.45,.2,.1,.04,.02)),reference_f0,'reference')
    detuned=source(detuned_f0,(1,2,3,5,8),(.45,.2,.1,.04,.02))
    common=describe(detuned,reference_f0,'detuned rendering, reference pitch anchor')
    self_aligned=describe(detuned,detuned_f0,'diagnostic only: own pitch hides detuning')
    common_error=l1_pp(ref['relative']['conditional_shares'],common['relative']['conditional_shares'])
    self_error=l1_pp(ref['relative']['conditional_shares'],self_aligned['relative']['conditional_shares'])
    assert common_error>self_error
    cases.append(dict(case='deliberate detuning',reference=ref,rendered=common,
        synthesized_pitch_error_cents=float(1200*np.log2(detuned_f0/reference_f0)),
        common_reference_anchor_l1_pp=common_error,self_anchor_l1_pp_diagnostic_only=self_error))
    return dict(status='synthetic dual-coordinate demonstration; no real recording fit or physical attribution',
        method=analyzer.options.method(),absolute_centers_hz=analyzer.options.centers_hz,
        relative_centers_ratio=RATIO_CENTERS,common_coverage_ratio=RATIO_LIMITS,cases=cases,
        limitations=['Finite fixed-Hz windows have pitch-dependent ratio resolution; relative invariance is approximate.',
                     'Relative shares are conditional on common observable coverage; covered/excluded power and absolute level are retained.',
                     'Known fixed-frequency features do not identify body versus room, microphone or processing in unknown recordings.',
                     'Real data needs independently checked reference pitch and confidence, phase/onset selection and separate pitch-error scoring.',
                     'The common-reference anchor is used within a paired comparison; across pitches each reference note has its own checked anchor.'])


if __name__=='__main__':
    output=Path('build/physics-graph-learning');output.mkdir(parents=True,exist_ok=True)
    result=run_probe();destination=output/'pitch-relative-bands.json'
    destination.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(report=str(destination),cases=[{k:v for k,v in c.items()
        if k not in ('notes','component_only','reference','rendered')} for c in result['cases']]),indent=2))
