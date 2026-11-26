"""Reusable guitar audition and controlled cross-family weak-coupling probes."""
import argparse
from dataclasses import replace
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.instrument_description import canonical_json
from submediant.sympathetic_resonance import (ResonanceMode,ResonanceRoute,ResonanceReceiver,ResonanceProfile,ResonanceControl,SympatheticResonance)
from submediant.physical_modeler import ModelingRequest,PhysicalModeler,PhysicalModelerConfig
from submediant.instrument_candidate import InstrumentCandidate,CandidateFactory,CandidateConfig
from submediant.performance_model import Note
from scripts.physical_modeler import build
from scripts.auto_modeler import wav_file

ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/'build/cedar-two-path-v1'


def write(path,data):
    with path.open('x') as stream:json.dump(data,stream,indent=2,allow_nan=False);stream.write('\n')


def string_profile(tuning,stage):
    receivers=[]
    for i,pitch in enumerate(tuning,1):
        voice=f'string-{i}';f=440*2**((pitch-69)/12)
        modes=tuple(ResonanceMode(f*n,2.4/(1+.12*(n*n-1)),w) for n,w in ((1,.65),(2,.25),(3,.1)))
        routes=tuple(ResonanceRoute(f'string-{j}',1/(len(tuning)-1)) for j in range(1,len(tuning)+1) if i!=j)
        receivers.append(ResonanceReceiver(voice,modes,routes,.05,False))
    return ResonanceProfile(tuple(receivers),stage,'Authored weak observation coupling, not measured bridge impedance. Explicit availability required; no backreaction, stiffness, or dimensional inference.')


def availability(notes,profile,tuning):
    controls=[]
    for i,opening in enumerate(tuning,1):
        opened=False;voice=f'string-{i}'
        for note in sorted((n for n in notes if n.voice==voice),key=lambda n:n.start_frame):
            if note.pitch==opening and not opened:
                controls.append(ResonanceControl(note.start_frame,voice,True));opened=True
            elif note.pitch!=opening and opened:
                controls.append(ResonanceControl(max(0,note.start_frame-profile.mute_frames),voice,False));opened=False
    return tuple(sorted(controls,key=lambda c:(c.frame,c.voice)))


def comparison(service,audio,f0,ratios):
    # Same fixed observation/features, with no optimizer or claim of reference truth.
    a=service.string_features.measure(audio['dry'][:21600],f0)
    b=service.string_features.measure(audio['out'][:21600],f0)
    portable=lambda row:{k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in row.items() if k!='vector'}
    residual=b['vector']-a['vector']
    return dict(dry=portable(a),augmented=portable(b),feature_change=float(residual@residual),
        timbre=service.timbre.compare(audio['dry'][:48000],audio['out'][:48000],sample_rate=24000,fundamental_hz=f0,
            partial_ratios=ratios,anchor_source='Declared source anchor; dry versus augmented sensitivity, not reference fidelity'))


def receiver_evidence(component,notes,frames,controls):
    from scipy.signal import welch
    state,_,_,_=component.drive.prepare(notes,frames)
    try:drives=component.drive.window(state,0,frames)
    finally:component.drive.bank.release_block_state(state)
    rows={}
    for r in component.profile.receivers:
        u=sum((drives[a.source]*a.weight for a in r.routes),np.zeros(frames));enabled=r.initially_open;start=0;intervals=[]
        for c in sorted((c for c in controls if c.voice==r.voice),key=lambda c:c.frame):
            if enabled:intervals.append((start,c.frame))
            enabled=c.open;start=c.frame
        if enabled:intervals.append((start,frames))
        psd=np.zeros(1025);weight=0
        for a,b in intervals:
            if b-a<2048:continue
            hz,power=welch(u[a:b],fs=24000,nperseg=2048,noverlap=1024);psd+=power*(b-a);weight+=b-a
        if weight:psd/=weight
        total=sum(float(u[a:b]@u[a:b]) for a,b in intervals)
        modes=[]
        for m in r.modes:
            radius=np.exp(-np.log(1000)/(m.t60_seconds*24000));omega=2*np.pi*m.frequency_hz/24000
            def series(z):return (1-radius)*(1-z**m.frames)/(1-z)
            response=.5*(series(radius)+series(radius*np.exp(-2j*omega)))
            share=None
            if weight and psd.sum()>0:share=float(psd[abs(hz-m.frequency_hz)<=24].sum()/psd.sum())
            modes.append(dict(frequency_hz=m.frequency_hz,on_frequency_kernel_gain=float(abs(response)),
                available_drive_psd_share_within_24hz=share))
        rows[r.voice]=dict(available_frames=sum(b-a for a,b in intervals),available_drive_energy=total,modes=modes)
    return dict(receivers=rows,method='Welch 2048/1024 separately on contiguous available intervals; duration weighted; +/-24Hz diagnostic bands. Transfer gain is exact finite real-kernel response before modal/receiver weights.')


def guitar(output):
    require(not output.exists(),'Experiment exists; preserve it');output.mkdir(parents=True)
    base=InstrumentCandidate.parse((STUDY/'handling/model/candidate.json').read_text())
    request=ModelingRequest('guitar-sympathetic','Guitar with explicit open-string receiver availability',base.model,
        'Frozen tonal and handling prior; authored coupling coefficients, no interaction corpus.','none','identity',40)
    profile=string_profile(base.model.tuning,'guitar-pre-electrical');request=request.derive({'resonance':profile.payload()})
    write(output/'request.json',request.payload());build(output/'request.json',output/'model')
    candidate=InstrumentCandidate.parse((output/'model/candidate.json').read_text())
    performance=json.loads((STUDY/'extended-phrase/manifest.json').read_text());notes=tuple(Note(**n) for n in performance['notes'])
    controls=availability(notes,profile,base.model.tuning);frames=performance['frames']+profile.tail_frames+128
    factory=get_injector(CandidateConfig()).inject(CandidateFactory)
    component=factory.create_audio_component(candidate,controls)
    signal=component.process(notes,{},frames).outputs
    muted=factory.create_audio_component(candidate).process(notes,{},frames).outputs
    gain=json.loads((STUDY/'selection.json').read_text())['training_level_gains']['scratch-fit']*performance['common_attenuation']
    require(max(float(abs(signal[k]*gain).max()) for k in ('out','dry','sympathetic'))<1,'Frozen audition gain clips')
    for name,key in (('resonant','out'),('dry','dry'),('isolated-resonance','sympathetic')):wav_file(output/(name+'.wav'),signal[key]*gain,4)
    require(np.array_equal(muted['out'],muted['dry']) and not np.any(muted['sympathetic']),'Muted receivers are not silent')
    wav_file(output/'isolated-resonance-inspection-plus34db.wav',signal['sympathetic']*gain*50,4)
    write(output/'receiver-evidence.json',receiver_evidence(component,notes,frames,controls))
    service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
    write(output/'diagnostics.json',comparison(service,{k:v[240000:288000] for k,v in signal.items()},440*2**((40-69)/12),()))
    performance_identity=sha256(canonical_json(dict(candidate=candidate.identity,notes=[n.__dict__ for n in notes],controls=[c.__dict__ for c in controls],frames=frames,gain=gain)).encode()).hexdigest()
    dry_energy=float(signal['dry']@signal['dry']);wet_energy=float(signal['sympathetic']@signal['sympathetic'])
    write(output/'manifest.json',dict(performance_identity=performance_identity,wet_inspection_gain=50,candidate_identity=candidate.identity,base_candidate_identity=base.identity,
        controls=[c.__dict__ for c in controls],availability_policy='Authored audition schedule: open on explicit open-note attacks, remain available until explicitly muted before fretting. Note-off does not reopen.',
        phrase_sha256=sha256((STUDY/'extended-phrase/manifest.json').read_bytes()).hexdigest(),frames=frames,gain=gain,
        dry_energy=dry_energy,wet_energy=wet_energy,cross_term=float(2*signal['dry']@signal['sympathetic']),
        combined_energy=float(signal['out']@signal['out']),wet_to_dry_db=float(10*np.log10(wet_energy/dry_energy)),
        peaks={k:float(abs(signal[k]*gain).max()) for k in ('out','dry','sympathetic')},all_muted_exact=True,
        limitation='Observation-domain feed-forward receivers; no two-way bridge coupling or refit. Same gain, no wet normalization.'))
    print(output,flush=True)


def probes(output):
    from submediant.ukulele_profile import load_ukulele_profile
    from submediant.sonic_model import SonicModel,SonicNote
    from submediant.marimba_profile import load_marimba_profile
    from submediant.xylophone_profile import DEFAULT_XYLOPHONE_PROFILE
    require(not output.exists(),'Probe output exists; preserve it');output.mkdir(parents=True)
    service=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler);rows={}
    # Uke drive is the actual endpoint proxy, with its body applied once downstream.
    uke=load_ukulele_profile();p=string_profile(uke.tuning,'ukulele-endpoint')
    p=replace(p,receivers=(replace(p.receivers[0],initially_open=True),))
    request=ModelingRequest('uke-coupling-probe','Controlled uke receiver probe',uke,'Authored coupling, no recorded interaction data','none','identity',40,resonance=p)
    candidate,_=service.run(request)
    notes=(Note('excite',0,12000,67,.6,'string-3'),)
    cases=[('ukulele',candidate,notes,96000)]
    marimba=load_marimba_profile().model
    # Explicit octave pair is a test topology, not a physical adjacency rule.
    receiver=ResonanceReceiver('bar-60',(ResonanceMode(marimba.notes[12].response.modes[0].frequency_hz,1.,1),),(ResonanceRoute('bar-48',1),),.1,True)
    p=ResonanceProfile((receiver,),'bar-output','Authored octave cross-talk probe, not a measured adjacent-bar/resonator interaction.')
    request=ModelingRequest('marimba-coupling-probe','Controlled marimba observation probe',marimba,'Current pinned source, hypothetical cross-talk','none','identity',40,resonance=p)
    candidate,_=service.run(request);cases.append(('marimba',candidate,(Note('strike',0,1000,48,.6,'bar-48'),),144000))
    for name,candidate,notes,frames in cases:
        audio=service.factory.create_audio_component(candidate).process(notes,{},frames).outputs
        write(output/(name+'-candidate.json'),json.loads(candidate.to_json()))
        for key in ('out','dry','sympathetic'):wav_file(output/f'{name}-{key}.wav',audio[key],4)
        fundamental=440*2**((notes[0].pitch-69)/12)
        ratios=tuple(range(1,13)) if name=='ukulele' else tuple(m.frequency_hz/candidate.model.notes[0].response.modes[0].frequency_hz for m in candidate.model.notes[0].response.modes)
        write(output/(name+'-diagnostics.json'),comparison(service,audio,fundamental,ratios))
        rows[name]=dict(candidate_identity=candidate.identity,dry_energy=float(audio['dry']@audio['dry']),wet_energy=float(audio['sympathetic']@audio['sympathetic']),
            coherent_energy=float(audio['out']@audio['out']),cross_term=float(2*audio['dry']@audio['sympathetic']))
    # Xylophone probe drives the SAME shared engine from its exact pinned recipe,
    # rather than converting that recipe into a different effective-bar baseline.
    from submediant.studio_instruments import RecipeRenderer
    from submediant.studio import InstrumentConfig
    source=get_injector(InstrumentConfig()).inject(RecipeRenderer).render(DEFAULT_XYLOPHONE_PROFILE.hit(65,'hardrubber').recipe).astype(float)/32767
    frames=len(source)+24000;drive=np.pad(source,(0,frames-len(source)))
    p=ResonanceProfile((ResonanceReceiver('bar-77',(ResonanceMode(440*2**((77-69)/12),1.,1),),(ResonanceRoute('bar-65',1),),.1,True),),'bar-output','Explicit octave receiver sensitivity probe. No claim that adjacent xylophone bars have this coupling.')
    engine=service.factory.resonance;state=engine.state(p,(),frames);wet=[]
    for first in range(0,frames,2048):wet.append(engine.advance(state,{'bar-65':drive[first:first+2048]},first)['bar-77'])
    wet=np.concatenate(wet)
    for key,values in (('dry',drive),('sympathetic',wet),('out',drive+wet)):wav_file(output/f'xylophone-{key}.wav',values,4)
    write(output/'xylophone-profile.json',p.payload())
    write(output/'xylophone-diagnostics.json',comparison(service,dict(dry=drive,out=drive+wet),440*2**((65-69)/12),()))
    rows['xylophone']=dict(source_recipe_sha256=DEFAULT_XYLOPHONE_PROFILE.hit(65,'hardrubber').recipe_sha256,dry_energy=float(drive@drive),wet_energy=float(wet@wet),coherent_energy=float((drive+wet)@(drive+wet)),cross_term=float(2*drive@wet))
    write(output/'analysis.json',dict(cases=rows,qualification='Synthetic interaction sensitivity probes, not refits or evidence of measured instrument coupling. Existing package profiles untouched.'))
    print(output,flush=True)


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    for name in ('guitar','probes'):
        p=sub.add_parser(name);p.add_argument('output',type=Path)
    args=parser.parse_args(argv)
    (guitar if args.action=='guitar' else probes)(args.output)
