"""Metadata-first acquisition of broader bowed references; no optimizer or promotion."""
import argparse,json,re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlparse,unquote,quote
from hashlib import sha256
from collections import Counter
from scripts.bowed_physics_study import fetch
from scripts.auto_modeler import write_new
from submediant.component_model import require

class Links(HTMLParser):
    def __init__(self):super().__init__();self.urls=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            for k,v in attrs:
                if k=='href' and v:self.urls.append(v)

def parse_note(s):
    m=re.fullmatch(r'([A-G])([b#]?)([0-8])',s);require(m is not None,'Unrecognized note')
    letter,acc,octave=m.groups();return 12*(int(octave)+1)+dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)[letter]+({'':0,'b':-1,'#':1}[acc])

def catalog(out):
    require(not out.exists(),'Preserve metadata snapshots');out.mkdir(parents=True)
    license_url='https://theremin.music.uiowa.edu/MIS.html';permission=fetch(license_url)
    require(b'without restrictions' in permission,'Review source permission');(out/'permission.html').write_bytes(permission)
    rows=[];pages=[]
    for family in ('Violin','Viola','Cello'):
        url=f'https://theremin.music.uiowa.edu/MIS-Pitches-2012/MIS{family}2012.html';raw=fetch(url);name=family.lower()+'.html';(out/name).write_bytes(raw)
        parser=Links();parser.feed(raw.decode('latin1'));pages.append(dict(url=url,file=name,sha256=sha256(raw).hexdigest()))
        for link in sorted(set(parser.urls)):
            source=urljoin(url,link);filename=Path(unquote(urlparse(source).path)).name
            m=re.fullmatch(r'(Violin|Viola|Cello)\.(arco|pizz)\.(pp|mf|ff)\.sul([CGDAE])\.([A-G][b#]?[0-8])\.stereo\.aiff?',filename)
            if not m:continue
            inst,art,dyn,string,note=m.groups()
            require(inst==family,'Mismatched sample family')
            source=quote(unquote(source),safe=':/')
            rows.append(dict(id=filename,family=family.lower(),articulation=art,dynamic=dyn,string=string,note=note,pitch=parse_note(note),url=source))
    require(len({r['url'] for r in rows})==len(rows),'Duplicate source entries')
    write_new(out/'catalog.json',dict(format='submediant.bowed-reference-catalog',version=1,rows=rows,pages=pages,permission=dict(url=license_url,file='permission.html',sha256=sha256(permission).hexdigest(),statement='Publisher permits project use without restrictions; no SPDX license asserted'),audio_decoded=False))
    print(json.dumps(dict(files=len(rows),families={f:dict(count=sum(r['family']==f for r in rows),pitches=sorted(set(r['pitch'] for r in rows if r['family']==f)),dynamics=sorted(set(r['dynamic'] for r in rows if r['family']==f)),strings=sorted(set(r['string'] for r in rows if r['family']==f))) for f in ('violin','viola','cello')}),indent=2))

def tinysol_catalog(out):
    import csv,io
    from hashlib import md5
    require(not out.exists(),'Preserve metadata snapshots')
    url='https://zenodo.org/records/3685367/files/TinySOL_metadata.csv?download=1';raw=fetch(url)
    require(md5(raw).hexdigest()=='a86c9bb115f69e61f2f25872e397fc4a','TinySOL metadata checksum changed')
    page=fetch('https://zenodo.org/records/3685367')
    out.mkdir(parents=True);(out/'metadata.csv').write_bytes(raw);(out/'release.html').write_bytes(page)
    families={'Violin':'violin','Viola':'viola','Cello':'cello'};rows=[]
    for r in csv.DictReader(io.StringIO(raw.decode())):
        if r['Instrument (in full)'] not in families:continue
        rows.append(dict(id=r['Path'],family=families[r['Instrument (in full)']],articulation='arco',dynamic=r['Dynamics'],
            string=r['String ID (if applicable)'],string_convention='1 is highest, reverse of Submediant physical string numbering',
            pitch=int(r['Pitch ID']),note=r['Pitch'],official_fold=int(r['Fold']),processed=r['Needed digital retuning']=='TRUE',
            resampled=bool(re.search(r'(?:-|_)R[0-9]',r['Path'])),source_metadata=r))
    write_new(out/'catalog.json',dict(format='submediant.bowed-reference-catalog',version=1,rows=rows,metadata_sha256=sha256(raw).hexdigest(),
        source='https://zenodo.org/records/3685367',license='CC-BY-4.0',attribution='Carmine-Emanuele Cella, Daniele Ghisi, Vincent Lostanlen, Fabien Lévy, Joshua Fineberg, Yan Maresz. TinySOL v6 (2020). DOI:10.5281/zenodo.3685367.',
        archive=dict(url='https://zenodo.org/records/3685367/files/TinySOL.tar.gz?download=1',md5='36030a7fe389da86c3419e5ee48e3b7f',max_bytes=1200000000),audio_decoded=False))
    print(json.dumps(dict(files=len(rows),families={f:dict(files=sum(r['family']==f for r in rows),dynamics=sorted(set(r['dynamic'] for r in rows if r['family']==f)),pitch_min=min(r['pitch'] for r in rows if r['family']==f),pitch_max=max(r['pitch'] for r in rows if r['family']==f)) for f in families.values()},resampled=sum(r['resampled'] for r in rows)),indent=2))


def role_for(row):
    if row.get('resampled'):return 'excluded-resampled'
    if row['pitch'] in (62,67,69):return 'development'
    return ('train','evaluation','reserved')[row['pitch']%3]

def register(iowa,tiny,out):
    require(not out.exists(),'Preserve corpus registrations');rows=[]
    for source,folder in (('iowa',iowa),('tinysol',tiny)):
        c=json.loads((folder/'catalog.json').read_text())
        for row in c['rows']:
            rows.append(dict(row,source=source,role=role_for(row) if source=='iowa' else 'unassigned-source',exposure='Previously used pitch group' if row['pitch'] in (62,67,69) else 'Broader earlier research exposure unknown; not certified fresh'))
    out.mkdir(parents=True)
    write_new(out/'protocol.json',dict(format='submediant.expanded-bowed-corpus',version=1,rows=rows,
        catalogs={str(folder.resolve()):sha256((folder/'catalog.json').read_bytes()).hexdigest() for folder in (iowa,tiny)},
        split='Iowa family+MIDI pitch across strings/articulations stays together:62/67/69development, other pitch%3:0train,1evaluation,2reserved. TinySOL roles deferred until fitting protocol; official folds and digital retuning/resampling flags retained. No TinySOL waveform extraction or decoding in this acquisition.',
        acquisition='Download Iowa train/development files and inspect headers only. Acquire complete TinySOL archive bytes and checksum, without listing/extracting/decoding its audio members; its training/transfer use remains unassigned.',
        limits=['Iowa ff only; TinySOL pp/mf/ff. Neither establishes measured specimen dimensions.','Separate sources do not certify independent instruments or prior nonexposure.','Old fitter is D-string/ff-only and must be adapted before using this corpus.','Training diagnostic qualification is independent of eventual model fit; evaluation waveform access awaits frozen models.']))
    write_new(out/'registered.json',dict(protocol_sha256=sha256((out/'protocol.json').read_bytes()).hexdigest()))
    print(dict(Counter((r['source'],r['role']) for r in rows)),flush=True)

def acquire(out,cache,iowa_only=False):
    import subprocess,concurrent.futures
    from hashlib import md5
    import soundfile as sf
    p=json.loads((out/'protocol.json').read_text());require(sha256((out/'protocol.json').read_bytes()).hexdigest()==json.loads((out/'registered.json').read_text())['protocol_sha256'],'Protocol changed')
    require(not (out/'acquired.json').exists(),'Preserve completed inventory');cache.mkdir(parents=True,exist_ok=True)
    for folder,digest in p['catalogs'].items():require(sha256((Path(folder)/'catalog.json').read_bytes()).hexdigest()==digest,'Catalog changed')
    inventory=[];errors=[]
    def inspect(row,path):
        require(path.stat().st_size<=8000000,'Audio byte bound')
        with sf.SoundFile(path) as f:
            require(8000<=f.samplerate<=96000 and 1<=f.channels<=2 and 0<f.frames<=f.samplerate*30,'Audio header bound')
            header=dict(sample_rate=f.samplerate,channels=f.channels,frames=f.frames,subtype=f.subtype,duration=f.frames/f.samplerate)
        return dict(source=row['source'],id=row['id'],role=row['role'],family=row['family'],pitch=row['pitch'],dynamic=row['dynamic'],string=row['string'],path=str(path.resolve()),sha256=sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,header=header,waveform_decoded=False)
    def iowa_one(row):
        path=cache/'iowa'/row['id'];path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():
            raw=fetch(row['url']);temporary=path.with_suffix(path.suffix+'.part');temporary.write_bytes(raw);temporary.replace(path)
        return inspect(row,path)
    selected=[r for r in p['rows'] if r['role'] in ('train','development')]
    iowa=[r for r in selected if r['source']=='iowa']
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(iowa_one,r):r for r in iowa}
        for future in concurrent.futures.as_completed(jobs):
            row=jobs[future]
            try:inventory.append(future.result())
            except Exception as e:errors.append(dict(source='iowa',id=row['id'],error=str(e)))
            if (len(inventory)+len(errors))%25==0:print('Iowa',len(inventory),'downloaded;',len(errors),'errors',flush=True)
    inventory.sort(key=lambda r:r['id']);errors.sort(key=lambda r:r['id'])
    checkpoint=out/'iowa-acquisition.json'
    if checkpoint.exists():
        previous=json.loads(checkpoint.read_text())
        require(sorted(previous['files'],key=lambda r:r['id'])==inventory and sorted(previous['errors'],key=lambda r:r['id'])==errors,'Acquisition checkpoint differs; preserve it and register a new run')
    else:write_new(checkpoint,dict(files=inventory,errors=errors))
    if iowa_only:
        print(json.dumps(dict(scope='iowa',files=len(inventory),errors=errors,tinysol='not acquired or verified')),flush=True)
        return
    tiny_folder=next(Path(folder) for folder in p['catalogs'] if 'archive' in json.loads((Path(folder)/'catalog.json').read_text()))
    catalog=json.loads((tiny_folder/'catalog.json').read_text());archive=cache/'TinySOL-v6.tar.gz';spec=catalog['archive']
    if not archive.exists():
        partial=archive.with_suffix('.part')
        print('Downloading TinySOL archive (about1GB)',flush=True)
        subprocess.run(['curl','--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https','--max-time','3600','--continue-at','-','--max-filesize',str(spec['max_bytes']),'--output',str(partial),spec['url']],check=True)
        require(partial.stat().st_size<=spec['max_bytes'],'Archive byte bound');partial.replace(archive)
    require(archive.stat().st_size<=spec['max_bytes'],'Cached archive byte bound')
    digest=md5();strong=sha256()
    with archive.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576),b''):digest.update(chunk);strong.update(chunk)
    require(digest.hexdigest()==spec['md5'],'Archive checksum mismatch')
    # Preserve TinySOL for a separately registered dynamics/transfer protocol.
    write_new(out/'acquired.json',dict(files=inventory,errors=errors,archive=dict(path=str(archive.resolve()),md5=digest.hexdigest(),sha256=strong.hexdigest(),bytes=archive.stat().st_size),
        coverage={source:dict(Counter(r['family'] for r in inventory if r['source']==source)) for source in ('iowa','tinysol')},
        status='complete' if not errors else 'partial-with-listed-errors',waveform_decoding='No signal samples read; headers only. Iowa evaluation/reserved files not downloaded. TinySOL audio members unextracted and undecoded.'))
    print(out/'acquired.json',flush=True)

def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    for name in ('catalog','tinysol-catalog'):s.add_parser(name).add_argument('output',type=Path)
    r=s.add_parser('register');r.add_argument('iowa',type=Path);r.add_argument('tinysol',type=Path);r.add_argument('output',type=Path)
    r=s.add_parser('acquire');r.add_argument('output',type=Path);r.add_argument('cache',type=Path);r.add_argument('--iowa-only',action='store_true')
    a=p.parse_args(argv)
    if a.action=='catalog':catalog(a.output.resolve())
    elif a.action=='tinysol-catalog':tinysol_catalog(a.output.resolve())
    elif a.action=='register':register(a.iowa.resolve(),a.tinysol.resolve(),a.output.resolve())
    else:acquire(a.output.resolve(),a.cache.resolve(),a.iowa_only)
