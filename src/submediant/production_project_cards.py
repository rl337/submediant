"""Prepare the same declarative project card privately or for public review.

Reads only explicitly declared prepared media; does not execute producers.
"""
from html import escape
import re
from pathlib import Path
import shutil
import struct
import wave
from .production_project import owned,safe,file_hash,read_json,write_new
from .production_project_model import ProductionProject,ProjectWorkspace
from .production_project import ProductionProjectService


class ProductionProjectCards:
    def __init__(self,workspace:ProjectWorkspace,projects:ProductionProjectService):
        self.workspace,self.projects=workspace,projects
    def prepare(self,path,output,assets_root=None,strict=False,public=False):
        root,visibility,p=self.projects.load(path)
        source_digest=file_hash(root/'production-project.json')
        if ProductionProject.from_dict(read_json(root/'production-project.json'))!=p:raise ValueError('Project changed while reading')
        report=self.projects.validate(root,for_public=public)
        if not report['valid']:raise ValueError('Project must validate: '+'; '.join(report['errors']))
        output=Path(output)
        if not output.is_absolute():output=self.workspace.root/output
        output=safe(output,self.workspace.root/'build')
        if output.exists():raise ValueError('Card destination already exists')
        assets_root=Path(assets_root) if assets_root is not None else root
        if not assets_root.is_absolute():assets_root=self.workspace.root/assets_root
        safe(assets_root,assets_root)
        presentation={}
        if p.card.presentation_spec:
            spec=read_json(owned(root,p.card.presentation_spec))
            if spec.get('productionId')!=p.id or spec.get('edition')!=p.edition:raise ValueError('Presentation adapter identity/edition differs')
            # Frozen legacy presentation owns timing; project owns display identity.
            presentation={v['id']:v for v in spec.get('clips',[])+spec.get('comparisons',[])}
        producer_manifest=assets_root/'manifest.json'
        producer=read_json(producer_manifest) if producer_manifest.is_file() else None
        if assets_root!=root and producer is not None:
            if (producer.get('productionId'),producer.get('edition'),producer.get('permalink'))!=(p.id,p.edition,p.card.permalink):raise ValueError('Prepared media belongs to another project or edition')
            if producer.get('sourceProjectSha256')!=source_digest:
                # Explicit legacy adapter: bind its presentation and maintained score
                # inputs, while allowing runtime-dependent rendered-media hashes.
                required={a.key.sha256 for a in p.artifacts if a.root=='project'}
                if p.card.presentation_spec:required.add(file_hash(owned(root,p.card.presentation_spec)))
                inputs=producer.get('inputs')
                if not required or not isinstance(inputs,dict) or not required<=set(inputs.values()):raise ValueError('Prepared media is not bound to this project source edition')
        declared={f.path:f for f in p.files}
        missing=[];prepared=[];total=0
        for media in p.card.media:
            source=owned(assets_root,media.asset)
            if not source.exists():missing.append(media.id);continue
            total+=source.stat().st_size
            if total>self.workspace.max_bytes:raise ValueError('Card asset budget exceeded')
            actual_hash=file_hash(source)
            if assets_root==root:
                if media.asset not in declared or declared[media.asset].sha256!=actual_hash:raise ValueError('Card source media is not pinned in the project inventory')
            elif producer is not None:
                expected=producer.get('files',{}).get(media.asset)
                if not isinstance(expected,dict) or expected.get('sha256')!=actual_hash:raise ValueError('Prepared media differs from producer manifest')
            elif public:raise ValueError('Public card needs a verified prepared-media manifest')
            info=dict(id=media.id,kind=media.kind,label=media.label,caption=media.caption,section=media.section,sha256=file_hash(source),bytes=source.stat().st_size,path='assets/'+p.id+'/'+media.asset)
            if media.kind=='audio':
                with wave.open(str(source)) as stream:
                    if stream.getsampwidth()!=2 or stream.getnchannels() not in (1,2):raise ValueError('Card audio must be PCM16 mono/stereo')
                    frames=stream.getnframes();rate=stream.getframerate()
                    if not 8000<=rate<=96000 or not 0<frames/rate<=30:raise ValueError('Card auditions must be 0–30 seconds')
                    if len(stream.readframes(frames))!=frames*stream.getnchannels()*2:raise ValueError('Truncated card audio')
                    info.update(frames=frames,rate=rate,channels=stream.getnchannels(),duration_seconds=frames/rate)
                expected=presentation.get(media.id)
                if expected and frames!=round(expected['durationSeconds']*rate):raise ValueError('Preview duration differs from presentation specification')
                if expected:info['source_start_seconds']=expected.get('startSeconds')
            elif media.kind=='image':
                with source.open('rb') as stream:header=stream.read(32)
                if not header.startswith(b'\x89PNG\r\n\x1a\n') or len(header)<24:raise ValueError('Card visualizations must be prepared PNG files')
                width,height=struct.unpack('>II',header[16:24])
                if not 0<width<=20000 or not 0<height<=20000:raise ValueError('Invalid card image dimensions')
                info.update(width=width,height=height)
            prepared.append((source,info))
        blockers=[]
        if not p.card.sections:blockers.append('Production notes are missing')
        if not p.card.experiments:blockers.append('Attempted experiments/outcomes are missing')
        for kind in ('audio','image'):
            if not any(info['kind']==kind for _,info in prepared):blockers.append('Prepared '+kind+' examples are missing')
        blockers+=['Missing prepared media: '+id for id in missing]
        if (strict or public) and blockers:raise ValueError('Card is incomplete: '+'; '.join(blockers))
        output.mkdir(parents=True)
        for source,info in prepared:
            target=output/info['path'];target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                with source.open('rb') as a,target.open('xb') as b:shutil.copyfileobj(a,b,1048576)
            if file_hash(target)!=info['sha256']:raise ValueError('Card media changed during copy')
        def prose(value):
            parts=[];end=0
            for match in re.finditer(r'https://[^\s<>\"]+',value):
                url=match.group().rstrip('.,;)');parts.append(escape(value[end:match.start()]));parts.append('<a href="'+escape(url,quote=True)+'">'+escape(url)+'</a>');end=match.start()+len(url)
            parts.append(escape(value[end:]));return ''.join(parts)
        e=escape;parts=[f'<article data-production-id="{e(p.id)}"><header><p>{e(p.card.summary)}</p><p>By {e(p.author)} · Edition {e(p.edition)}</p><p>Permanent card: <a href="{e(p.card.permalink,quote=True)}">{e(p.card.permalink)}</a></p></header>']
        if producer is not None and 'exactReferenceSourceMatch' in producer:
            message=('These previews match the reference mono source performance exactly.' if producer['exactReferenceSourceMatch'] else 'These previews were re-synthesized in this build runtime and are not numerically verified against the reference audio.')
            parts.append('<p id="production-media-verification">'+message+'</p>')
        if blockers:parts.append('<p role="status">Incomplete card preview: '+e('; '.join(blockers))+'</p>')
        for section in p.card.sections:
            parts.append(f'<section id="{e(section.id)}"><h2>{e(section.title)}</h2>')
            parts.extend('<p>'+prose(value)+'</p>' for value in section.text)
            if section.kind=='experiments':
                for experiment in p.card.experiments:parts.append('<h3>'+e(experiment.title)+'</h3><p>'+e(experiment.attempted)+'</p><p><strong>Outcome:</strong> '+e(experiment.outcome)+'</p><p>'+e(experiment.qualification)+'</p>')
            if section.kind=='lineage':
                parts.append('<details><summary>Verified artifact editions and consumed inputs</summary>')
                for artifact in p.artifacts:
                    parts.append('<p>'+e('/'.join(artifact.key.identity))+' · '+e(artifact.role)+' · SHA-256 <code style="overflow-wrap:anywhere">'+artifact.key.sha256+'</code></p>')
                    for parent in artifact.parents:parts.append('<p>Consumes '+e('/'.join(parent.identity))+' · <code style="overflow-wrap:anywhere">'+parent.sha256+'</code></p>')
                parts.append('</details>')
            for _,info in prepared:
                if info['section']!=section.id:continue
                href=e(info['path'],quote=True)
                if info['kind']=='audio':
                    label=e(info['label']+f" ({info['duration_seconds']:g} seconds)")
                    parts.append(f'<div><p>{label}</p><audio controls preload="none" aria-label="{label}" src="{href}"></audio><p><a href="{href}" download>Download WAV</a> · {e(info["caption"])}</p></div>')
                elif info['kind']=='download':parts.append(f'<p><a href="{href}" download>{e(info["label"])}</a> · {e(info["caption"])}</p>')
                else:parts.append(f'<figure><a href="{href}" download><img src="{href}" alt="{e(info["label"],quote=True)}" style="max-width:100%"></a><figcaption>{e(info["caption"])}</figcaption></figure>')
            parts.append('</section>')
        parts.append('</article>');fragment='\n'.join(parts)
        (output/'fragment.html').write_text(fragment+'\n')
        (output/'card.html').write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'+e(p.title)+'</title><style>body{font:17px system-ui;color:#243743;background:#faf9f5;max-width:1000px;margin:3em auto;padding:0 1em;line-height:1.6}audio{width:100%}section{margin:2em 0}code{overflow-wrap:anywhere}</style><h1>'+e(p.title)+'</h1>'+fragment)
        (output/'card.rst').write_text(p.title+'\n'+'='*len(p.title)+'\n\n.. raw:: html\n   :file: fragment.html\n')
        if file_hash(root/'production-project.json')!=source_digest:raise ValueError('Project changed during card preparation')
        result=dict(schema='submediant.project-card/1',project=p.id,title=p.title,edition=p.edition,permalink=p.card.permalink,ready=not blockers,blockers=blockers,source_project_sha256=source_digest,media=[info for _,info in prepared],publication='Prepared only; no Git or deployment performed',files={f.relative_to(output).as_posix():file_hash(f) for f in output.rglob('*') if f.is_file()})
        write_new(output/'card-manifest.json',result);return result
