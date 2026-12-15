"""Report a completed frozen experiment; never optimize or change its selection."""
from dataclasses import asdict,replace
from hashlib import sha256
import json
import platform
import sys
import numpy as np
import scipy
import soundfile as sf
from scripts.ukulele_fit_study import ROOT,OUTPUT,write_json,profile_from_dict,performance_source
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.component_model import SignalRef,require,identity


def qualified_profile(candidate):
    prior=profile_from_dict(candidate['profile'])
    result=replace(prior,qualification=
        'Experimental effective fit to the pinned CC0 FreePats ukulele recording set. '
        'Unknown physical dimensions, reference string assignments and microphone/room response. '
        'Parameters are not a unique physical reconstruction. See frozen selection and held-out report; '
        'no candidate is promoted by this audition.')
    require(all(getattr(result,k)==getattr(prior,k) for k in prior.__dataclass_fields__ if k!='qualification'),
        'Corrected export changed audio parameters')
    return result


def report(score_project=None):
    selection=json.loads((OUTPUT/'selection.json').read_text())
    held=json.loads((OUTPUT/'test-results.json').read_text())
    marker=json.loads((OUTPUT/'test-opened.json').read_text())
    require(marker['selectionSha256']==sha256((OUTPUT/'selection.json').read_bytes()).hexdigest(),'Frozen selection changed')
    protocol=json.loads((OUTPUT/'protocol.json').read_text())
    require(selection['protocolSha256']==sha256((OUTPUT/'protocol.json').read_bytes()).hexdigest(),'Frozen protocol changed')
    from scripts.ukulele_fit_study import verify_source
    require(verify_source()==protocol['source'],'Pinned reference source changed')
    for name,digest in protocol['snapshot'].items():
        require(sha256((OUTPUT/'baseline'/name).read_bytes()).hexdigest()==digest,'Baseline snapshot changed')
    source=performance_source(protocol,score_project)
    song=MusicalSong.load(source/'song.json');binding=PerformanceBinding.load(source/'binding.json')
    definition=EquipmentStudioDefinition.load(source/'warm.equipment.json')
    records={};baseline=selection['candidates']['baseline']
    baseline_test=held['results']['baseline']['meanLoss'];phase_prior=held['zeroPhaseSensitivity']['baseline']['meanLoss']
    for key,candidate in selection['candidates'].items():
        result=dict(converged=candidate['converged'])
        if 'profile' not in candidate:
            records[key]=result;continue
        result.update(trainingLoss=candidate['training']['meanLoss'],validationLoss=candidate['validation']['meanLoss'],
            heldoutLoss=held['results'][key]['meanLoss'],
            validationChangePercent=100*(candidate['validation']['meanLoss']/baseline['validation']['meanLoss']-1),
            heldoutChangePercent=100*(held['results'][key]['meanLoss']/baseline_test-1),
            zeroPhaseHeldoutChangePercent=100*(held['zeroPhaseSensitivity'][key]['meanLoss']/phase_prior-1),
            perNote=[dict(pitch=r['pitch'],loss=r['loss']) for r in held['results'][key]['rows']])
        if candidate['converged']:
            profile=profile_from_dict(candidate['profile']) if key=='baseline' else qualified_profile(candidate)
            payload=dict(format='submediant.effective-ukulele',version=1,
                dimensions=dict(length_m=None,tension_n=None,linear_density_kg_m=None),profile=asdict(profile))
            profile_path=OUTPUT/f'{key}.profile.json';write_json(profile_path,payload)
            # Render the reloaded portable data, not an unrecorded in-memory fit.
            reloaded=profile_from_dict(json.loads(profile_path.read_text())['profile'])
            require(reloaded==profile,'Portable profile round trip changed parameters')
            studio=replace(definition,devices=tuple(replace(d,profile=reloaded) if d.id=='uke' else d for d in definition.devices))
            wav=OUTPUT/f'lanterns-{key}.wav'
            with EquipmentStudio(studio).session(song,binding).export(wav) as rendered:
                samples=rendered.signals[SignalRef(('mix',),'out')][:]
                result.update(wav=str(wav),wavSha256=rendered.wav_sha256,renderId=rendered.render_id,
                    profileSha256=sha256(profile_path.read_bytes()).hexdigest(),profileIdentity=reloaded.identity,
                    frozenCandidateProfileIdentity=identity(profile_from_dict(candidate['profile'])),
                    metadataCorrection='qualification only' if key!='baseline' else 'none',
                    peak=float(np.max(abs(samples))),rms=float(np.sqrt(np.mean(samples*samples))),frames=rendered.frames)
                if key=='baseline':
                    require(rendered.wav_sha256==json.loads((OUTPUT/'protocol.json').read_text())['baselineWavSha256'],'Baseline audio changed')
        records[key]=result
    result=dict(selected=selection['selected'],promotion='none; authored default retained',
        conclusion='Selected body fit improved validation but worsened held-out error. Source-only alternatives are exploratory auditions, not a post-test replacement selection.',
        candidates=records,environment=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,soundfile=sf.__version__,platform=platform.platform()),
        provenance={name:sha256((OUTPUT/name).read_bytes()).hexdigest() for name in ('protocol.json','selection.json','test-results.json','test-opened.json')},
        reportCodeSha256=sha256((ROOT/'scripts/ukulele_fit_report.py').read_bytes()).hexdigest(),
        listening='All full performances use identical score, expression and master gain; body weighting changes output loudness. No observation filter or sample playback.')
    write_json(OUTPUT/'report.json',result)
    print(json.dumps(dict(selected=result['selected'],promotion=result['promotion'],candidates={k:{field:v[field] for field in
        ('converged','validationChangePercent','heldoutChangePercent','zeroPhaseHeldoutChangePercent','peak','rms') if field in v} for k,v in records.items()}),indent=2))
