"""Bounded multi-start fit of a piano bridge-to-radiation transfer at fixed strike."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np
from pyiv import get_injector
from scipy.optimize import least_squares

from submediant.piano_panel_radiation import PanelRadiationTransfer as RadiationFit
from submediant.component_model import RATE
from submediant.instrument_candidate import InstrumentCandidate
from submediant.piano_physical_observation import string_bridge_force
from submediant.reference_energy_bands import ReferenceBandAnalyzer, ReferenceBandConfig

NAMES = ('bridge_x', 'bridge_y', 'frequency_scale', 'transverse_rigidity_scale',
         'loss_scale', 'view_x', 'view_y')
BASE = np.array([.39,.29,1.,1.,1.,0.,0.])
LOW = np.array([.30,.20,.80,.70,.65,-.50,-.50])
HIGH = np.array([.48,.38,1.20,1.30,1.65,.50,.50])
STARTS = (BASE, np.array([.35,.33,.92,1.10,1.15,.12,-.12]),
          np.array([.44,.26,1.08,.92,1.30,-.25,.23]))
OBS_FRAMES = 1800


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open('x') as fp:
        json.dump(data,fp,indent=2,allow_nan=False)



def capture(study,spec,role,analyzer,p):
    rows=[]
    solver = p.action.hammer
    for item in study['examples'](spec,'c5',role):
        pitch = item['pitch']
        frac = (pitch-p.low_pitch)/(p.high_pitch-p.low_pitch)
        knots = p.mechanics.registers
        tuning,strike = (float(np.interp(pitch,[r.pitch for r in knots],[getattr(r,key) for r in knots]))
                         for key in ('tuning_cents','strike_fraction'))
        hz = 440*2**((pitch-69+tuning/100)/12)
        stiffness = p.bass_inharmonicity+frac**2*(p.treble_inharmonicity-p.bass_inharmonicity)
        t60 = p.bass_t60_seconds*(p.treble_t60_seconds/p.bass_t60_seconds)**frac
        force = string_bridge_force(solver,solver.contact_force_newtons(hz,item['velocity'],False),
                                    hz,stiffness,strike,t60,p.partial_damping,OBS_FRAMES,p.partials)
        divisor=max(1.,float(np.max(abs(force))))
        recorded = analyzer.energy.analyze_samples(item['samples'][:OBS_FRAMES],sample_rate=RATE)
        incident = analyzer.energy.analyze_samples(force/divisor,sample_rate=RATE)
        rows.append(dict(pitch=pitch,layer=item['layer'],reference=recorded,source=incident.mean_power_spectrum*divisor**2))
    return rows


class Objective:
    """Equal-note spectral shape, with a separate gain-invariant level contrast."""

    def __init__(self, rows, model, analyzer, count):
        self.model=model
        self.count=count
        self.source=np.array([r['source'][:count] for r in rows])
        reference=np.array([r['reference'].mean_power_spectrum[:count] for r in rows])
        self.reference_level = 10*np.log10(reference.sum(axis=1))
        self.reference_shape = np.sqrt(reference/reference.sum(axis=1,keepdims=True))
        self.schemas=[analyzer.fit(row['reference']) for row in rows]
        self.rows=rows

    def predicted(self,params):
        return self.source*self.model.power(params)

    def residual(self,params):
        power=self.predicted(params)
        level=10*np.log10(power.sum(axis=1))
        shape=np.sqrt(power/power.sum(axis=1,keepdims=True))
        contrast=level-self.reference_level
        return np.r_[(shape-self.reference_shape).ravel()/np.sqrt(len(power)),
                     .35*(contrast-contrast.mean())/(20*np.sqrt(len(power)))]

    def score(self,params):
        power=self.predicted(params)
        level=10*np.log10(power.sum(axis=1))
        difference=level-self.reference_level
        shape=np.sqrt(power/power.sum(axis=1,keepdims=True))
        errors=100*np.sqrt(.5*np.sum((shape-self.reference_shape)**2,axis=1))
        rows=[]
        for i,(row,schema) in enumerate(zip(self.rows,self.schemas)):
            # Use full-reference percentile edges on the observed 0–6 kHz
            # subset. Report its omitted reference power separately.
            edges=np.asarray(schema.bin_edges).clip(max=self.count)
            bands=lambda x: np.diff(np.r_[0,np.cumsum(x)][edges]).tolist()
            rows.append(dict(pitch=row['pitch'],layer=row['layer'],shape=float(errors[i]),
                             relative_level_error_db=float(difference[i]-difference.mean()),
                             frequency_edges_hz=list(schema.frequency_edges),
                             reference_shares_0_to_6khz=bands(self.reference_shape[i]**2),
                             predicted_shares_0_to_6khz=bands(shape[i]**2),
                             reference_above_6khz_share=float(1-row['reference'].mean_power_spectrum[:self.count].sum()
                                                            /row['reference'].mean_power_spectrum.sum())))
        return dict(objective=float(np.sum(self.residual(params)**2)),shape=float(np.mean(errors)),
                    relative_level_rmse_db=float(np.std(difference)),notes=rows)


def fit(objective, free):
    trials=[]
    for start in STARTS:
        calls=0
        best=float('inf')
        retained=None

        def residual(values):
            nonlocal calls,best,retained
            if calls >= 420:
                raise StopIteration
            calls+=1
            p=BASE.copy()
            p[:free]=LOW[:free]+values*(HIGH[:free]-LOW[:free])
            r=objective.residual(p)
            cost=float(r@r)
            if cost < best:
                best,retained=cost,p.copy()
            return r

        begin=(start[:free]-LOW[:free])/(HIGH[:free]-LOW[:free])
        try:
            result=least_squares(residual,begin,bounds=(0,1),max_nfev=35,diff_step=.002,ftol=.001,xtol=.001)
            status=str(result.message)
        except StopIteration:
            status='Actual residual-call limit reached'
        trials.append(dict(start=start[:free].tolist(),parameters=retained.tolist(),
                           objective=best,calls=calls,status=status))
        print(f'{free} parameters: {best:.4f} in {calls} calls',flush=True)
    return min(trials,key=lambda row:row['objective']),trials


def run(candidate_path, study_path, output):
    output.mkdir(parents=True,exist_ok=False)
    study=runpy.run_path(str(study_path))
    spec=json.loads((study_path.parent/'corpus-v2.json').read_text())
    candidate=InstrumentCandidate.parse(candidate_path.read_text())
    analyzer=get_injector(ReferenceBandConfig()).inject(ReferenceBandAnalyzer)
    frequencies=np.fft.rfftfreq(analyzer.energy.options.window_frames,1/RATE)
    frequencies=frequencies[frequencies<=6000]
    count=len(frequencies)
    roles=('train','development','evaluation')
    pins={str(path):digest(path) for role in roles for *_,path in study['paths_for'](spec,'c5',role)}
    write(output/'protocol.json',dict(
        source=candidate.identity, source_files=pins, program_sha256=digest(Path(__file__)),
        parameter_names=NAMES, lower=LOW.tolist(), upper=HIGH.tolist(), starts=[x.tolist() for x in STARTS],
        objective='0–6 kHz normalized spectral amplitude MSE with relative note-level error; no signal gain or EQ applied.',
        scope='First 75 ms of isolated notes. Local stationary spectral transfer, not a time-domain pressure render.',
        split='Whole pitches kept together. Evaluation and development notes were historically exposed, and are withheld from this fit.',
        budget='Three starts each, 35 optimizer iterations and 420 actual calls per start; keep best feasible encountered parameters.',
        air_gap='Excluded from fitting: the recording does not identify direct-string strength or phase.'))
    training=capture(study,spec,'train',analyzer,candidate.model)
    model=RadiationFit(frequencies,11000.)
    objective=Objective(training,model,analyzer,count)
    baseline=objective.score(BASE)['objective']
    selected={'original':BASE.tolist()}
    traces={}
    for label,free in [('structure',5),('structure_and_view',7)]:
        best,trials=fit(objective,free)
        selected[label]=best['parameters'] if best['objective'] < baseline else BASE.tolist()
        traces[label]=trials
    write(output/'frozen.json',dict(selected=selected,training_baseline=baseline,trials=traces))
    print('Fit frozen. Scoring withheld pitches.',flush=True)
    report={}
    for role in roles:
        items=training if role=='train' else capture(study,spec,role,analyzer,candidate.model)
        obs=Objective(items,model,analyzer,count)
        fine=Objective(items,RadiationFit(frequencies,13500.),analyzer,count)
        report[role]={}
        for label,params in selected.items():
            result=obs.score(params)
            check=fine.score(params)
            result['larger_mode_bank']={k:check[k] for k in ('objective','shape','relative_level_rmse_db')}
            report[role][label]=result
    assert all(digest(Path(path))==expected for path,expected in pins.items())
    write(output/'analysis.json',report)
    write(output/'complete.json',{p.name:digest(p) for p in output.iterdir()})


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('corpus_script',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    run(args.candidate,args.corpus_script,args.output)
