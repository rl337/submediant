"""Tag continuous bow texture in frozen URMP phrases and probe existing controls."""
import argparse
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import platform
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.urmp_phrase_study import digest, save
from scripts.urmp_expression_study import verify as verify_expression, audit as audit_expression
from scripts.physical_modeler import snapshot
from submediant.bow_bite import BiteNote, BowBiteAnalyzer, BowBiteConfig

ROOT = Path(__file__).resolve().parents[1]
KEYS = ('high_share', 'above_harmonic_share', 'off_harmonic_share', 'flux', 'centroid_hz', 'flatness')


def descriptors(rows):
    result = {}
    for key in KEYS:
        values = [r[key] for r in rows if r['usable'] and r[key] is not None]
        result[key] = dict(median=float(np.median(values)), p90=float(np.percentile(values,90)), frames=len(values)) if values else None
    return result


def associations(report, notes, hop):
    by_id = {str(n['index']):n for n in notes}
    groups = {}
    for r in report['timeseries']:
        if len(r['note_ids']) != 1 or not r['usable']: continue
        n = by_id[r['note_ids'][0]]
        energy = r['local_energy_db']
        slope = r['energy_slope_db_per_second']
        conditions = [('phase', r['phase']), ('pitch', str(n['pitch'])),
                      ('inferred_string', n['string']),
                      ('energy_slope', 'unresolved' if slope is None else 'rising-over-6dB-per-second' if slope > 6 else 'falling-under-minus6dB-per-second' if slope < -6 else 'near-steady'),
                      ('energy', 'unresolved' if energy is None else 'above-local-2dB' if energy >= 2 else 'below-local-minus2dB' if energy <= -2 else 'near-local')]
        for dimension,value in conditions:
            groups.setdefault((dimension,value),[]).append(r)
    result = []
    for (dimension,value),rows in sorted(groups.items()):
        eligible = [r for r in rows if r['rise_index'] is not None]
        rises = [r for r in eligible if r['rise_index'] >= report['options']['tag_rise']]
        event_peaks = [e for e in report['events'] if any(r['seconds']==e['peak_seconds'] for r in eligible)]
        result.append(dict(dimension=dimension,value=value,observed_seconds=len(rows)*hop,
                           eligible_seconds=len(eligible)*hop,above_screen_seconds=len(rises)*hop,
                           above_screen_fraction=len(rises)/len(eligible) if eligible else None,
                           event_count=len(event_peaks),events_per_eligible_second=len(event_peaks)/(len(eligible)*hop) if eligible else None,
                           descriptors=descriptors(rows)))
    return result


def rise_distribution(report):
    eligible=[r['rise_index'] for r in report['timeseries'] if r['rise_index'] is not None]
    hop=report['options']['hop_frames']/24000
    return dict(eligible_seconds=len(eligible)*hop,above_screen_seconds=sum(v>=report['options']['tag_rise'] for v in eligible)*hop,
                percentiles=dict(zip(('p50','p90','p99'),map(float,np.percentile(eligible,[50,90,99])))) if eligible else None,
                event_sampled_durations_seconds=[e['sampled_persistence_seconds'] for e in report['events']])


def shortlist(report):
    events = sorted(report['events'],key=lambda e:e['rise_index'])
    chosen = []
    if events:
        for label,index in (('subtle-rise',0),('middle-rise',len(events)//2),('strong-rise',len(events)-1)):
            e=events[index];chosen.append(dict(label=label,seconds=e['peak_seconds'],note_id=e['note_id'],rise_index=e['rise_index'],evidence=e['evidence']))
    quiet = [r for r in report['timeseries'] if r['phase']=='interior' and r['rise_index'] is not None and r['rise_index'] < report['options']['tag_rise']]
    if quiet:
        r=quiet[len(quiet)//2];chosen.append(dict(label='untagged-context',seconds=r['seconds'],note_id=r['note_ids'][0],rise_index=r['rise_index'],evidence=r))
    return chosen


def probe_controls(analyzer, base, out):
    import soundfile as sf
    from scripts.bowed_contact_study import ContactStudyConfig
    from submediant.bowed_contact import parse_contact_candidate
    from submediant.bowed_physics import definition, TUNINGS
    from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions
    from submediant.bowed_controls import ContactDriveCurve
    from submediant.bowed_dsp import BowedInstrumentFactory
    from submediant.phrase_directions import BeatClock, PerformanceMode
    from submediant.instrument_description import canonical_json
    performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    factory=get_injector(ContactStudyConfig()).inject(BowedInstrumentFactory)
    folder=out/'probes';folder.mkdir();results=[]
    for family in ('violin','viola','cello'):
        model=parse_contact_candidate(canonical_json(base['models'][family]['fitted']))
        pitch=TUNINGS[family][1]+5;hz=440*2**((pitch-69)/12)
        note=BowedNote('probe',0,24000,pitch,.7,'melody',bow=BowTechnique(string='string-2'))
        cases=[('baseline',model,note)]
        for value in (.3,.9):cases.append((f'pressure-{value}',model,replace(note,bow=replace(note.bow,pressure=value))))
        for value in (.5,2.):cases.append((f'contact-{value}',model,replace(note,bow=replace(note.bow,contact_curve=ContactDriveCurve.constant(value)))))
        for value in (-6.,6.):cases.append((f'color-{value}',model,replace(note,bow=replace(note.bow,color=value))))
        for value in (.04,.12):cases.append((f'position-{value}',replace(model,bow_fraction=value),note))
        baseline=None;target_rms=None
        for name,m,n in cases:
            d=definition(m);resolved=performer.resolve(d,(n,),(),BeatClock(120))
            full=factory.create(d).process(resolved,{},120000).outputs['out']
            if not np.isfinite(full).all():raise ValueError('Nonfinite probe')
            x=full[:24000];rms=float(np.sqrt(np.mean(x[4800:19200]**2)))
            if baseline is None:baseline=full;target_rms=rms
            gain=target_rms/rms
            if name.startswith('pressure'):
                np.testing.assert_allclose(full*gain,baseline,atol=2e-14,rtol=2e-12)
            report=analyzer.analyze(x*gain,(BiteNote('probe',0,24000,hz),),include_series=True)
            row=dict(family=family,condition=name,pitch=pitch,model_identity=m.identity,
                     pressure=n.bow.pressure.as_dsp_float(),color=n.bow.color.as_dsp_float(),
                     contact=float(n.bow.contact_curve.points[0].level.as_dsp_float()) if n.bow.contact_curve else 1.,
                     bow_fraction=m.bow_fraction,effective_contact=m.contact(5),
                     raw_rms=rms,matched_gain=gain,raw_peak=float(np.max(np.abs(full))),tail_peak=float(np.max(np.abs(full[-240:]))),
                     pressure_normalized_max_error=float(np.max(np.abs(full*gain-baseline))) if name.startswith('pressure') else None,
                     attack=descriptors([r for r in report['timeseries'] if r['seconds']<.08]),
                     sustain=descriptors([r for r in report['timeseries'] if .2<=r['seconds']<.8]))
            sf.write(folder/(family+'-'+name+'-raw.wav'),full,24000,subtype='FLOAT')
            save(folder/(family+'-'+name+'.json'),dict(summary=row,analysis=report));results.append(row)
        print(family,'9 controlled probes complete',flush=True)
    return dict(cases=results,scope='One fixed pitch per family; isolated one-factor contrasts, not training or a force-law fit.',
                limitations=['No physical bow speed or friction solver exists in this model.',
                             'Pressure is dimensionless envelope scaling; contact/color are authored texture controls.',
                             'Position changes prescribed harmonic weights, not measured stick-slip conditions.'])


def plot_reports(reports, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(3,3,figsize=(14,9),sharex='row')
    for row,(family,report) in enumerate(reports.items()):
        x=[r['seconds'] for r in report['reference']['timeseries']]
        for col,(key,label) in enumerate((('high_share','Energy above 3 kHz'),('off_harmonic_share','Off-harmonic energy'),('rise_index','Within-note texture rise'))):
            ax=axes[row,col]
            for condition,color in (('reference','#243b74'),('expressive','#d57936')):
                ax.plot(x,[np.nan if r[key] is None else r[key] for r in report[condition]['timeseries']],color=color,lw=.9,label=condition)
            ax.set_title(f'{family.title()} — {label}',fontsize=10);ax.grid(alpha=.2)
            ax.set_xlabel('Excerpt seconds');ax.set_ylabel('Screening index' if key=='rise_index' else 'Power fraction')
            if key=='rise_index':ax.axhline(report['reference']['options']['tag_rise'],color='gray',ls=':',lw=.8)
            if row==0 and col==0:ax.legend()
    fig.suptitle('Continuous bow texture: recording vs frozen expressive model\n80 ms Hann / 10 ms hop; gaps indicate unavailable support; tags do not measure bow force',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.94));fig.savefig(out/'bite-trajectories.png',dpi=150);fig.savefig(out/'bite-trajectories.pdf');plt.close(fig)


def run(parent, out):
    import soundfile as sf
    if out.exists():raise ValueError('Preserve existing experiments')
    audit_expression(parent)
    _,base,phrase_parent=verify_expression(parent)
    analyzer=get_injector(BowBiteConfig()).inject(BowBiteAnalyzer)
    inputs={str(parent/'complete.json'):digest(parent/'complete.json'),str(phrase_parent/'protocol.json'):digest(phrase_parent/'protocol.json')}
    for t in base['tracks']:
        for file in (parent/t['family']/'reference-raw.wav',parent/t['family']/'fitted-expressive-raw.wav',parent/t['family']/'report.json',parent/(t['family']+'-controls.json'),
                     Path(base['source'])/f"Dataset/{t['folder']}/F0s_{t['track']}.txt"):
            inputs[str(file)]=digest(file)
    files=snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,content in files.items():z.writestr(name,content)
    protocol=dict(parent=str(parent),options=asdict(analyzer.options),implementation=analyzer.implementation_id,inputs=inputs,
                  source_sha256={k:sha256(v).hexdigest() for k,v in files.items()},source_zip_sha256=digest(out/'source.zip'),
                  environment=dict(python=platform.python_version(),numpy=np.__version__),
                  reference_exposure='Previously examined development phrases; report-only, no model fitting or promotion.',
                  license='Inherited verified URMP CC0 record; locally supplied tar not byte-verified against published gzip.',
                  interpretation='Continuous brightness/irregularity/change; tags navigate rises, not a categorical bite classifier.',
                  probe_design='9 one-factor conditions per family: baseline, pressure .3/.9, contact .5/2, color -6/+6, bow fraction .04/.12.')
    save(out/'protocol.json',protocol);save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
    try:
        reports={};summaries=[]
        for t in base['tracks']:
            family=t['family'];folder=out/family;folder.mkdir()
            lo=t['start_frame'];notes=tuple(BiteNote(str(n['index']),n['start_frame']-lo,n['start_frame']-lo+n['duration_frames'],n['hz']) for n in t['notes'])
            f0=np.loadtxt(Path(base['source'])/f"Dataset/{t['folder']}/F0s_{t['track']}.txt")
            f0[:,0]=np.rint(f0[:,0]*24000)-lo;f0=f0[(f0[:,0]>=0)&(f0[:,0]<t['stop_frame']-lo)]
            raw={};reports[family]={}
            listening=json.loads((parent/family/'report.json').read_text())
            gain=listening['conditions']['fitted-expressive']['listening_gain']
            for condition,name in (('reference','reference-raw.wav'),('expressive','fitted-expressive-raw.wav')):
                x,rate=sf.read(parent/family/name,dtype='float64')
                if rate!=24000:raise ValueError('Unexpected sample rate')
                raw[condition]=x*(gain if condition=='expressive' else 1.)
                report=analyzer.analyze(raw[condition],notes,pitch_track=f0,include_series=True)
                report['source_offset_seconds']=lo/24000
                report['pitch_qualification']='Reference uses published F0; synthesized uses same conditioning track, with preceding bounded pitch compression differences.'
                for event in report['events']:
                    event['source_peak_seconds']=event['peak_seconds']+lo/24000
                save(folder/(condition+'-analysis.json'),report);reports[family][condition]=report
            ref=reports[family]['reference'];synth=reports[family]['expressive']
            controls=json.loads((parent/(family+'-controls.json')).read_text())
            by_id={n['index']:n for n in controls['notes']};rendered_pitch=f0.copy();rendered_pitch[:,1]=0
            for n in t['notes']:
                use=(f0[:,0]>=n['start_frame']-lo)&(f0[:,0]<n['start_frame']-lo+n['duration_frames'])
                bends=by_id[n['index']]['bends'];offset=f0[use,0]-(n['start_frame']-lo)
                semitones=np.interp(offset,[b['offset_frames'] for b in bends],[b['semitones'] for b in bends])
                rendered_pitch[use,1]=440*2**((n['pitch']-69+semitones)/12)
            own=analyzer.analyze(raw['expressive'],notes,pitch_track=rendered_pitch,include_series=True)
            save(folder/'expressive-own-pitch-analysis.json',own)
            differences=[(abs(a['off_harmonic_share']-b['off_harmonic_share']),a['seconds'],a['off_harmonic_share'],b['off_harmonic_share'])
                         for a,b in zip(synth['timeseries'],own['timeseries']) if a['off_harmonic_share'] is not None and b['off_harmonic_share'] is not None]
            worst=max(differences,default=None)
            conditioning=dict(compared_frames=len(differences),worst_difference=None if worst is None else
                              dict(absolute_share_difference=worst[0],excerpt_seconds=worst[1],reference_conditioned=worst[2],rendered_pitch_conditioned=worst[3]),
                              scope='Same synthetic waveform under published F0 vs actual reconstructed bend trajectory; no pitch tracking fitted to audio.')
            selected=shortlist(ref);pieces=[]
            for selection in selected:
                c=round(selection['seconds']*24000);a=max(0,c-8400);b=min(len(raw['reference']),c+15600)
                selection.update(source_seconds=selection['seconds']+lo/24000,clip_start_seconds=a/24000,clip_stop_seconds=b/24000)
                for condition in ('reference','expressive'):
                    y=raw[condition][a:b].copy();edge=min(240,len(y)//2)
                    y[:edge]*=np.linspace(0,1,edge);y[-edge:]*=np.linspace(1,0,edge)
                    pieces.extend((y,np.zeros(6000)))
            if pieces:
                montage=np.concatenate(pieces);headroom=min(1.,.9/max(float(np.max(np.abs(montage))),1e-12))
                sf.write(folder/'bite-listening.wav',montage*headroom,24000,subtype='PCM_24')
            else:headroom=1.
            matching=[]
            for event in ref['events']:
                i=round(event['peak_seconds']*24000/analyzer.options.hop_frames)
                matching.append(dict(source_seconds=event['source_peak_seconds'],note_id=event['note_id'],
                                     reference={k:ref['timeseries'][i][k] for k in KEYS},expressive={k:synth['timeseries'][i][k] for k in KEYS}))
            summary=dict(family=family,notes=len(notes),reference_events=len(ref['events']),expressive_events=len(synth['events']),
                         reference=descriptors(ref['timeseries']),expressive=descriptors(synth['timeseries']),
                         associations=associations(ref,t['notes'],analyzer.options.hop_frames/24000),matched_reference_events=matching,
                         rise_distributions={key:rise_distribution(value) for key,value in reports[family].items()},pitch_conditioning_check=conditioning,
                         shortlist=selected,listening_order='Subtle, middle, strong rise, untagged context; each reference then expressive, where available.',
                         listening_gain_expressive=gain,common_montage_headroom=headroom)
            save(folder/'summary.json',summary);summaries.append(summary)
            print(family,'reference/expressive rise events',len(ref['events']),len(synth['events']),flush=True)
        probes=probe_controls(analyzer,base,out);save(out/'control-probes.json',probes)
        plot_reports(reports,out)
        save(out/'report.json',dict(tracks=summaries,probe_summary=probes,
            findings_scope='Associations describe these three excerpts. No measured pressure/speed or causal identification; inferred strings are not ground truth.'))
        for name,h in inputs.items():
            if digest(Path(name))!=h:raise ValueError('Input changed during analysis')
        for name,h in protocol['source_sha256'].items():
            if digest(ROOT/name)!=h:raise ValueError('Code changed during analysis')
        save(out/'complete.json',{str(f.relative_to(out)):digest(f) for f in sorted(out.rglob('*')) if f.is_file()})
    except BaseException as e:
        save(out/'failed.json',dict(error=str(e),type=type(e).__name__));raise


def audit(out):
    p=json.loads((out/'protocol.json').read_text())
    if digest(out/'protocol.json')!=json.loads((out/'registered.json').read_text())['protocol_sha256']:raise ValueError('Protocol changed')
    for path,h in p['inputs'].items():
        if digest(Path(path))!=h:raise ValueError('Input changed')
    for path,h in json.loads((out/'complete.json').read_text()).items():
        if digest(out/path)!=h:raise ValueError('Artifact changed')
    print('Bite sidecar, original inputs, source archive and probe artifacts verified.')


def summary(out):
    report=json.loads((out/'report.json').read_text())
    for track in report['tracks']:
        print(track['family'], 'rise events', track['reference_events'], '/', track['expressive_events'])
        print('rise distributions', {arm: {k:v for k,v in d.items() if k!='event_sampled_durations_seconds'} for arm,d in track['rise_distributions'].items()})
        print('pitch conditioning',track['pitch_conditioning_check'])
        for arm in ('reference','expressive'):
            print(arm, {key: None if track[arm][key] is None else round(track[arm][key]['median'],6) for key in KEYS})
        for row in track['associations']:
            if row['dimension'] in ('phase','energy','energy_slope'):
                print(row['dimension'],row['value'],'eligible seconds',round(row['eligible_seconds'],2),'rise fraction',round(row['above_screen_fraction'],3) if row['above_screen_fraction'] is not None else None)
    for row in report['probe_summary']['cases']:
        print(row['family'],row['condition'],'rms',round(row['raw_rms'],5),'high/off',*[round(row['sustain'][key]['median'],7) if row['sustain'][key] else None for key in ('high_share','off_harmonic_share')],'pressure error',row['pressure_normalized_max_error'])


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    r=s.add_parser('run');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for name in ('audit','summary'):
        r=s.add_parser(name);r.add_argument('output',type=Path)
    a=p.parse_args(argv)
    if a.action=='run':run(a.parent.resolve(),a.output.resolve())
    elif a.action=='audit':audit(a.output.resolve())
    else:summary(a.output.resolve())
