"""Compare fixed profiles through archived, floating-approximate and VM paths.

This is a synthetic backend transfer check, not another acoustic test trial.
"""
from dataclasses import asdict
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.signal import lfilter
from pyiv import get_injector

from submediant.component_model import require
from submediant.fitted_mallet_bridge import compile_fitted_hit, FittedMalletBridge
from submediant.mallet_response_graph import MODEL_KINDS, ResponseParameters
from submediant.mallet_transfer_study import TransferFeatures, MalletTransferConfig
from submediant.mallet_recipe_compiler import pcm_wav
from submediant.wiggle_vm import render_recipe
from submediant.wire_format import RATE
from scripts.fitted_bridge_evidence import verify_archive

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT/'build/mallet-transfer-v2'
OUTPUT = ROOT/'build/fitted-mallet-bridge-v2'
# Fixed before the first measurement. Engineering tolerances, not perceptual or
# physical validation. All apply to each core case, never just to an average.
LIMITS = dict(relative_l2=.01,peak_error_pcm=16.,level_error_db=.1,
              absolute_band_l1_pp=.5,relative_band_l1_pp=.5,
              pole_error_cents=.1,t60_relative_error=.001)
PITCHES = (*range(65,84),96,108)


def write_json(path, data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def floating_backend(lowered):
    """Independent double-precision recurrence using emitted numeric controls.

    No per-sample integer truncation or saturation; exact gainMilli staircase.
    """
    alpha = lowered.contact_alpha_milli/1000
    contact = 32767*alpha*(1-alpha)**np.arange(lowered.contact_frames)
    result = np.zeros(lowered.contact_frames+24*max(lowered.tail_ms))
    for mode,tail,release in zip(lowered.modes,lowered.tail_ms,lowered.release_ms):
        count = lowered.contact_frames+24*tail
        source = np.pad(contact,(0,count-len(contact)))
        c = mode.mode; q = 1<<30
        response = lfilter([0,c.b1_q30/q],[1,-c.a1_q30/q,c.a2_q30/q],source)
        gain = np.minimum(1000,(count-1-np.arange(count))*1000//(24*release))/1000
        result[:count] += response*gain
    return result/lowered.internal_gain


def difference(reference, candidate):
    count = max(len(reference),len(candidate))
    a = np.pad(reference,(0,count-len(reference)))
    b = np.pad(candidate,(0,count-len(candidate)))
    denominator = float(np.linalg.norm(a))
    require(denominator>1e-8, 'Near-silent comparison denominator')
    delta = b-a
    return dict(relative_l2=float(np.linalg.norm(delta)/denominator),
                peak_error_pcm=float(np.max(np.abs(delta))),
                rms_error_pcm=float(np.sqrt(np.mean(delta**2))),
                reference_frames=len(reference),candidate_frames=len(candidate),
                added_tail_energy=float(np.dot(b[len(reference):],b[len(reference):])/np.dot(a,a)))


def case_metrics(hit, oracle, features):
    lower = hit.lowering
    reference = oracle*32767
    approx = floating_backend(lower)
    actual = hit.samples.astype(float)
    final = difference(reference,actual)
    final['level_error_db'] = abs(float(20*np.log10(np.linalg.norm(actual)/np.linalg.norm(reference))))
    final['pole_error_cents'] = max(abs(1200*math.log2(m.achieved_frequency_hz/m.frequency_hz)) for m in lower.modes)
    final['t60_relative_error'] = max(abs(m.achieved_t60_seconds/m.t60_seconds-1) for m in lower.modes)
    spectral = None
    if lower.pitch<=83:
        # Same nominal tuned anchor on all paths; no peak following or alignment.
        anchor = 440*2**((lower.pitch-69)/12)*2**(lower.parameters.tuning_cents/1200)
        a = features.measure(oracle,anchor)
        b = features.measure(actual/32767,anchor)
        final['absolute_band_l1_pp'] = float(100*np.sum(np.abs(a.absolute_share-b.absolute_share)))
        final['relative_band_l1_pp'] = float(100*np.sum(np.abs(a.relative_share-b.relative_share)))
        spectral = dict(anchor_hz=anchor,reference_coverage=a.coverage,vm_coverage=b.coverage,
                        reference_absolute_share=a.absolute_share.tolist(),vm_absolute_share=b.absolute_share.tolist(),
                        reference_relative_share=a.relative_share.tolist(),vm_relative_share=b.relative_share.tolist(),
                        early_late_error_db=b.early_late_db-a.early_late_db,
                        synthetic_feature_loss=features.loss(b.vector-a.vector))
    observed = {}
    render_recipe(lower.recipe,_observe=lambda node,samples,scope: observed.update({node['id']:samples.copy()}))
    contact = observed['contact']
    return dict(kind=lower.parameters.kind,pitch=lower.pitch,mallet=lower.mallet,
                scope='core' if lower.pitch<=83 else 'pruning-stress',
                passed=all(final[key]<=limit for key,limit in LIMITS.items() if key in final),
                failed_metrics=[key for key,limit in LIMITS.items() if key in final and final[key]>limit],
                total_error=final,structural_error=difference(reference,approx),
                integer_error=difference(approx,actual),spectral=spectral,
                contact=dict(requested_tau_seconds=lower.contact_tau_seconds,alpha_milli=lower.contact_alpha_milli,
                             effective_float_tau_seconds=-1/(RATE*math.log1p(-lower.contact_alpha_milli/1000)),
                             emitted_frames=len(contact),sum_relative_to_impulse=float(contact.sum()/32767),
                             final_sample_pcm=int(contact[-1]),plateau_bound_pcm=math.ceil(1000/lower.contact_alpha_milli)-1),
                mode_indices=lower.mode_indices,lowering=[asdict(m) for m in lower.modes],
                tail_ms=lower.tail_ms,release_ms=lower.release_ms,
                compiler_identity=lower.identity,wav_sha256=sha256(hit.wav).hexdigest())


def run(action):
    if action=='check':
        report = json.loads((OUTPUT/'report.json').read_text())
        require(report['limits']==LIMITS and report['implementation']==FittedMalletBridge.implementation_id,
                'Bridge protocol changed; generate a new report')
        verify_archive(RUN)
        for name,digest in report['source_sha256'].items():
            require(sha256((ROOT/name).read_bytes()).hexdigest()==digest,f'Bridge source changed: {name}')
        from submediant.song_model import SongData
        from submediant.studio import Studio, StudioDefinition
        for row in report['rows']:
            name = f"{row['kind']}-{row['pitch']}-{row['mallet']}"
            song = SongData.from_json((OUTPUT/'sequences'/f'{name}.json').read_bytes())
            rendered = Studio(StudioDefinition.modal()).session(song).render_audio()
            require(sha256(rendered).hexdigest()==row['wav_sha256'],'Bridge replay changed')
        print(f"Verified {len(report['rows'])} serialized sequences; engineering acceptance: {report['accepted']}")
        return
    frozen = verify_archive(RUN)
    require(not OUTPUT.exists(),'Bridge report already exists; preserve it rather than overwrite evidence')
    OUTPUT.mkdir(parents=True)
    protocol = dict(version='fitted-mallet-existing-ops-transfer-v2',limits=LIMITS,pitches=PITCHES,
                    internal_gain=4,final_gain_milli=250,
                    predecessor='build/fitted-mallet-bridge-v1/report.json; failed unchanged 1% relative-L2 gate',
                    freeze_sha256=frozen['freeze_sha256'],onset_alignment='none',normalization='none',
                    waveform_scale='oracle float times 32767; integer PCM unchanged',
                    comparison='synthetic backend transfer; no corpus opened or acoustic score recomputed')
    write_json(OUTPUT/'protocol.json',protocol)
    subprocess.run([sys.executable,str(ROOT/'scripts/fitted_bridge_oracle.py'),str(RUN),str(OUTPUT/'oracle.npz')],check=True)
    features = get_injector(MalletTransferConfig()).inject(TransferFeatures)
    rows = []; (OUTPUT/'sequences').mkdir()
    with np.load(OUTPUT/'oracle.npz',allow_pickle=False) as oracle:
        for kind in MODEL_KINDS:
            params = ResponseParameters(**frozen['fit']['candidates'][kind]['parameters'])
            audition = []; reference_audition = []
            for pitch in PITCHES:
                for mallet in ('hardrubber','rosewood'):
                    hit = compile_fitted_hit(params,pitch,mallet)
                    reference = oracle[f'{kind}_{pitch}_{mallet}']
                    row = case_metrics(hit,reference,features); rows.append(row)
                    name = f'{kind}-{pitch}-{mallet}'
                    write_json(OUTPUT/'sequences'/f'{name}.json',hit.song.to_wire())
                    if pitch in (65,72,79,83):
                        # Fixed 1.5 s slots, no loudness matching or rescaling.
                        audition.append(np.pad(hit.samples,(0,36000-len(hit.samples))))
                        pcm = np.trunc(reference*32767).astype(np.int32)
                        reference_audition.append(np.pad(pcm,(0,36000-len(pcm))))
            (OUTPUT/f'{kind}.wav').write_bytes(pcm_wav(np.concatenate(audition)))
            (OUTPUT/f'{kind}.oracle.wav').write_bytes(pcm_wav(np.concatenate(reference_audition)))
            print(f'{kind}: {sum(r["passed"] for r in rows if r["kind"]==kind)}/42 cases within applicable limits',flush=True)
    source_paths = [*sorted((ROOT/'src/submediant').rglob('*.py')),
                    *(ROOT/'scripts'/name for name in ('fitted_bridge_study.py','fitted_bridge_oracle.py','fitted_bridge_evidence.py','instrument_study.py'))]
    sources = {str(path.relative_to(ROOT)):sha256(path.read_bytes()).hexdigest() for path in source_paths}
    report = dict(protocol=protocol,limits=LIMITS,implementation=FittedMalletBridge.implementation_id,
                  source_sha256=sources,freeze_sha256=frozen['freeze_sha256'],
                  feature_method=features.analyzer.options.method(),rows=rows,
                  accepted=all(row['passed'] for row in rows if row['scope']=='core'),
                  stress_accepted=all(row['passed'] for row in rows if row['scope']=='pruning-stress'),
                  maxima={key:max(row['total_error'].get(key,0) for row in rows if row['scope']=='core') for key in LIMITS},
                  qualifications=['Engineering tolerances, not perceptual equivalence.',
                                  'Frozen effective profiles; unknown geometry, force and capture remain unresolved.',
                                  'No new physical identification, dataset license or acoustic validation claim.',
                                  'Original held-out losses and candidate ranking remain unchanged.'])
    write_json(OUTPUT/'report.json',report)
    write_json(OUTPUT/'profiles.json',dict(freeze_sha256=frozen['freeze_sha256'],
               profiles={kind:item['parameters'] for kind,item in frozen['fit']['candidates'].items()}))
    print(json.dumps(dict(accepted=report['accepted'],stress_accepted=report['stress_accepted'],maxima=report['maxima']),indent=2))
    print(OUTPUT/'report.json')
