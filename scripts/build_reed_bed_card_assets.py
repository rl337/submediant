"""Verify pinned, selected Reed Bed media and prepare its public project card.

No private session, synthesis, latest-release discovery or downloaded code runs.
Generated archives, staging, verified caches and prepared cards stay under build/.
"""
from hashlib import sha256
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import sys
import urllib.request
import uuid
import wave
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
PROJECT=ROOT/'examples/productions/reed-bed'
BASE=ROOT/'build/docs/production-cards'
MAX_BYTES=20_000_000

def digest(path):return sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())
def write_json(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

def validate_plan(plan):
    if plan.get('schema')!='submediant.published-card-media/1':raise ValueError('Unknown published media schema')
    expected=plan.get('sha256','')
    if not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected):raise ValueError('Invalid archive hash')
    if type(plan.get('bytes')) is not int or not 0<plan['bytes']<=MAX_BYTES:raise ValueError('Invalid archive byte budget')
    url=plan.get('url','')
    if not isinstance(url,str) or not re.fullmatch(r'https://github\.com/rl337/submediant/releases/download/[a-z0-9-]+/reed-bed-card-'+expected[:24]+r'\.zip',url):raise ValueError('Expected explicitly pinned Reed Bed release asset')
    files=plan.get('files')
    if not isinstance(files,dict) or not 1<=len(files)<=32:raise ValueError('Invalid member inventory')
    total=0
    for name,info in files.items():
        if not isinstance(name,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*\.(wav|png|json|txt)',name) or '..' in name:raise ValueError('Unsafe media member')
        if not isinstance(info,dict) or set(info)!= {'sha256','bytes'}:raise ValueError('Invalid media pin')
        if not isinstance(info['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',info['sha256']):raise ValueError('Invalid member hash')
        if type(info['bytes']) is not int or not 0<info['bytes']<=MAX_BYTES:raise ValueError('Invalid member byte budget')
        total+=info['bytes']
    if total>MAX_BYTES:raise ValueError('Decompressed media budget exceeded')
    return plan

def validate_media(name,data):
    if name.endswith('.wav'):
        with wave.open(io.BytesIO(data)) as stream:
            frames=stream.getnframes();channels=stream.getnchannels();rate=stream.getframerate()
            if stream.getsampwidth()!=2 or channels not in (1,2) or rate!=24000 or not 0<frames/rate<=30:raise ValueError('Expected bounded24k PCM16 card audio')
            if len(stream.readframes(frames))!=frames*channels*2:raise ValueError('Truncated card audio')
    elif name.endswith('.png'):
        if len(data)<24 or data[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('Invalid card PNG')
        width,height=struct.unpack('>II',data[16:24])
        if not 0<width<=4000 or not 0<height<=4000:raise ValueError('Card image dimensions exceeded')
        from PIL import Image
        with Image.open(io.BytesIO(data)) as image:image.verify()
    else:
        text=data.decode('utf-8')
        if any(value in text for value in ('/Users/','/home/','local-music/')):raise ValueError('Private locator in public media')
        if name.endswith('.json'):json.loads(text)

def verify_payload(folder,files):
    members=list(folder.iterdir())
    if {p.name for p in members}!=set(files) or any(not p.is_file() or p.is_symlink() for p in members):raise ValueError('Cached media inventory changed')
    for name,info in files.items():
        path=folder/name
        if path.stat().st_size!=info['bytes'] or digest(path)!=info['sha256']:raise ValueError('Cached media changed: '+name)
        validate_media(name,path.read_bytes())

def unpack(data,files,folder):
    """No extractall: verify inventory, type, actual bounded bytes and hashes."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        items=archive.infolist();names=[i.filename for i in items]
        if len(names)!=len(set(names)) or set(names)!=set(files):raise ValueError('Unexpected, duplicate or missing archive members')
        total=0
        for item in items:
            mode=stat.S_IFMT(item.external_attr>>16)
            if item.is_dir() or mode not in (0,stat.S_IFREG) or item.flag_bits&1:raise ValueError('Unsafe archive member type')
            info=files[item.filename]
            if item.file_size!=info['bytes']:raise ValueError('Archive member size differs from pin')
            with archive.open(item) as stream:content=stream.read(info['bytes']+1)
            total+=len(content)
            if len(content)!=info['bytes'] or total>MAX_BYTES or sha256(content).hexdigest()!=info['sha256']:raise ValueError('Archive content differs from pin')
            validate_media(item.filename,content)
            with (folder/item.filename).open('xb') as target:target.write(content)
    verify_payload(folder,files)

def download(plan):
    request=urllib.request.Request(plan['url'],headers={'User-Agent':'Submediant-production-card/1'})
    with urllib.request.urlopen(request,timeout=60) as response:data=response.read(plan['bytes']+1)
    return data

def cached_media(plan,base,fetch=download):
    validate_plan(plan);base=Path(base);base.mkdir(parents=True,exist_ok=True)
    if base.is_symlink():raise ValueError('Symlinked media cache')
    key=plan['sha256'];cache=base/key;archive=base/(key+'.zip');lock=base/(key+'.lock')
    if cache.is_symlink() or archive.is_symlink():raise ValueError('Symlinked cached media')
    lock.mkdir()  # Exclusive owned writer; stale locks require explicit inspection.
    try:
        if archive.exists():
            if not archive.is_file() or archive.stat().st_size!=plan['bytes'] or digest(archive)!=key:raise ValueError('Cached archive changed')
        if cache.exists():verify_payload(cache,plan['files']);return cache
        data=archive.read_bytes() if archive.exists() else fetch(plan)
        if len(data)!=plan['bytes'] or sha256(data).hexdigest()!=key:raise ValueError('Downloaded archive differs from pin')
        if not archive.exists():
            with archive.open('xb') as target:target.write(data)
        stage=base/(key+'.stage-'+uuid.uuid4().hex);stage.mkdir()
        unpack(data,plan['files'],stage)
        if cache.exists():raise ValueError('Media cache changed during preparation')
        os.rename(stage,cache)  # Promoted only after all actual members validate.
        return cache
    finally:lock.rmdir()

def prepare():
    from submediant.production_project import ProductionProjectService,safe
    from submediant.production_project_model import ProjectWorkspace
    from submediant.production_project_cards import ProductionProjectCards
    manager=ProductionProjectService(ProjectWorkspace(ROOT));report=manager.validate(PROJECT,for_public=True)
    if not report['valid']:raise ValueError('Public card declaration must validate: '+str(report['errors']))
    plan=load(PROJECT/'media-release.json');_,_,project=manager.load(PROJECT)
    if (plan['productionId'],plan['edition'])!=(project.id,project.edition):raise ValueError('Media publication identity differs')
    cache=cached_media(plan,safe(BASE/'reed-bed-media-cache',ROOT/'build'))
    project_hash=digest(PROJECT/'production-project.json');key=sha256((project_hash+plan['sha256']+digest(__file__)).encode()).hexdigest()
    # Media are cached by their reviewed pins. Render the cheap HTML afresh from
    # the maintained declaration, rather than trusting an editable HTML cache.
    build=BASE/'reed-bed-card-builds'/(key+'-'+uuid.uuid4().hex)
    media=build/'media';media.mkdir(parents=True)
    for name in plan['files']:shutil.copy2(cache/name,media/name)
    write_json(media/'manifest.json',dict(productionId=project.id,edition=project.edition,permalink=project.card.permalink,sourceProjectSha256=project_hash,originatingPrivateProjectSha256=plan['sourceProjectSha256'],sourcePreparedCardSha256=plan['sourcePreparedCardSha256'],acceptedScoreEdition=plan['acceptedScoreEdition'],bundleSha256=plan['sha256'],files=plan['files']))
    for name,pin in plan['files'].items():
        if digest(media/name)!=pin['sha256']:raise ValueError('Prepared media changed')
    output=build/'card'
    ProductionProjectCards(manager.workspace,manager).prepare(PROJECT,output,media,strict=True,public=True)
    prepared=load(output/'card-manifest.json')
    for name,expected in prepared['files'].items():
        if digest(output/name)!=expected:raise ValueError('Cached public card changed')
    stable=BASE/'reed-bed-project-card';stable.mkdir(parents=True,exist_ok=True)
    for name in [*prepared['files'],'card-manifest.json']:
        target=stable/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(output/name,target)
    return stable

def publish(source,html):
    source=Path(source);html=Path(html);manifest=load(source/'card-manifest.json')
    for name,expected in manifest['files'].items():
        if name.startswith('assets/'):
            if digest(source/name)!=expected:raise ValueError('Prepared publication media changed')
            target=html/'production-cards'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/name,target)
            if digest(target)!=expected:raise ValueError('Published card media changed')
    target=html/'_static/production-cards/reed-bed';target.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source/'card-manifest.json',target/'card-manifest.json')
    return manifest

def check_published(html):
    html=Path(html);page=html/'production-cards/reed-bed.html';manifest=load(html/'_static/production-cards/reed-bed/card-manifest.json')
    class Audio(HTMLParser):
        def __init__(self):super().__init__();self.audio=[];self.downloads=[]
        def handle_starttag(self,tag,attributes):
            attrs=dict(attributes)
            if tag=='audio':self.audio.append(attrs)
            if tag=='a' and 'download' in attrs:self.downloads.append(attrs.get('href'))
    parsed=Audio();text=page.read_text();parsed.feed(text);expected={m['path']:m for m in manifest['media'] if m['kind']=='audio'}
    if len(parsed.audio)!=len(expected) or len(expected)!=5:raise ValueError('Published Reed Bed audio count differs')
    if any(value in text for value in ('/Users/','/home/','local-music/','not deployed','not claimed live')):raise ValueError('Private or stale publication prose')
    for attrs in parsed.audio:
        if 'controls' not in attrs or 'autoplay' in attrs or attrs.get('preload')!='none' or not attrs.get('aria-label'):raise ValueError('Inaccessible published audio')
        name=attrs.get('src');info=expected[name];path=page.parent/name
        if name not in parsed.downloads or digest(path)!=info['sha256']:raise ValueError('Published listening file changed')
        validate_media(path.name,path.read_bytes())
    for media in manifest['media']:
        if digest(page.parent/media['path'])!=media['sha256']:raise ValueError('Published media hash differs')
    print('Checked5 pinned Reed Bed excerpts, chart, delivery summary and public provenance')

if __name__=='__main__':print(prepare())
