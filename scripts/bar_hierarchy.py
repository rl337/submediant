"""Snapshot native bars and audition their pinned kernels without changing backends."""
from pathlib import Path
from hashlib import sha256
import wave
import numpy as np
from submediant.component_model import require
from submediant.instrument_description import canonical_json,parse_json
from submediant.physics_templates import PhysicalModelTemplate,TemplateDerivation,BAR_FAMILY
from submediant.bar_templates import ResolvedBarTemplate
from scripts.auto_modeler import write_new

ROOT=Path(__file__).resolve().parents[1]

def extract(output):
    require(not output.exists(),'Preserve existing bar extraction')
    parent=PhysicalModelTemplate('struck-modal-response-v1',BAR_FAMILY,canonical_json(dict(representation='struck-modal-response')),
        'Shared response representation only. Integer compiled contact and floating contact convolution remain distinct; no shared measured geometry or learned numeric defaults.')
    rows=[]
    for name,backend,path in [('xylophone','integer-wiggle-modal-bank','xylophone/effective-tilt-v2.json'),('marimba','float-response-bank','marimba/register-v2.json')]:
        source=ROOT/'src/submediant/data'/path
        artifact=parse_json(source.read_text())
        child=TemplateDerivation(parent.identity,canonical_json(dict(backend=backend,artifact=artifact)),
            'Atomic snapshot of accepted native release; no fitting or promotion.',BAR_FAMILY)
        resolved=child.resolve(parent)
        require(resolved.payload()['artifact']==artifact,'Bar extraction changed artifact')
        rows.append((name,child,resolved,sha256(source.read_bytes()).hexdigest()))
    output.mkdir(parents=True)
    write_new(output/'parent.json',parse_json(parent.to_json()))
    for name,child,resolved,pin in rows:
        write_new(output/(name+'-derivation.json'),child.payload())
        write_new(output/(name+'-resolved.json'),resolved.payload())
    write_new(output/'lineage.json',dict(parent_identity=parent.identity,numeric_parent_learned=False,
        models=[dict(id=name,source_sha256=pin,artifact_identity=model.identity,native_audition=True,
            modeler_request=model.backend=='float-response-bank',pins_verified_by_render=False) for name,child,model,pin in rows]))
    write_new(output/'complete.json',dict(status='complete',files={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())}))
    print(output/'lineage.json')

def audition(path,output):
    model=ResolvedBarTemplate.parse(parse_json(path.read_text()));profile=model.profile()
    require(not output.exists(),'Preserve existing audition');output.mkdir(parents=True)
    try:
        if model.backend=='integer-wiggle-modal-bank':
            from submediant.xylophone_dsp import XylophoneKernelProvider,XylophonePreparationOptions
            from submediant.studio_instruments import RecipeRenderer
            provider=XylophoneKernelProvider(RecipeRenderer(),XylophonePreparationOptions())
            inventory=tuple(sorted(profile.hits,key=lambda h:(h.mallet,h.pitch)))
            for mallet in ('hardrubber','rosewood'):
                group=[h for h in inventory if h.mallet==mallet]
                require(sum(h.frames for h in group)<=provider.options.max_samples and
                    sum(h.work for h in group)<=provider.options.max_work,'Audition preparation budget exceeded')
            def render(hit):return provider.prepare((hit,))[hit.pitch]
        else:
            from submediant.marimba_dsp import MarimbaKernelProvider,MarimbaPreparationOptions,MarimbaResponseRenderer
            from submediant.marimba_equipment import MarimbaDefinition
            import math
            definition=MarimbaDefinition('template-audition','Template audition',profile=profile)
            provider=MarimbaKernelProvider(MarimbaResponseRenderer(),MarimbaPreparationOptions())
            inventory=profile.pins
            require(sum(p.frames for p in inventory)<=provider.options.max_samples and
                sum(p.frames*4*math.ceil(math.log2(2*p.frames)) for p in inventory)<=provider.options.max_work and
                max(p.frames*20 for p in inventory)<=provider.options.max_temporary_cost,'Audition preparation budget exceeded')
            def render(pin):return provider.prepare(definition,(pin,))[pin.pitch]
        # Stream one full ring at a time; bounded inventory, no normalization.
        offset=0;rows=[]
        with wave.open(str(output/'inventory.wav'),'wb') as stream:
            stream.setnchannels(1);stream.setsampwidth(2);stream.setframerate(24000)
            for hit in inventory:
                kernel=render(hit)
                rows.append(dict(pitch=hit.pitch,mallet=getattr(hit,'mallet',None),start_frame=offset,frames=len(kernel)))
                stream.writeframes(np.rint(kernel*32767).astype('<i2').tobytes())
                stream.writeframes(bytes(4800));offset+=len(kernel)+2400
                del kernel
        write_new(output/'complete.json',dict(status='complete',backend=model.backend,artifact_identity=model.identity,
            verified_native_unit_pins=len(inventory),wav_sha256=sha256((output/'inventory.wav').read_bytes()).hexdigest(),
            gain=1,pcm='mono 24000 Hz; round-to-even float*32767 to signed little-endian int16',inventory=rows,
            scope='Native kernel inventory agreement only; no provenance authentication, arrangement or model promotion'))
        print(output/'complete.json')
    except BaseException as error:
        write_new(output/'failed.json',dict(error=str(error)));raise
