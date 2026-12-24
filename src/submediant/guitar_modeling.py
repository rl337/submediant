"""Shared six-string comparison objective and bounded, grid-aware fitting."""
from dataclasses import replace
import math
import numpy as np
from .component_model import require
from .guitar_candidate import CedarGuitarModel,GuitarPhysicsModel,GuitarCandidateFactory,TUNING
from .guitar_strings import StringVoicing
from .ukulele_calibration import UkuleleCalibrationFeatures
from .instrument_timbre import InstrumentTimbreAnalyzer

CEDAR_PARAMETERS=(('decay_seconds',.1,10.,1),('pluck_strength',0,.8,2),('pluck_decay_seconds',.01,1.,2),
    ('harmonic_decay_seconds',0,10.,1),('brightness',0,1.,2),('octave_up_level',0,.5,3),
    ('sub_octave_level',0,.3,3),('fourth_harmonic_level',0,.3,3),('quarter_frequency_level',0,.1,3))
PHYSICS_PARAMETERS=(('pluck_fraction',.05,.45,4),('pickup_fraction',.03,.45,4),('pickup_width',.002,.08,5),
    ('fundamental_t60_seconds',.3,6.,4),('damping_slope',0,.08,5),('electrical_tau_seconds',.000005,.0005,7))


class GuitarModelingAdapter:
    implementation_id='submediant.two-path-guitar-modeling-v1'
    def __init__(self,factory: GuitarCandidateFactory,features: UkuleleCalibrationFeatures,timbre: InstrumentTimbreAnalyzer):
        self.factory,self.features,self.timbre=factory,features,timbre
    def validate_entry(self,model,entry):
        require(entry.voice in tuple(f'string-{i}' for i in range(1,7)),'Guitar reference needs a declared string assignment hypothesis')
        opening=TUNING[int(entry.voice[-1])-1]
        require(opening<=entry.pitch<=opening+24,'Reference outside guitar fret support')
        nominal=440*2**((entry.pitch-69)/12)
        require(abs(1200*math.log2(entry.fundamental_hz/nominal))<=50,'Reference tuning exceeds 50-cent gate')
        require(12*entry.fundamental_hz<12000,'Relative-band coverage exceeds Nyquist')
    def compile(self,model):
        if isinstance(model,CedarGuitarModel):
            return model,dict(kind='native-Cedar-calibration',equations='Existing StringGenerators recipe at ratios 1,2,.5,3,4,.25, native attack/decay/pluck/harmonic envelopes, pressure, lift and pickup-tone graph. No physical reconstruction.',
                frequencies='Equal tempered plus existing authored pressure, never reference retuned',parameters=model.payload(),
                implementation=self.factory.implementation_identity(model),omitted=['measured wood/body response','physical pickup location','physical string geometry'])
        report = dict(kind='new-normalized-string-velocity-pickup',
            equations='A_n=2*sin(n*pi*p)/(pi^2*n^2*p*(1-p)); displacement=A_n*exp(-gamma*t)*(cos(omega*t)+gamma/omega*sin(omega*t)); induced-voltage proxy is exact derivative divided by omega_fundamental, observed with sin(n*pi*q)*sinc(n*width/2). gamma=ln(1000)*(1+slope*(n*n-1))/T60_1. Electrical response is 128 taps of (1-alpha)*alpha^k, alpha=exp(-1/(sampleRate*tau)).',
            modes={str(p):[m.__dict__ for m in self.factory.compiler.string_modes(model,p,f'string-{i}')]
                   for i,p in enumerate(TUNING,1)},
            handling=None if model.handling is None else dict(profile=model.handling.payload(),implementation=self.factory.handling.implementation_id,
                equations='Authored finite contact/rattle observations and recent same-string fretted-change movement. Fixed SplitMix64 counter noise, finite coloring and envelopes, added before electrical response. No friction solve or sympathetic coupling.'),
            positions='p,q,width are normalized separately to each note speaking length; NOT fixed hardware coordinates. String/fret assignment is a declared hypothesis.',
            frequency_policy='Equal-tempered damped frequencies; unknown length/tension/density, no dimensional prediction.',
            implementation=self.factory.implementation_identity(model),omitted=['two-way string/bridge/body coupling','stiffness','measured pickup construction','wood identification','nonlinear dynamics'])
        if model.scale is not None:
            courses = []
            for i,(pitch,course) in enumerate(zip(TUNING,model.scale.courses,strict=True),1):
                tension = course.tension_n(440*2**((pitch-69)/12))
                courses.append(dict(voice=f'string-{i}',opening=pitch,tension_n=tension,
                    rigidity_nm2=course.rigidity_nm2,pickup_distance_m=model.pickup_fraction*course.length_m,
                    pickup_width_m=model.pickup_width*course.length_m,
                    open_inharmonicity=math.pi**2*course.rigidity_nm2/(tension*course.length_m**2)))
            report.update(kind='pinned-stiff-guitar-v1',courses=courses,
                positions='Pluck follows speaking length. Pickup distance and width are fractions of open length from saddle.',
                frequency_policy='Tension inferred at open tuning. Fret shortens length at fixed tension. '
                                 'Use modal frequencies as damped oscillation frequencies.',
                omitted=['bridge feedback','winding stiffness beyond effective core','fretting stretch',
                         'measured pickup construction','nonlinear contact'])
            report['equations'] += (' EI=E*pi*d^4/64. T=mu*(2*L*f_open)^2-EI*(pi/L)^2. '
                'k=n*pi*2^(fret/12)/L. omega^2=(T*k^2+EI*k^4)/mu. '
                'Add gamma_bend=omega*loss_tangent*EI*k^2/(2*(T+EI*k^2)).')
            if model.pluck_anchor == 'saddle':
                report['positions'] = ('Pluck distance, pickup distance and aperture width are fractions '
                                       'of open length from the saddle. p=pluck_fraction*2^(fret/12).')
                for row,course in zip(courses,model.scale.courses,strict=True):
                    row['pluck_distance_m'] = model.pluck_fraction*course.length_m
        if model.bridge_load is not None:
            # Preflight the load bound across the whole playable range before export.
            for i,pitch in enumerate(TUNING,1):
                for fret in range(1,model.frets+1):
                    self.factory.compiler.string_modes(model,pitch+fret,f'string-{i}')
            report['bridge_load'] = model.payload()['bridge_load']
            report['load_limit_fraction_of_angular_frequency'] = .05
            report['equations'] += (' Bridge conductance G=sum(shape_i^2*R/(R^2+X^2)), '
                'R=m*omega_body/Q, X=m*(omega-omega_body^2/omega). '
                'Add gamma_bridge=G*mu*(omega/k)^2/L_speaking. Weak loading only.')
            report['omitted'] += ['reactive detuning','off-diagonal transfer','radiated pressure']
        return model,report

    def measure(self,model,entry,samples):
        native=self.factory.render_note(model,entry.pitch,entry.voice)
        reference=self.features.measure(samples,entry.fundamental_hz);predicted=self.features.measure(native,entry.fundamental_hz)
        nominal=440*2**((entry.pitch-69)/12)
        if isinstance(model,GuitarPhysicsModel) and model.scale is not None:
            nominal=self.factory.compiler.string_modes(model,entry.pitch,entry.voice)[0].frequency_hz
        residual=predicted['vector']-reference['vector']
        def portable(row):return {k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in row.items() if k!='vector'}
        # Harmonic neighborhoods are common across paths. Cedar subharmonics are
        # visible in full spectra/coverage; unresolved low bands are not invented.
        return dict(loss=float(residual@residual),rms_error_db=predicted['rms_db']-reference['rms_db'],
            nominal_minus_reference_cents=float(1200*math.log2(nominal/entry.fundamental_hz)),
            native_peak=float(abs(native).max()),reference=portable(reference),predicted=portable(predicted),
            timbre=self.timbre.compare(samples,native,sample_rate=24000,fundamental_hz=entry.fundamental_hz,
                partial_ratios=tuple(range(1,13)),anchor_source='Measured reference anchor; common harmonic diagnostic hypothesis; candidate tuning unchanged'))
    def fit(self,model,training,max_trials,cancel):
        parameters=CEDAR_PARAMETERS if isinstance(model,CedarGuitarModel) else PHYSICS_PARAMETERS
        target=[self.features.measure(samples,e.fundamental_hz)['vector'] for e,samples in training]
        renders=0;trials=[];rejected_geometry=0
        def vector(m):
            if isinstance(m,CedarGuitarModel):return np.array([m.voicing.to_dict()[name] for name,_,_,_ in parameters])
            return np.array([getattr(m,name) for name,_,_,_ in parameters])
        def unpack(values):
            values={name:round(float(min(hi,max(lo,v))),digits) for v,(name,lo,hi,digits) in zip(values,parameters)}
            if isinstance(model,CedarGuitarModel):return replace(model,voicing=StringVoicing.from_dict(values,model.voicing))
            return replace(model,**values)
        def score(m):
            nonlocal renders
            if cancel():raise InterruptedError('Guitar fitting cancelled')
            losses=[]
            for (entry,_),ref in zip(training,target):
                if cancel():raise InterruptedError('Guitar fitting cancelled')
                rendered=self.factory.render_note(m,entry.pitch,entry.voice);renders+=1
                residual=self.features.measure(rendered,entry.fundamental_hz)['vector']-ref
                losses.append(float(residual@residual))
            return float(np.mean(losses))
        selected=model;best=score(model);baseline=best;current=vector(model);span=np.array([hi-lo for _,lo,hi,_ in parameters]);count=0
        # A deterministic direct search scores the REAL quantized native controls.
        # Same cap for both paths; parameter counts and actual render costs differ.
        for step in (.25,.1,.04,.015,.005):
            changed=False
            for index in range(len(parameters)):
                for direction in (-1,1):
                    if count>=max_trials:break
                    proposed=current.copy();proposed[index]+=direction*step*span[index]
                    if isinstance(model,GuitarPhysicsModel):
                        values={n:round(float(min(hi,max(lo,v))),d) for v,(n,lo,hi,d) in zip(proposed,parameters)}
                        q,w=values['pickup_fraction'],values['pickup_width']
                        if (q-w/2<0 or q+w/2>(.25 if model.scale is not None else 1)
                            or model.pluck_anchor == 'saddle' and values['pluck_fraction'] >= .25):
                            rejected_geometry+=1;continue
                    candidate=unpack(proposed)
                    if np.array_equal(vector(candidate),current):continue
                    loss=score(candidate);count+=1
                    trials.append(dict(index=count,parameter=parameters[index][0],step=step,direction=direction,loss=loss,parameters=vector(candidate).tolist()))
                    if loss<best-1e-12:best=loss;selected=candidate;current=vector(candidate);changed=True
                if count>=max_trials:break
            if count>=max_trials:break
        status='calibrated-development' if selected is not model else 'prior-retained-no-improvement'
        return selected,dict(method='cedar-grid-v1' if isinstance(model,CedarGuitarModel) else 'guitar-physics-grid-v1',status=status,
            parameters=[dict(name=n,lower=lo,upper=hi,decimal_places=d) for n,lo,hi,d in parameters],
            initial_parameters=vector(model).tolist(),selected_parameters=vector(selected).tolist(),baseline_loss=baseline,selected_training_loss=best,
            trials=trials,actual_candidate_evaluations=count,rejected_geometry_proposals=rejected_geometry,actual_render_calls=renders,max_candidate_evaluations=max_trials,
            termination='budget-exhausted' if count>=max_trials else 'declared-grid-schedule-complete',
            qualification='Bounded greedy coordinate exploration, no global/convergence claim; accept strict training improvement, evaluation never selects. Output gain and source-specific processing not fitted.',
            bound_contacts=[n for v,(n,lo,hi,d) in zip(vector(selected),parameters) if min(abs(v-lo),abs(v-hi))<=10**(-d)])
