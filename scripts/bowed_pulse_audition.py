"""Authored 20%-amplitude tremolo-copy auditions using frozen bite gestures."""
import argparse
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import json
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_contact_study import ContactStudyConfig
from scripts.bowed_texture_study import audit as audit_parent, protocol as parent_protocol, context, targets, waveform_scores
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save, digest, studio_replay
from submediant.bowed_pulse import PulseResponse, PulseBowedModel, PulseEnvelope, PulseHarmonicFactory, PulseBowedConfig
from submediant.bowed_contact import parse_contact_candidate
from submediant.bowed_physics import definition
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_texture_fit import TextureObjective, TextureFitOptions, aggregate
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.instrument_description import canonical_json
from submediant.audio_component import BlockOptions

class PulseStudyConfig(ContactStudyConfig):
    def get_contact_factory_class(self):return PulseHarmonicFactory
    def get_pulse_envelope_class(self):return PulseEnvelope
    def configure(self):
        super().configure();self.register(PulseEnvelope,self.get_pulse_envelope_class(),singleton=True)
        self.register_instance(TextureFitOptions,TextureFitOptions());self.register(TextureObjective,TextureObjective,singleton=True)

def rms(x):return float(np.sqrt(np.mean(x*x)))

def audition(parent,out):
    import soundfile as sf
    if out.exists():raise ValueError('Use a new experiment directory')
    audit_parent(parent);p=parent_protocol(parent,False);models={}
    for t in p['tracks']:
        seed=parse_contact_candidate(canonical_json(t['seed_model']))
        models[t['family']]={name:PulseBowedModel.from_contact(seed,response) for name,response in
            [('steady',PulseResponse(steady=True)),*[(f'pulse-{rate}',PulseResponse(rate_hz=rate)) for rate in (60,120,200)]]}
    out.mkdir(parents=True);source=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in source.items():z.writestr(name,data)
    save(out/'models.json',{f:{n:m.payload() for n,m in arms.items()} for f,arms in models.items()})
    protocol=dict(parent=str(parent),parent_complete_sha256=digest(parent/'complete.json'),parent_protocol_sha256=digest(parent/'protocol.json'),
        models_sha256=digest(out/'models.json'),source_zip_sha256=digest(out/'source.zip'),source_sha256={n:sha256(d).hexdigest() for n,d in source.items()},
        order=['reference','original','pulse-60','pulse-120','pulse-200'],clone_gain=.2,
        law='Original pitched excitation + 0.2*clip(contact-1,0,1)*gestureEdge*(0.5+0.5*cos(2*pi*rate*absoluteFrame/24000))*original. Steady control uses0.5.',
        scope='Authored listening experiment; no optimization, statistical selection, shared coefficients learned or promotion. Flat independent snapshots per family/rate.',
        limits=['Clone is pitched string drive after coefficient morph and before body; existing contact noise is unchanged.',
                'Frozen target-derived controls and previously examined recordings; retrospective descriptive errors only.',
                'Rate is not measured contact physics. A complete smooth peak/trough cycle is one pulse.',
                'Existing harmonic taper plus rate<=200Hz prevents simple stationary single-sideband Nyquist crossing; variable gates and pitch broaden spectra. Not strictly alias free.',
                'Unknown bow, force, rosin and recording chain. Parent license and provenance qualifications retained.'],license=p['license'])
    save(out/'protocol.json',protocol);save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
    try:
        inj=get_injector(PulseStudyConfig());factory=inj.inject(BowedInstrumentFactory);objective=inj.inject(TextureObjective);diagnostic=inj.inject(InstrumentTimbreAnalyzer)
        class Tiny(PulseBowedConfig):
            def get_block_options(self):return BlockOptions(137)
        reports=[]
        for t in p['tracks']:
            family=t['family'];folder=out/family;folder.mkdir();ctx=context(t,inj);waves={'original':ctx['tagged']};details={}
            prepared=targets(t,'validation',objective)
            active=np.zeros(ctx['frames'],dtype=bool)
            for n in ctx['notes']:active[n.start_frame:n.end_frame]=True
            for name,m in models[family].items():
                m=PulseBowedModel.parse(canonical_json(m.payload()));d=definition(m)
                full=factory.create(d).process(ctx['resolved'],{},ctx['frames']).outputs['out']
                np.testing.assert_array_equal(full,studio_replay(d,ctx['notes'],ctx['frames'],Tiny,folder))
                if not np.isfinite(full).all() or np.max(np.abs(full[-240:]))>1e-8:raise ValueError('Invalid output/tail')
                waves[name]=full*ctx['gain'];sf.write(folder/(name+'-raw.wav'),full,24000,subtype='FLOAT')
            for name,wave in waves.items():
                rows=waveform_scores(wave,prepared,objective)
                windows=[]
                for item in prepared:
                    row=item['row'];x=wave[row['start_frame']:row['stop_frame']]
                    windows.append(dict(source=row,diagnostics=diagnostic.compare_steady(item['audio'],x,sample_rate=24000,fundamental_hz=row['hz'])))
                save(folder/(name+'-diagnostics.json'),dict(objective_rows=rows,shared_diagnostics=windows))
                details[name]=dict(retrospective_loss=aggregate(rows),peak=float(np.max(np.abs(wave))),active_rms=rms(wave[active]),
                    delta_rms_fraction=rms((wave-waves['original'])[active])/rms(waves['original'][active]),tail_peak=float(np.max(np.abs(wave[-240:]))),block137_exact=name!='original')
            ref,rate=sf.read(t['reference']);assert rate==24000
            reference=np.zeros(ctx['frames']);reference[t['start_frame']:t['stop_frame']]=ref
            listening={'reference':reference,**waves};headroom=min(1.,.9/max(float(np.max(np.abs(w))) for w in listening.values()))
            clips={}
            for name,wave in listening.items():
                parts=[]
                for r in t['audition_ranges']:
                    clip=wave[r['start_frame']:r['stop_frame']].copy()*headroom
                    edge=min(120,len(clip)//2);clip[:edge]*=np.linspace(0,1,edge);clip[-edge:]*=np.linspace(1,0,edge)
                    parts.extend((clip,np.zeros(4800)))
                clips[name]=np.concatenate(parts)
                sf.write(folder/(name+'-validation.wav'),clips[name],24000,subtype='PCM_24')
                sf.write(folder/(name+'-phrase.wav'),wave[t['start_frame']:t['stop_frame']]*headroom,24000,subtype='PCM_24')
            sf.write(folder/'comparison.wav',np.concatenate([v for name in protocol['order'] for v in (clips[name],np.zeros(12000))]),24000,subtype='PCM_24')
            for rate in (60,120,200):
                sf.write(folder/f'control-{rate}.wav',np.concatenate([v for name in ('original','steady',f'pulse-{rate}') for v in (clips[name],np.zeros(12000))]),24000,subtype='PCM_24')
            report=dict(family=family,conditions=details,common_headroom=headroom,fixed_model_gain=ctx['gain'],support=t['qualification']['validation'],order=protocol['order'])
            save(folder/'report.json',report);reports.append(report)
            print(family,{n:dict(loss=round(v['retrospective_loss']['loss'],5),delta=round(v['delta_rms_fraction'],4)) for n,v in details.items()},flush=True)
        save(out/'report.json',dict(tracks=reports,limits=protocol['limits']))
        for name,h in protocol['source_sha256'].items():
            if digest(Path(__file__).resolve().parents[1]/name)!=h:raise ValueError('Source changed')
        audit_parent(parent)
        save(out/'complete.json',{str(x.relative_to(out)):digest(x) for x in sorted(out.rglob('*')) if x.is_file()})
    except BaseException as e:
        save(out/'failed.json',dict(error=str(e)));raise

def audit(out):
    p=json.loads((out/'protocol.json').read_text())
    if digest(out/'protocol.json')!=json.loads((out/'registered.json').read_text())['protocol_sha256']:raise ValueError('Protocol changed')
    parent=Path(p['parent']);audit_parent(parent)
    for name,key in (('complete.json','parent_complete_sha256'),('protocol.json','parent_protocol_sha256')):
        if digest(parent/name)!=p[key]:raise ValueError('Parent changed')
    for name,h in json.loads((out/'complete.json').read_text()).items():
        if digest(out/name)!=h:raise ValueError('Artifact changed')
    print('Pulse-copy models, source, parent and renders verified.')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    a=sub.add_parser('audition');a.add_argument('parent',type=Path);a.add_argument('output',type=Path)
    a=sub.add_parser('audit');a.add_argument('output',type=Path)
    args=parser.parse_args(argv)
    if args.action=='audition':audition(args.parent,args.output)
    else:audit(args.output)

if __name__=='__main__':main()
