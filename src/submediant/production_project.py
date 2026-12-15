"""Filesystem-only source-project validation, receipts and reviewed snapshots.

No operation invokes Git, executes a producer, renders audio, or deploys a site.
All optional producer/asset roots are supplied explicitly by the caller.
"""
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import uuid
from datetime import datetime,timezone
from pyiv import Config
from .production_handoff import Artifact,ArtifactKey,Handoff,relative_path,ident,record
from .production_project_model import (MANIFEST,ROLES,ProductionProject,ProjectWorkspace,
    ProjectFile,ProjectCard,ProjectPublication,ProjectRelocation)

FORBIDDEN={'.git','.env','.venv','__pycache__','node_modules','build','.DS_Store','.pytest_cache'}


def file_hash(path):
    h=sha256()
    with Path(path).open('rb') as f:
        while data:=f.read(1048576):h.update(data)
    return h.hexdigest()


def filesystem_device(path):
    """Device of the nearest existing ancestor, without creating directories."""
    path=Path(path)
    while not path.exists():path=path.parent
    return path.stat().st_dev


def canonical_hash(value):return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def read_json(path):
    if Path(path).is_symlink() or not stat.S_ISREG(Path(path).lstat().st_mode):raise ValueError('Metadata must be a regular unlinked file')
    if path.stat().st_size>8_000_000:raise ValueError('Project metadata exceeds budget')
    return json.loads(path.read_text())


def write_new(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def safe(path,boundary):
    path=Path(path).absolute();boundary=Path(boundary).absolute()
    if '..' in path.parts or not path.is_relative_to(boundary):raise ValueError('Path escapes declared boundary')
    for p in (path,*path.parents):
        if p.is_symlink():raise ValueError('Linked paths are not managed')
    return path


def owned(root,relative):
    relative_path(relative)
    if any(part in FORBIDDEN or part.startswith('.env.') for part in Path(relative).parts) or Path(relative).suffix in ('.pem','.key','.p12','.pfx','.pyc') or Path(relative).name=='credentials.json':raise ValueError('Metadata, credentials or generated runtime files cannot be owned sources')
    p=safe(Path(root)/relative,root)
    if p.exists() and (not stat.S_ISREG(p.lstat().st_mode) or p.stat().st_nlink!=1):raise ValueError('Expected regular owned file')
    return p


class ProductionProjectService:
    """Typed injected manager for maintained source projects and publication plans."""
    def __init__(self,workspace:ProjectWorkspace):self.workspace=workspace
    def location(self,path):
        p=Path(path)
        if not p.is_absolute():p=self.workspace.root/p
        p=safe(p,self.workspace.root)
        if p.name==MANIFEST:p=p.parent
        if p.is_relative_to(self.workspace.root/'local-music'):return p,'private'
        if p.is_relative_to(self.workspace.root/'examples'):return p,'public'
        raise ValueError('Projects must live under local-music/ or examples/')
    def load(self,path):
        root,visibility=self.location(path)
        return root,visibility,ProductionProject.from_dict(read_json(owned(root,MANIFEST)))
    def discover(self):
        result=[]
        for folder in ('examples','local-music'):
            base=safe(self.workspace.root/folder,self.workspace.root)
            if not base.exists():continue
            seen=0
            for parent,dirs,names in os.walk(base,followlinks=False):
                seen+=len(dirs)+len(names)
                if seen>100000:raise ValueError('Project discovery budget exceeded')
                dirs[:]=[d for d in dirs if d not in FORBIDDEN and not (Path(parent)/d).is_symlink()]
                if '.project-pending.json' in names and MANIFEST not in names:
                    result.append(dict(path=str(Path(parent).relative_to(self.workspace.root)),visibility='private' if folder=='local-music' else 'public',valid_manifest=False,state='pending-transfer',error='Incomplete owned transfer; inspect or recover explicitly'))
                if MANIFEST in names:
                    try:
                        root,visibility,p=self.load(Path(parent));result.append(dict(id=p.id,title=p.title,edition=p.edition,status=p.status,visibility=visibility,path=str(root.relative_to(self.workspace.root)),valid_manifest=True))
                    except (ValueError,OSError) as error:result.append(dict(path=str(Path(parent).relative_to(self.workspace.root)),valid_manifest=False,error=str(error)))
        return sorted(result,key=lambda row:row['path'])
    def initialize(self,id,title,author,kind='song',visibility='private'):
        ident(id);target=safe(self.workspace.directory(visibility)/id,self.workspace.root)
        if target.exists():raise ValueError('Project destination exists')
        target.mkdir(parents=True)
        files=[]
        for role in ROLES:
            folder=target/role;folder.mkdir();p=folder/'README.md';p.write_text(f'# {role.title()}\n\nMaintained {role} for {title}. Generated outputs belong under build/.\n')
            files.append(ProjectFile(f'{role}/README.md',file_hash(p),role,'unknown'))
        readme=target/'README.md';readme.write_text(f'# {title}\n\nBy {author}. Draft production project; Git and publishing remain manual.\n')
        files.append(ProjectFile('README.md',file_hash(readme),'notes','unknown'))
        project=ProductionProject(id,title,kind,'draft-1','draft',author,(('software','unknown'),('artwork','unknown')),'standard',tuple((r,r) for r in ROLES),tuple(files),(),(),(),ProjectCard(f'https://rl337.org/submediant/production-cards/{id}.html','Draft production card.',(),(),()),ProjectPublication(False,'No release selection or metadata review yet.',()),ProjectRelocation(False,'Review producer paths and dependencies before transferring.'))
        write_new(target/MANIFEST,project.to_dict());return self.validate(target)
    def adopt(self,path,id,title,author,kind,edition,files,paths=(),license='unknown'):
        """Register an existing source directory in place, with an explicit inventory."""
        root,_=self.location(path)
        if not root.is_dir() or (root/MANIFEST).exists():raise ValueError('Adoption requires an existing unregistered directory')
        if not files or len(files)>self.workspace.max_files:raise ValueError('Select a bounded owned file inventory')
        inventory=[];total=0
        for relative in files:
            source=owned(root,relative)
            if not source.is_file():raise ValueError('Missing adopted source file')
            total+=source.stat().st_size
            if total>self.workspace.max_bytes:raise ValueError('Adopted source budget exceeded')
            inventory.append(ProjectFile(relative,file_hash(source),'source',license))
        project=ProductionProject(id,title,kind,edition,'draft',author,(('software',license),('artwork',license)),'legacy',tuple(paths),tuple(inventory),(),(),(),ProjectCard(f'https://rl337.org/submediant/production-cards/{id}.html','Draft production card.',(),(),()),ProjectPublication(False,'Adopted in place; public selection and metadata are not reviewed.',()),ProjectRelocation(False,'Existing producer dependencies and paths need portability review.'))
        write_new(root/MANIFEST,project.to_dict());return self.validate(root)
    def _graphs(self,root,project):
        graphs=[]
        inventory={f.path:f.sha256 for f in project.files}
        for path in project.handoffs:
            receipt_path=owned(root,path)
            if inventory.get(path)!=file_hash(receipt_path):raise ValueError('Consumed receipt is not pinned in inventory')
            receipt=read_json(receipt_path)
            record(receipt,('schema','handoff_path','handoff_sha256','payloads','verification'))
            if not isinstance(receipt['payloads'],list) or len(receipt['payloads'])>128:raise ValueError('Invalid receipt payload budget')
            if receipt.get('schema')!='production.receipt/1':raise ValueError('Unsupported consumed receipt')
            handoff=owned(root,receipt['handoff_path'])
            if inventory.get(receipt['handoff_path'])!=receipt['handoff_sha256']:raise ValueError('Consumed descriptor is not pinned in inventory')
            if file_hash(handoff)!=receipt['handoff_sha256']:raise ValueError('Consumed handoff descriptor changed')
            graph=Handoff.from_dict(read_json(handoff))
            roots={k.identity:k for k in graph.roots}
            payloads=receipt['payloads']
            if len(payloads)!=len(roots):raise ValueError('Receipt payload closure differs')
            covered=set()
            for payload in payloads:
                record(payload,('key','path'))
                key=ArtifactKey.from_dict(payload['key'])
                if roots.get(key.identity)!=key or key.identity in covered:raise ValueError('Receipt key differs from handoff')
                if inventory.get(payload['path'])!=key.sha256:raise ValueError('Consumed payload is not pinned in inventory')
                if file_hash(owned(root,payload['path']))!=key.sha256:raise ValueError('Consumed payload changed')
                covered.add(key.identity)
            graphs.append(graph)
        nodes={}
        for node in [*(a for g in graphs for a in g.artifacts),*project.artifacts]:
            previous=nodes.get(node.key.identity)
            if previous is not None:
                if replace(previous,path=node.path,root=node.root)!=node:raise ValueError('Conflicting immutable artifact edition')
            else:nodes[node.key.identity]=node
        return nodes,graphs
    def graph(self,path,artifact_ids=None):
        root,_,p=self.load(path);nodes,_=self._graphs(root,p)
        if artifact_ids is None:selected=[a.key for a in p.artifacts]
        else:
            selected=[]
            for selector in artifact_ids:
                matches=[a.key for a in p.artifacts if selector in (a.key.id,a.key.edition+'/'+a.key.id,'/'.join(a.key.identity))]
                if len(matches)!=1:raise ValueError('Unknown or ambiguous artifact edition: '+selector)
                if matches[0] not in selected:selected.append(matches[0])
        if not selected:raise ValueError('Empty artifact selection')
        required={}
        def visit(key):
            if key.identity in required:return
            node=nodes.get(key.identity)
            if node is None or node.key!=key:raise ValueError('Missing immutable input edition')
            required[key.identity]=node
            for parent in node.parents:visit(parent)
        for key in selected:visit(key)
        result=Handoff(tuple(selected),tuple(required.values()));result.validate();return result
    def validate(self,path,for_public=False):
        root,visibility,p=self.load(path);errors=[];warnings=[];total=0
        if len(p.files)>self.workspace.max_files:errors.append('Owned file count exceeds budget')
        for item in p.files:
            try:
                source=owned(root,item.path)
                if not source.is_file():raise ValueError('Missing owned file: '+item.path)
                total+=source.stat().st_size
                if total>self.workspace.max_bytes:raise ValueError('Owned source bytes exceed budget')
                if file_hash(source)!=item.sha256:raise ValueError('Changed owned bytes: '+item.path)
            except (ValueError,OSError) as error:errors.append(str(error))
        if total>self.workspace.max_bytes:errors.append('Owned source bytes exceed budget')
        for role,relative in p.paths:
            try:
                target=safe(root/relative,root)
                if not target.exists():errors.append('Missing source role: '+role)
                elif p.layout=='standard' and not target.is_dir():errors.append('Standard source role must be a directory: '+role)
            except (ValueError,OSError) as error:errors.append(str(error))
        for dep in p.dependencies:
            base=self.workspace.root/({'workspace':'','private':'local-music','build':'build'}[dep.scope])
            try:
                target=safe(base/dep.target,self.workspace.root)
                if not target.exists():(warnings if dep.scope=='build' else errors).append(f'Missing {dep.scope} dependency: {dep.target}')
                elif dep.sha256 is not None:
                    if not target.is_file() or target.stat().st_size>self.workspace.max_bytes or file_hash(target)!=dep.sha256:errors.append('Changed dependency bytes: '+dep.target)
            except ValueError as error:errors.append(str(error))
            if for_public and dep.scope=='workspace' and dep.sha256 is None:errors.append('Public source dependency needs a file hash: '+dep.target)
            if for_public and (dep.scope=='private' or dep.scope=='workspace' and not dep.distributable):errors.append('Unreviewed/private release dependency: '+dep.target)
        for artifact in p.artifacts:
            if artifact.root=='build':
                try:
                    target=owned(self.workspace.root/'build',artifact.path)
                    if not target.exists():warnings.append('Missing generated artifact: '+artifact.key.id)
                    elif target.stat().st_size>self.workspace.max_bytes or file_hash(target)!=artifact.key.sha256:errors.append('Changed generated artifact: '+artifact.key.id)
                except (ValueError,OSError) as error:errors.append(str(error))
        try:
            nodes,graphs=self._graphs(root,p)
            if p.artifacts:
                timing=self.graph(root).validate()
                for row in timing:
                    if row['coverage']=='partial':warnings.append('Explicit partial timeline coverage: '+row['artifact']+' consumes '+row['parent'])
            for g in graphs:g.validate()
        except (ValueError,OSError) as error:errors.append(str(error))
        if not p.relocation.ready:warnings.append('Relocation needs review: '+p.relocation.notes)
        if not p.publication.reviewed:
            (errors if for_public else warnings).append('Public files and metadata have not been reviewed')
        if for_public:
            for role,license in p.licenses:
                if license.lower() in ('unknown','private','reserved'):errors.append('Unknown project distribution terms: '+role)
            if not p.publication.files:errors.append('Public selection is empty')
            for f in p.files:
                if f.path in p.publication.files and f.license.lower() in ('unknown','private','reserved'):errors.append('Unknown distribution terms: '+f.path)
        return dict(id=p.id,title=p.title,edition=p.edition,visibility=visibility,valid=not errors,errors=errors,warnings=warnings,files=len(p.files),bytes=total,inputs=[dict(path=h,sha256=next(f.sha256 for f in p.files if f.path==h)) for h in p.handoffs])
    def _update(self,root,project,expected):
        if file_hash(root/MANIFEST)!=expected:raise ValueError('Project changed while updating')
        temporary=root/('.project-update-'+uuid.uuid4().hex+'.json')
        write_new(temporary,project.to_dict());os.replace(temporary,root/MANIFEST)
    def track(self,path,relative,role,license):
        with self._lock():
            root,_,project=self.load(path);expected=file_hash(root/MANIFEST)
            source=owned(root,relative)
            if not source.is_file() or source.stat().st_size>self.workspace.max_bytes:raise ValueError('Expected bounded source file')
            sha=file_hash(source)
            if any(a.path==relative and a.key.sha256!=sha for a in project.artifacts):raise ValueError('Recorded artifacts are immutable; record a new edition')
            item=ProjectFile(relative,sha,role,license)
            files=tuple(f for f in project.files if f.path!=relative)+(item,)
            updated=replace(project,files=files,publication=replace(project.publication,reviewed=False,notes='Source inventory changed; review files and metadata again.'))
            self._update(root,updated,expected);return item.to_dict()
    def record_artifact(self,path,source,id,edition,role,format,parents=(),clock=None,space=None,storage='project',coverage_policy='full'):
        with self._lock():
            root,_,project=self.load(path);expected=file_hash(root/MANIFEST)
            ident(id);ident(edition)
            if storage not in ('project','build'):raise ValueError('Unknown artifact storage')
            source=owned(root if storage=='project' else self.workspace.root/'build',source)
            if not source.is_file() or source.stat().st_size>self.workspace.max_bytes:raise ValueError('Expected bounded artifact bytes')
            key=ArtifactKey('submediant',project.id,edition,id,file_hash(source))
            if any(a.key.identity==key.identity for a in project.artifacts):raise ValueError('Artifact edition already recorded')
            nodes,_=self._graphs(root,project)
            for parent in parents:
                if parent.identity not in nodes or nodes[parent.identity].key!=parent:raise ValueError('Unverified artifact parent')
            relative=f'editions/{edition}/{id}/{source.name}' if storage=='project' else source.relative_to(self.workspace.root/'build').as_posix()
            artifact=Artifact(key,relative,role,format,tuple(parents),clock,space,coverage_policy=coverage_policy,root=storage)
            candidate_nodes={**nodes,key.identity:artifact};closure={}
            def include(item):
                if item.identity in closure:return
                node=candidate_nodes[item.identity];closure[item.identity]=node
                for parent in node.parents:include(parent)
            include(key)
            Handoff((key,),tuple(closure.values())).validate()
            if storage=='project':
                relative=f'editions/{edition}/{id}/{source.name}'
                target=owned(root,relative)
                if target.exists():raise ValueError('Artifact snapshot path exists')
                target.parent.mkdir(parents=True,exist_ok=True)
                with source.open('rb') as a,target.open('xb') as b:shutil.copyfileobj(a,b,1048576)
                if file_hash(target)!=key.sha256 or file_hash(source)!=key.sha256:raise ValueError('Artifact changed during recording')
                files=project.files+(ProjectFile(relative,key.sha256,'edition','unknown'),)
            else:
                relative=source.relative_to(self.workspace.root/'build').as_posix();files=project.files
            updated=replace(project,files=files,artifacts=project.artifacts+(artifact,),publication=replace(project.publication,reviewed=False,notes='New artifact edition; public selection and metadata need review.'))
            self._update(root,updated,expected);return artifact.to_dict()
    def export_handoff(self,path,output,artifact_ids=None):
        report=self.validate(path)
        if not report['valid']:raise ValueError('Project inputs must validate before handoff')
        graph=self.graph(path,artifact_ids)
        root,_,project=self.load(path)
        for key in graph.roots:
            node=next(a for a in graph.artifacts if a.key==key)
            source=owned(root if node.root=='project' else self.workspace.root/'build',node.path)
            if not source.is_file() or file_hash(source)!=key.sha256:raise ValueError('Selected output is not available intact')
        output=Path(output)
        if not output.is_absolute():output=self.workspace.root/output
        output=safe(output,self.workspace.root/'build')
        output.parent.mkdir(parents=True,exist_ok=True);write_new(output,graph.to_dict())
        return dict(path=str(output),sha256=file_hash(output),roots=[k.to_dict() for k in graph.roots],ancestry_only_records=len(graph.artifacts)-len(graph.roots))
    def verify_handoff(self,handoff_path,producer_root,producer_build_root=None):
        incoming=safe(Path(handoff_path).absolute(),Path(handoff_path).absolute().parent)
        if not incoming.is_file() or incoming.stat().st_size>8_000_000:raise ValueError('Handoff metadata exceeds budget or is not a file')
        with incoming.open('rb') as stream:raw=stream.read(8_000_001)
        if len(raw)>8_000_000:raise ValueError('Handoff metadata exceeds budget')
        graph=Handoff.from_dict(json.loads(raw))
        descriptor_hash=sha256(raw).hexdigest()
        owners={(k.producer,k.project) for k in graph.roots}
        if len(owners)!=1:raise ValueError('A receipt must select one explicit producer root')
        nodes={a.key.identity:a for a in graph.artifacts};total=0
        producer_root=Path(producer_root).absolute()
        for key in graph.roots:
            node=nodes[key.identity]
            if node.root=='build' and producer_build_root is None:raise ValueError('Explicit producer build root required')
            source=owned(producer_root if node.root=='project' else Path(producer_build_root).absolute(),node.path)
            if not source.is_file():raise ValueError('Missing selected producer output')
            total+=source.stat().st_size
            if total>self.workspace.max_bytes:raise ValueError('Handoff payload budget exceeded')
            if file_hash(source)!=key.sha256:raise ValueError('Changed producer output: '+key.id)
        return dict(sha256=descriptor_hash,roots=[k.to_dict() for k in graph.roots],payload_bytes=total,ancestry_only_records=len(graph.artifacts)-len(graph.roots),timing=graph.validate(),adapter=graph.adapter)
    def consume_handoff(self,path,handoff_path,producer_root,expected_digest,producer_build_root=None):
        with self._lock():
            root,_,project=self.load(path)
            if not self.validate(root)['valid']:raise ValueError('Consumer project must validate')
            report=self.verify_handoff(handoff_path,producer_root,producer_build_root)
            if report['sha256']!=expected_digest:raise ValueError('Handoff changed since review')
            source_manifest=file_hash(root/MANIFEST)
            folder=owned(root,'editions/placeholder').parent/'handoffs'/expected_digest
            if folder.exists():raise ValueError('Receipt already exists')
            folder.mkdir(parents=True)
            handoff_file=folder/'handoff.json'
            with Path(handoff_path).open('rb') as a,handoff_file.open('xb') as b:shutil.copyfileobj(a,b)
            if file_hash(handoff_file)!=expected_digest:raise ValueError('Handoff changed while importing')
            graph=Handoff.from_dict(read_json(handoff_file))
            files=list(project.files);files.append(ProjectFile(handoff_file.relative_to(root).as_posix(),expected_digest,'handoff','unknown'))
            nodes={a.key.identity:a for a in graph.artifacts};payloads=[]
            for n,key in enumerate(graph.roots):
                node=nodes[key.identity];target=folder/f'payload-{n}-{key.id}'
                base=producer_root if node.root=='project' else producer_build_root
                with owned(base,node.path).open('rb') as a,target.open('xb') as b:shutil.copyfileobj(a,b,1048576)
                if file_hash(target)!=key.sha256:raise ValueError('Producer changed while importing')
                relative=target.relative_to(root).as_posix();files.append(ProjectFile(relative,key.sha256,'consumed-artifact','unknown'));payloads.append(dict(key=key.to_dict(),path=relative))
            receipt=folder/'receipt.json'
            write_new(receipt,dict(schema='production.receipt/1',handoff_path=handoff_file.relative_to(root).as_posix(),handoff_sha256=expected_digest,payloads=payloads,verification='Selected root bytes verified and snapshotted; ancestors are metadata-only provenance.'))
            relative=receipt.relative_to(root).as_posix();files.append(ProjectFile(relative,file_hash(receipt),'receipt','unknown'))
            updated=replace(project,files=tuple(files),handoffs=project.handoffs+(relative,),publication=replace(project.publication,reviewed=False,notes='New consumed input; files and metadata need review.'))
            self._graphs(root,updated)
            if file_hash(root/MANIFEST)!=source_manifest:raise ValueError('Consumer project changed before receipt commit')
            temporary=root/('.project-update-'+uuid.uuid4().hex+'.json')
            write_new(temporary,updated.to_dict());os.replace(temporary,root/MANIFEST)
            return dict(receipt=relative,handoff_sha256=expected_digest,source_retained=True,ancestry_only_records=report['ancestry_only_records'])
    @contextmanager
    def _lock(self):
        root=safe(self.workspace.root/'build',self.workspace.root);root.mkdir(exist_ok=True)
        path=root/'production-projects.lock'
        try:fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        except FileExistsError:raise ValueError('Project management writer is active; inspect stale locks manually') from None
        try:
            with os.fdopen(fd,'w') as f:f.write(str(os.getpid()))
            yield
        finally:path.unlink()
    def plan_transfer(self,path,to):
        root,visibility,p=self.load(path);target=safe(self.workspace.directory(to)/p.id,self.workspace.root)
        report=self.validate(root,for_public=to=='public');blockers=list(report['errors'])
        if not p.relocation.ready:blockers.append('Portability is not reviewed')
        if filesystem_device(safe(self.workspace.root/'build',self.workspace.root))!=filesystem_device(target):blockers.append('Transfer staging and destination must share a filesystem')
        if target.exists() or target==root or target.is_relative_to(root) or root.is_relative_to(target):blockers.append('Destination exists or aliases source')
        selected=set(p.publication.files if to=='public' else (f.path for f in p.files))
        if p.card.presentation_spec and p.card.presentation_spec not in selected:blockers.append('Presentation specification is not selected')
        artifacts=tuple(a for a in p.artifacts if a.root=='build' or a.path in selected)
        receipts=tuple(h for h in p.handoffs if h in selected)
        paths=tuple((role,value) for role,value in p.paths if any(f==value or f.startswith(value+'/') for f in selected))
        projected=replace(p,layout='standard' if set(dict(paths))==set(ROLES) else 'legacy',paths=paths,files=tuple(f for f in p.files if f.path in selected),artifacts=artifacts,handoffs=receipts,publication=replace(p.publication,files=tuple(sorted(selected))))
        # All consumed parents in the new descriptor must remain covered by its
        # selected receipts or selected owned outputs; don't disclose unrelated nodes.
        available={a.key.identity:a for a in artifacts}
        for receipt in receipts:
            try:
                data=read_json(owned(root,receipt))
                closure={data['handoff_path'],*(r['path'] for r in data['payloads'])}
                if closure-selected:blockers.append('Release omits consumed payload closure: '+receipt)
                for a in Handoff.from_dict(read_json(owned(root,data['handoff_path']))).artifacts:available[a.key.identity]=a
            except (ValueError,OSError) as error:blockers.append(str(error))
        for node in artifacts:
            for parent in node.parents:
                if parent.identity not in available or available[parent.identity].key!=parent:blockers.append('Release omits an artifact ancestor: '+parent.id)
        plan=dict(source=str(root.relative_to(self.workspace.root)),destination=str(target.relative_to(self.workspace.root)),to=to,source_manifest_sha256=file_hash(root/MANIFEST),dependency_hashes=[dict(scope=d.scope,target=d.target,sha256=d.sha256) for d in p.dependencies],files=[f.to_dict() for f in projected.files],excluded=[f.path for f in p.files if f.path not in selected],public_metadata=projected.to_dict(),blockers=sorted(set(blockers)),can_transfer=not blockers,semantics='verified snapshot; source retained; no Git or deployment')
        plan['digest']=canonical_hash(plan);return plan
    def apply_transfer(self,path,to,expected_digest):
        with self._lock():
            plan=self.plan_transfer(path,to)
            if plan['digest']!=expected_digest:raise ValueError('Transfer plan changed; review it again')
            if not plan['can_transfer']:raise ValueError('Transfer is blocked: '+'; '.join(plan['blockers']))
            source=self.workspace.root/plan['source'];target=self.workspace.root/plan['destination']
            stage=self.workspace.root/'build/project-transfers'/uuid.uuid4().hex;stage.mkdir(parents=True)
            write_new(stage/'plan.json',plan)
            write_new(stage/'run.json',dict(owner=plan['public_metadata']['id'],purpose='Reviewed project snapshot transfer',createdUtc=datetime.now(timezone.utc).isoformat(),status='pending',retention='Recoverable transfer evidence',expected_plan_digest=expected_digest))
            payload=stage/'payload';payload.mkdir()
            for row in plan['files']:
                src=owned(source,row['path']);dst=payload/row['path'];dst.parent.mkdir(parents=True,exist_ok=True)
                with src.open('rb') as a,dst.open('xb') as b:shutil.copyfileobj(a,b,1048576)
                if file_hash(dst)!=row['sha256']:raise ValueError('Source changed while copying')
            if self.plan_transfer(path,to)['digest']!=expected_digest:raise ValueError('Source changed before publication')
            target.parent.mkdir(parents=True,exist_ok=True);target.mkdir()  # exclusive reservation, never replace
            write_new(target/'.project-pending.json',dict(stage=str(stage.relative_to(self.workspace.root)),digest=expected_digest))
            for row in plan['files']:
                dst=target/row['path'];dst.parent.mkdir(parents=True,exist_ok=True)
                with (payload/row['path']).open('rb') as a,dst.open('xb') as b:shutil.copyfileobj(a,b,1048576)
                if file_hash(dst)!=row['sha256']:raise ValueError('Published copy differs')
            final=self.plan_transfer(path,to)
            if final['source_manifest_sha256']!=plan['source_manifest_sha256'] or any(b!='Destination exists or aliases source' for b in final['blockers']):raise ValueError('Source metadata or dependencies changed before completion')
            for row in plan['files']:
                if file_hash(owned(source,row['path']))!=row['sha256']:raise ValueError('Source changed before completion')
            descriptor=stage/'descriptor.json'
            write_new(descriptor,plan['public_metadata'])
            os.link(descriptor,target/MANIFEST)  # atomic exclusive commit of complete JSON
            descriptor.unlink()
            (target/'.project-pending.json').unlink()
            write_new(stage/'complete.json',dict(destination=plan['destination'],digest=expected_digest))
            return dict(destination=str(target),source_retained=True,validation=self.validate(target),journal=str(stage/'plan.json'))
    def recover(self,path):
        with self._lock():return self._recover(path)
    def _recover(self,path):
        """Discard only an unchanged, incomplete owned transfer; never a release."""
        root,_=self.location(path);marker=root/'.project-pending.json'
        pending=read_json(owned(root,'.project-pending.json'))
        stage=safe(self.workspace.root/pending['stage'],self.workspace.root/'build/project-transfers')
        plan=read_json(stage/'plan.json')
        if canonical_hash({k:v for k,v in plan.items() if k!='digest'})!=pending['digest'] or plan['digest']!=pending['digest'] or str(root.relative_to(self.workspace.root))!=plan['destination']:raise ValueError('Recovery ownership mismatch')
        if (root/MANIFEST).exists():
            if read_json(root/MANIFEST)!=plan['public_metadata']:raise ValueError('Completed descriptor changed')
            descriptor=stage/'descriptor.json'
            if descriptor.exists() and descriptor.samefile(root/MANIFEST):descriptor.unlink()
            report=self.validate(root)
            if not report['valid']:raise ValueError('Completed snapshot failed validation')
            marker.unlink();return dict(status='completed_snapshot_preserved')
        allowed={row['path']:row['sha256'] for row in plan['files']}
        actual=[p for p in root.rglob('*') if p.is_file() or p.is_symlink()]
        for p in actual:
            if p==marker:continue
            relative=p.relative_to(root).as_posix()
            if relative not in allowed or p.is_symlink() or file_hash(p)!=allowed[relative]:raise ValueError('Recovery preserves changed or unrelated files')
        allowed_dirs={parent.as_posix() for name in allowed for parent in Path(name).parents if parent.as_posix()!='.'}
        if any(p.relative_to(root).as_posix() not in allowed_dirs for p in root.rglob('*') if p.is_dir()):raise ValueError('Recovery preserves unrelated directories')
        for p in actual:p.unlink()
        for p in sorted((p for p in root.rglob('*') if p.is_dir()),key=lambda p:len(p.parts),reverse=True):p.rmdir()
        root.rmdir();return dict(status='incomplete_snapshot_discarded',journal=str(stage/'plan.json'))


class ProductionProjectConfig(Config):
    """Owning workspace and implementation hooks; injector stays at the CLI root."""
    def get_workspace(self):return ProjectWorkspace(Path.cwd())
    def get_service_class(self):return ProductionProjectService
    def get_cards_class(self):
        from .production_project_cards import ProductionProjectCards
        return ProductionProjectCards
    def configure(self):
        from .production_project_cards import ProductionProjectCards
        super().configure();self.register_instance(ProjectWorkspace,self.get_workspace());self.register(ProductionProjectService,self.get_service_class(),singleton=True);self.register(ProductionProjectCards,self.get_cards_class(),singleton=True)
