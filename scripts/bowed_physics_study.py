"""Register, fit and audition three playable bowed families using frozen references."""
from pathlib import Path
from dataclasses import replace,asdict
from hashlib import sha256
import argparse,csv,json,math,io,zipfile,platform,subprocess
from urllib.request import urlopen
import numpy as np
from scipy import signal
from pyiv import get_injector
from submediant.bowed_physics import *
from submediant.bowed_dsp import BowedInstrumentFactory,HarmonicSourceFactory,ContactNoiseFactory,BowedBodyFactory
from submediant.bowed_performance import BowedPerformer,BowedInterpretationOptions,BowedNote,BowTechnique,Excitation
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.phrase_directions import BeatClock,PerformanceMode
from submediant.audio_component import BlockOptions
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.spectral_energy import BandEnergyAnalyzer
from scripts.physics_batch_study import BatchConfig,vector
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new,wav_file
from scripts.fit_cello_reference import pitch as estimate_pitch
from scripts.check_string_trio import build_session
ROOT=Path(__file__).resolve().parents[1];MAIN=ROOT.parent/'submediant'
CSV=MAIN/'build/string-trio/research/examples/cello-body-study/fixture/Iowa-2012-matched.csv'
CACHE=ROOT/'.env/data/bowed-physics-iowa'

class StudyConfig(BatchConfig):
    def configure(self):
        super().configure()
        self.register_instance(ContinuousBowedOptions,ContinuousBowedOptions(portamento_frames=288))
        self.register(HarmonicSourceFactory,PhysicsHarmonicFactory,singleton=True)
        self.register(ContactNoiseFactory,ContactNoiseFactory,singleton=True)
        self.register(BowedBodyFactory,BowedBodyFactory,singleton=True)
        self.register(BowedInstrumentFactory,BowedInstrumentFactory,singleton=True)

def read(p):return json.loads(p.read_text())
def pin(p):return sha256(p.read_bytes()).hexdigest()
def fetch(url):
    data=subprocess.run(['curl','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https','--max-time','60','--max-filesize','8000000',url],check=True,capture_output=True).stdout
    require(len(data)<=8000000,'Reference download bound');return data

def register(out):
    require(not out.exists(),'Preserve experiments');base,_=build_session();models={}
    for family in TUNINGS:
        d=next(d for d in base.studio.devices if d.id==family)
        models[family]={'scratch':scratch_model(family).payload(),'extended':BowedPhysicsModel(family,'extended',d.profile,body_gain=d.body_gain.as_dsp_float(),color=d.color.as_dsp_float(),bite=d.bite.as_dsp_float()).payload()}
    rows=[]
    for r in csv.DictReader(CSV.open()):
        r=dict(r,family=r['Instrument'].lower(),pitch={'D4':62,'G4':67,'A4':69}[r['Pitch']])
        r['role']='train' if r['Articulation']=='arco' and r['Pitch'] in ('D4','G4') else 'evaluation'
        rows.append(r)
    license_bytes=fetch('https://theremin.music.uiowa.edu/MIS.html')
    require(b'without restrictions' in license_bytes,'Review current source permission')
    out.mkdir(parents=True);(out/'iowa-permission.html').write_bytes(license_bytes)
    files=snapshot()
    with zipfile.ZipFile(out/'source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    protocol=dict(format='submediant.bowed-three-family-study',version=1,rows=rows,priors=models,
        source_csv_sha256=pin(CSV),permission_sha256=pin(out/'iowa-permission.html'),source_zip_sha256=pin(out/'source.zip'),
        code_sha256={name:sha256(data).hexdigest() for name,data in files.items()},python=platform.python_version(),
        selection='Iowa2012 ff D-string D4/G4 training, A4 evaluation; all pizzicato report-only after freeze. Whole pitches grouped.',
        exposure='Retrospective development: these 18 takes informed earlier empirical family research. A4 is not fresh evidence.',
        preprocessing='Pinned AIFF; bounded mono channel mean, resample_poly24k; first5% peak of first2s;1s observation; independent steady pitch within50cents. No normalization.',
        objective='Shared five-window11 absolute and11 F0-relative band shares plus temporal energy shares; no gain fit. Equal pitch weight.',
        search='One start, coordinate steps .20,.06,.015 of declared bounds, directions -,+, cap36 proposals/path. Training strict improvements only. Bodies gain rounded to .001; color .1; bite .001 matching runtime controls.',
        limits=['Only three pitches and one ff D-string technique per family; other registers and strings extrapolate.','Specimen dimensions/materials/force unknown; source-body identification nonunique.','Periodic modal drive and passive dry/body mixture, not nonlinear stick-slip simulation.','Pizzicato/contact priors and continuous gestures mechanically supported but not established by arco fitting.','Iowa permits project use without restrictions; no SPDX license asserted; TinySOL excluded.'])
    write_new(out/'protocol.json',protocol);write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json')));print(out,flush=True)

def load_reference(row):
    import soundfile as sf
    CACHE.mkdir(parents=True,exist_ok=True);path=CACHE/Path(row['LocalPath']).name
    if not path.exists():
        data=fetch(row['Source']);require(sha256(data).hexdigest()==row['SHA256'],'Reference digest mismatch');path.write_bytes(data)
    require(path.stat().st_size<=8000000 and pin(path)==row['SHA256'],'Cached reference changed')
    with sf.SoundFile(path) as f:
        require(f.channels==2 and f.samplerate==44100 and f.frames<=44100*12,'Reference header bound')
        x=f.read(dtype='float64',always_2d=True).mean(axis=1)
    x=signal.resample_poly(x,80,147);require(np.isfinite(x).all(),'Invalid reference')
    early=abs(x[:48000]);onset=int(np.flatnonzero(early>=.05*max(early))[0]);x=x[onset:onset+24000]
    require(len(x)==24000,'Reference too short')
    f0=estimate_pitch(x[7200:9248]);require(f0 is not None,'Unresolved pitch')
    f0=float(f0);require(abs(1200*math.log2(f0/(440*2**((row['pitch']-69)/12))))<50,'Reference pitch qualification failed')
    return x,dict(onset_frame=onset,f0=f0,sha256=row['SHA256'])

def probe(factory,model,pitch,excitation='arco',frames=24000,block=2048):
    d=definition(model);voice=next(s for s in d.strings if s.open_pitch.as_int()==62) if model.family=='violin' else next(s for s in d.strings if s.open_pitch.as_int()==50) if model.family=='cello' else next(s for s in d.strings if s.open_pitch.as_int()==62)
    n=BowedNote('probe',0,24000,pitch,.8,'melody',bow=BowTechnique(string=voice.id,excitation=Excitation(excitation)))
    notes=BowedPerformer(BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat())).resolve(d,(n,),(),BeatClock(120))
    component=factory.create(d)
    return component.process(notes,{},frames).outputs['out']

def rounded_model(m,**changes):
    for k,digits in (('body_gain',3),('bite',3),('color',1)):
        if k in changes:changes[k]=round(changes[k],digits)
    return replace(m,**changes)

def fit(out):
    p=read(out/'protocol.json');require(pin(out/'protocol.json')==read(out/'registered.json')['protocol_sha256'],'Protocol changed')
    require(not (out/'started.json').exists(),'Preserve started run')
    for name,digest in p['code_sha256'].items():require(pin(ROOT/name)==digest,'Study implementation changed since registration')
    write_new(out/'started.json',dict(status='training'))
    injector=get_injector(StudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer);timbre=injector.inject(InstrumentTimbreAnalyzer)
    try:
        frozen={};traces={};training={}
        for family in TUNINGS:
            rows=[r for r in p['rows'] if r['family']==family and r['role']=='train'];refs=[load_reference(r) for r in rows];training[family]=(rows,refs)
            targets=[vector(analyzer,x,meta['f0']) for x,meta in refs];frozen[family]={};traces[family]={}
            for path in ('scratch','extended'):
                prior=BowedPhysicsModel.parse(canonical_json(p['priors'][family][path]));calls=0
                def loss(m):
                    nonlocal calls
                    values=[]
                    for r,y in zip(rows,targets):
                        x=probe(factory,m,r['pitch']);calls+=1;z=vector(analyzer,x,440*2**((r['pitch']-69)/12));values.append(float(np.mean((z-y)**2)))
                    return float(np.mean(values))
                best=prior;score=initial=loss(prior);trace=[]
                for step in (.20,.06,.015):
                    for name,lo,hi in prior.bounds:
                        for sign in (-1,1):
                            if len(trace)>=36:break
                            candidate=rounded_model(best,**{name:min(hi,max(lo,getattr(best,name)+sign*step*(hi-lo)))})
                            value=loss(candidate);improved=value<score
                            trace.append(dict(parameter=name,value=getattr(candidate,name),loss=value,accepted=improved))
                            if improved:best,score=candidate,value
                frozen[family][path+'-prior']=prior.payload();frozen[family][path+'-fit']=best.payload()
                traces[family][path]=dict(initial_loss=initial,training_loss=score,render_calls=calls,proposals=len(trace),trace=trace)
                print(family,path,initial,'->',score,flush=True)
        write_new(out/'frozen.json',dict(models=frozen,fit=traces,protocol_sha256=pin(out/'protocol.json')))
        # Nothing evaluation-labelled was decoded by this run before every model was frozen.
        write_new(out/'evaluation-opened.json',dict(frozen_sha256=pin(out/'frozen.json')))
        reports=[]
        for row in p['rows']:
            x,meta=load_reference(row);truth=vector(analyzer,x,meta['f0']);comparisons={}
            for key,payload in frozen[row['family']].items():
                m=BowedPhysicsModel.parse(canonical_json(payload));y=probe(factory,m,row['pitch'],'arco' if row['Articulation']=='arco' else 'pizzicato')
                v=vector(analyzer,y,440*2**((row['pitch']-69)/12));comparisons[key]=dict(loss=float(np.mean((v-truth)**2)),timbre=timbre.compare(x,y,sample_rate=24000,fundamental_hz=meta['f0'],partial_ratios=tuple(range(1,13)),anchor_source='Independent ACF qualified Iowa note'))
            reports.append(dict(source=row,preprocessing=meta,comparisons=comparisons));print('scored',row['family'],row['Articulation'],row['Pitch'],flush=True)
        write_new(out/'analysis.json',dict(rows=reports,limits=p['limits'],exposure=p['exposure']))
        write_new(out/'complete.json',dict(frozen_sha256=pin(out/'frozen.json'),analysis_sha256=pin(out/'analysis.json'),protocol_sha256=pin(out/'protocol.json')))
    except BaseException as e:write_new(out/'failed.json',dict(error=str(e)));raise

def score_frozen(source,out):
    """Finish descriptive reporting without refitting or relaxing qualification."""
    require(not out.exists(),'Preserve scored evidence')
    protocol=read(source/'protocol.json');frozen=read(source/'frozen.json')
    require(pin(source/'protocol.json')==frozen['protocol_sha256'],'Frozen protocol changed')
    require(pin(source/'frozen.json')==read(source/'evaluation-opened.json')['frozen_sha256'],'Opened model changed')
    out.mkdir(parents=True)
    for name in ('protocol.json','frozen.json'):(out/name).write_bytes((source/name).read_bytes())
    write_new(out/'reporting-recovery.json',dict(source=str(source),frozen_sha256=pin(source/'frozen.json'),reason='Preserve failed pitch qualification as unavailable, without changing gates, references or models. Previously opened data stays exposed.'))
    with zipfile.ZipFile(out/'reporting-source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name,data in snapshot().items():z.writestr(name,data)
    injector=get_injector(StudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer);timbre=injector.inject(InstrumentTimbreAnalyzer);reports=[]
    for row in protocol['rows']:
        try:x,meta=load_reference(row)
        except ValueError as e:
            reports.append(dict(source=row,status='unqualified',reason=str(e)));print('Unqualified',row['family'],row['Articulation'],row['Pitch'],flush=True);continue
        truth=vector(analyzer,x,meta['f0']);comparisons={}
        for key,payload in frozen['models'][row['family']].items():
            m=BowedPhysicsModel.parse(canonical_json(payload));y=probe(factory,m,row['pitch'],'arco' if row['Articulation']=='arco' else 'pizzicato')
            comparisons[key]=dict(loss=float(np.mean((vector(analyzer,y,440*2**((row['pitch']-69)/12))-truth)**2)),timbre=timbre.compare(x,y,sample_rate=24000,fundamental_hz=meta['f0'],partial_ratios=tuple(range(1,13)),anchor_source='Independent ACF qualified Iowa note'))
        reports.append(dict(source=row,status='qualified',preprocessing=meta,comparisons=comparisons))
    require(sum(r['status']=='qualified' and r['source']['Articulation']=='arco' for r in reports)==9,'Incomplete primary arco evaluation')
    write_new(out/'analysis.json',dict(rows=reports,limits=protocol['limits'],exposure=protocol['exposure']))
    write_new(out/'complete.json',dict(status='arco-complete-with-explicit-pizzicato-qualification-gaps',frozen_sha256=pin(out/'frozen.json'),analysis_sha256=pin(out/'analysis.json'),protocol_sha256=pin(out/'protocol.json')))
    print(out/'analysis.json',flush=True)

def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);s=parser.add_subparsers(dest='action',required=True)
    for n in ('register','fit'):s.add_parser(n).add_argument('output',type=Path)
    r=s.add_parser('score-frozen');r.add_argument('source',type=Path);r.add_argument('output',type=Path)
    r=s.add_parser('refine');r.add_argument('source',type=Path);r.add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.action=='refine':
        from scripts.refine_bowed_physics import refine
        refine(a.source.resolve(),a.output.resolve())
    elif a.action=='score-frozen':score_frozen(a.source.resolve(),a.output.resolve())
    else:(register if a.action=='register' else fit)(a.output.resolve())
