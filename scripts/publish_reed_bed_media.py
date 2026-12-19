"""Publish only the reviewed Reed Bed bundle using a short-lived Actions token.

Dispatch supplies bounded uncommitted Git blob IDs, never executable content.
Blob transport remains in GitHub object storage and is not promised deletion.
No media is attached to a Git tree. The permanent website input is the verified
release asset, not those transport objects.
"""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
REPOSITORY='rl337/submediant'
TAG='media-reed-bed-card-v1'
CHUNK_BYTES=262144
PLAN=ROOT/'examples/productions/reed-bed/media-release.json'

def chunk_ids(value,total):
    if not isinstance(value,str) or len(value)>4096:raise ValueError('Invalid transport input length')
    parts=json.loads(value)
    if not isinstance(parts,list) or len(parts)!=(total+CHUNK_BYTES-1)//CHUNK_BYTES or not 1<=len(parts)<=64:raise ValueError('Invalid chunk count')
    if any(not isinstance(p,str) or not re.fullmatch('[0-9a-f]{40}',p) for p in parts):raise ValueError('Invalid chunk identifier')
    return parts

def reconstruct(parts,plan,read_blob):
    result=bytearray()
    for index,ident in enumerate(parts):
        block=read_blob(ident);expected=min(CHUNK_BYTES,plan['bytes']-index*CHUNK_BYTES)
        if not isinstance(block,bytes) or len(block)!=expected:raise ValueError('Transport chunk size differs')
        if hashlib.sha1(b'blob '+str(len(block)).encode()+b'\0'+block).hexdigest()!=ident:raise ValueError('Transport Git object differs')
        result.extend(block)
        if len(result)>plan['bytes']:raise ValueError('Transport exceeds archive budget')
    if len(result)!=plan['bytes'] or hashlib.sha256(result).hexdigest()!=plan['sha256']:raise ValueError('Reconstructed archive differs from reviewed pin')
    with zipfile.ZipFile(io.BytesIO(result)) as archive:
        members=archive.infolist();names=[x.filename for x in members]
        if len(names)!=len(set(names)) or set(names)!=set(plan['files']):raise ValueError('Archive inventory differs')
        total=0
        for member in members:
            if member.is_dir() or stat.S_IFMT(member.external_attr>>16) not in (0,stat.S_IFREG) or member.flag_bits&1:raise ValueError('Unsafe archive member')
            pin=plan['files'][member.filename]
            if member.file_size!=pin['bytes']:raise ValueError('Archive member size differs')
            with archive.open(member) as stream:data=stream.read(pin['bytes']+1)
            total+=len(data)
            if len(data)!=pin['bytes'] or total>20_000_000 or hashlib.sha256(data).hexdigest()!=pin['sha256']:raise ValueError('Archive member content differs')
    return bytes(result)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):raise ValueError('Authenticated API redirects are not allowed')

class GitHub:
    def __init__(self,token):self.token=token;self.opener=urllib.request.build_opener(NoRedirect())
    def request(self,url,method='GET',data=None,content_type='application/json'):
        parsed=urllib.parse.urlsplit(url)
        if parsed.scheme!='https' or parsed.hostname not in ('api.github.com','uploads.github.com') or parsed.username is not None or parsed.password is not None or parsed.port is not None or parsed.fragment or not parsed.path.startswith('/repos/'+REPOSITORY+'/'):raise ValueError('Unexpected publication API destination')
        headers={'Authorization':'Bearer '+self.token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'Submediant-reviewed-media-publisher/1','Content-Type':content_type}
        if isinstance(data,dict):data=json.dumps(data).encode()
        request=urllib.request.Request(url,method=method,data=data,headers=headers)
        with self.opener.open(request,timeout=60) as response:body=response.read(1_000_001)
        if len(body)>1_000_000:raise ValueError('API response exceeded budget')
        return json.loads(body)
    def api(self,path,**kwargs):return self.request('https://api.github.com/repos/'+REPOSITORY+path,**kwargs)
    def blob(self,ident):
        record=self.api('/git/blobs/'+ident)
        if record.get('encoding')!='base64' or type(record.get('size')) is not int or not 0<record['size']<=CHUNK_BYTES:raise ValueError('Invalid transport blob')
        data=base64.b64decode(''.join(record['content'].splitlines()),validate=True)
        if len(data)!=record['size']:raise ValueError('Truncated transport blob')
        return data

def verify_public_asset(plan):
    # Public download intentionally has no Authorization header, including redirects.
    with urllib.request.urlopen(plan['url'],timeout=60) as response:data=response.read(plan['bytes']+1)
    if len(data)!=plan['bytes'] or hashlib.sha256(data).hexdigest()!=plan['sha256']:raise ValueError('Published asset differs from pin')

def publish(github,parts,plan,target,plan_blob_sha):
    try:release=github.api('/releases/tags/'+TAG)
    except urllib.error.HTTPError as error:
        if error.code!=404:raise
        release=None
    asset_name=Path(urllib.parse.urlsplit(plan['url']).path).name
    if release:
        if release.get('tag_name')!=TAG or release.get('draft') or not release.get('prerelease'):raise ValueError('Conflicting release identity')
        origin=release.get('target_commitish','')
        if not isinstance(origin,str) or not re.fullmatch('[0-9a-f]{40}',origin):raise ValueError('Release origin must pin a commit')
        tag=github.api('/git/ref/tags/'+TAG)
        obj=tag.get('object',{})
        if obj.get('type')!='commit' or obj.get('sha')!=origin:raise ValueError('Release tag origin differs')
        declaration=github.api('/contents/examples/productions/reed-bed/media-release.json?ref='+origin)
        if declaration.get('sha')!=plan_blob_sha:raise ValueError('Release origin has a different reviewed media contract')
        matches=[a for a in release.get('assets',[]) if a['name']==asset_name]
        if matches:
            if len(matches)!=1 or matches[0]['size']!=plan['bytes']:raise ValueError('Conflicting existing asset')
            verify_public_asset(plan);return 'existing asset verified'
    # Validate the complete transport and member pins before any remote mutation.
    data=reconstruct(parts,plan,github.blob)
    if release is None:
        release=github.api('/releases',method='POST',data=dict(tag_name=TAG,target_commitish=target,name='Reed Bed · selected production-card media',body='Pinned listening excerpts, measured chart, delivery summary and rights notes for accepted continuity-v9. Presentation-only publication, not a software release or full production transfer. Bundle SHA-256: '+plan['sha256'],draft=False,prerelease=True,make_latest='false'))
        if release.get('target_commitish')!=target:raise ValueError('Created release did not pin the dispatch commit')
    ident=release['id']
    if type(ident) is not int or ident<=0:raise ValueError('Invalid release ID')
    uploaded=github.request('https://uploads.github.com/repos/'+REPOSITORY+'/releases/'+str(ident)+'/assets?'+urllib.parse.urlencode({'name':asset_name}),method='POST',data=data,content_type='application/zip')
    if uploaded.get('name')!=asset_name or uploaded.get('size')!=plan['bytes']:raise ValueError('Uploaded asset metadata differs')
    return 'asset uploaded'

def main():
    if os.environ.get('GITHUB_REPOSITORY')!=REPOSITORY or os.environ.get('GITHUB_REF')!='refs/heads/main' or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch':raise ValueError('Publisher requires its reviewed main-branch dispatch')
    plan_bytes=PLAN.read_bytes();plan=json.loads(plan_bytes)
    plan_blob_sha=hashlib.sha1(b'blob '+str(len(plan_bytes)).encode()+b'\0'+plan_bytes).hexdigest()
    expected='https://github.com/'+REPOSITORY+'/releases/download/'+TAG+'/reed-bed-card-'+plan['sha256'][:24]+'.zip'
    if plan['url']!=expected or plan['productionId']!='reed-bed' or plan['edition']!='score-closeout-card-publication-v1' or type(plan['bytes']) is not int or not 0<plan['bytes']<=20_000_000:raise ValueError('Unexpected fixed publication contract')
    target=os.environ['GITHUB_SHA']
    if not re.fullmatch('[0-9a-f]{40}',target):raise ValueError('Invalid dispatch commit')
    parts=chunk_ids(os.environ['CARD_TRANSPORT_CHUNKS'],plan['bytes']);result=publish(GitHub(os.environ['GITHUB_TOKEN']),parts,plan,target,plan_blob_sha)
    out=ROOT/'build/publication/reed-bed';out.mkdir(parents=True,exist_ok=True)
    report=dict(status=result,publication_commit=target,python=sys.version,media_url=plan['url'],sha256=plan['sha256'],bytes=plan['bytes'],transport_blob_ids=parts,transport_storage='Uncommitted GitHub blob objects; outside normal commit history/clones, not guaranteed deletion.',files=plan['files'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))

if __name__=='__main__':main()
