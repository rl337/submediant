"""Bounded acquisition of new ukulele references, without decoding their audio.

Original Freesound downloads require an authenticated account. Public catalogue
pages and CC0 GitHub archives can be inspected without credentials.
"""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import os
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'.env/data/ukulele-reference-expansion'
OUTPUT=ROOT/'build/ukulele-reference-expansion'


def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def fetch(url,limit):
    request=urllib.request.Request(url,headers={'User-Agent':'Submediant-reference-inventory/1.0'})
    with urllib.request.urlopen(request,timeout=30) as response:
        raw=response.read(limit+1);final=response.url
    if len(raw)>limit:raise ValueError('Download byte budget exceeded')
    return raw,final


class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.href=None;self.label=[];self.meta={}
    def handle_starttag(self,tag,attrs):
        if tag=='meta':
            attributes=dict(attrs);key=attributes.get('name',attributes.get('property'))
            if key:self.meta[key]=attributes.get('content','')
        if tag=='a':self.href=dict(attrs).get('href');self.label=[]
    def handle_data(self,text):
        if self.href is not None:self.label.append(text)
    def handle_endtag(self,tag):
        if tag=='a' and self.href is not None:
            self.links.append((self.href,' '.join(' '.join(self.label).split())));self.href=None


def catalog():
    records={};pages=[]
    for page in range(1,24):
        query=urllib.parse.urlencode(dict(f='pack_grouping:"40584_Ukulele"',g=1,page=page,s='Date added (newest first)'))
        url='https://freesound.org/search/?'+query;path=DATA/'catalog'/f'page-{page}.html'
        if path.exists():raw=path.read_bytes()
        else:
            raw,_=fetch(url,2000000);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        parser=Links();parser.feed(raw.decode('utf-8'))
        for href,label in parser.links:
            match=re.fullmatch(r'/people/Sadiquecat/sounds/(\d+)/',href)
            if match and label:
                sound_id=match.group(1)
                if sound_id not in records or len(label)>len(records[sound_id]['title']):
                    records[sound_id]=dict(id=int(sound_id),title=label,url='https://freesound.org'+href)
        pages.append(dict(url=url,sha256=sha256(raw).hexdigest()))
        print(f'Catalogue page {page}: {len(records)} unique sound IDs',flush=True)
    if len(records)!=336:raise ValueError('Catalogue changed or incomplete; inspect before defining a split')
    rows=sorted(records.values(),key=lambda r:r['id'])
    write_json(OUTPUT/'freesound-catalog.json',dict(pack=40584,records=rows,pages=pages,audioDecoded=False,
        qualification='336 files are not 336 independent performances. Pair microphone views before splitting. Individual license and original bytes still require verification.'))


def probe():
    url='https://freesound.org/people/Sadiquecat/sounds/726658/'
    raw,final=fetch(url,2000000);path=DATA/'726658.html';path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    parser=Links();parser.feed(raw.decode('utf-8'))
    links=[dict(url=urllib.parse.urljoin(final,href),label=label) for href,label in parser.links if 'download' in href.lower() or 'creativecommons.org' in href]
    write_json(OUTPUT/'access-probe.json',dict(url=url,sha256=sha256(raw).hexdigest(),links=links,audioDecoded=False))
    print(json.dumps(links,indent=2))


def classify(title):
    match=re.search(r'\bOS_\s+([GCEA]) Fret (\d+)\b',title)
    old=bool(re.search(r'\bOld\b',title));microphone='NT5' if 'NT5' in title else 'ZoomH5XY' if 'ZoomH5XY' in title else 'unknown'
    result=dict(stringSet='old-stock' if old else 'new-M600-unconfirmed',microphone=microphone)
    if match:
        string,fret=match.group(1),int(match.group(2))
        result.update(kind='single-note',string=string,fret=fret,midi={'G':67,'C':60,'E':64,'A':69}[string]+fret,
            nativeSupported=fret<=12,group=f'{"old" if old else "new"}-{string}-{fret}')
    elif 'Chord' in title:
        # Deliberately conservative: all strums from one string set stay together
        # until performance/take correspondences have been manually checked.
        result.update(kind='chord-strum',group='old-all-strums' if old else 'new-all-strums')
    else:result.update(kind='other',group=None)
    return result


def metadata():
    catalog=json.loads((OUTPUT/'freesound-catalog.json').read_text());records=catalog['records']
    def one(record):
        path=DATA/'metadata'/f'{record["id"]}.html'
        if path.exists():raw=path.read_bytes()
        else:
            raw,_=fetch(record['url'],2000000);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        parser=Links();parser.feed(raw.decode('utf-8'))
        title=parser.meta.get('twitter:title',record['title'])
        licenses=[href for href,label in parser.links if 'creativecommons.org/' in href]
        downloads=[urllib.parse.urljoin(record['url'],href) for href,label in parser.links if re.search(r'/sounds/\d+/download/',href)]
        if not title or not downloads:raise ValueError('Missing source metadata for '+str(record['id']))
        return dict(record,title=title,description=parser.meta.get('twitter:description',''),
            licenseUrls=sorted(set(licenses)),cc0=any('/publicdomain/zero/1.0' in href for href in licenses),
            originalDownloadUrls=sorted(set(downloads)),metadataSha256=sha256(raw).hexdigest(),classification=classify(title))
    rows=[]
    with ThreadPoolExecutor(max_workers=2) as executor:
        for row in executor.map(one,records):
            rows.append(row)
            if len(rows)%24==0:print(f'Verified metadata {len(rows)}/{len(records)}',flush=True)
    counts=Counter(r['classification']['kind'] for r in rows)
    supported=[r for r in rows if r['classification'].get('nativeSupported')]
    summary=dict(files=len(rows),cc0Files=sum(r['cc0'] for r in rows),kinds=dict(counts),
        supportedSingleNoteFiles=len(supported),supportedNoteGroups=len({r['classification']['group'] for r in supported}),
        groupPolicy='Group every take and microphone of a string-set/string/fret together. All chords/strums reserved until correspondence audit. Labels remain metadata-derived, not acoustic verification.')
    write_json(OUTPUT/'freesound-metadata.json',dict(summary=summary,records=rows,audioDecoded=False,
        catalogSha256=sha256((OUTPUT/'freesound-catalog.json').read_bytes()).hexdigest()))
    print(json.dumps(summary,indent=2))


def zip_inventory(archive,known_ids):
    entries=archive.infolist()
    if len(entries)>1024 or sum(e.file_size for e in entries)>2000000000:raise ValueError('Import archive budget exceeded')
    selected=[];seen=set()
    for entry in entries:
        parts=entry.filename.replace('\\','/').split('/')
        if entry.filename.startswith(('/','\\')) or any(p=='..' for p in parts) or (entry.external_attr>>16)&0o170000==0o120000:
            raise ValueError('Unsafe import member')
        if entry.is_dir():continue
        if entry.flag_bits&1 or entry.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):
            raise ValueError('Encrypted or unsupported compression member')
        if entry.file_size>192000000:raise ValueError('Import member budget exceeded')
        name=parts[-1];match=re.fullmatch(r'(\d+)__[^/]+\.(wav|flac)',name,re.IGNORECASE)
        if not match:
            if name.lower().endswith(('.wav','.flac')):raise ValueError('Unrecognized audio member')
            continue
        sound_id=int(match.group(1))
        if sound_id not in known_ids or sound_id in seen:raise ValueError('Unknown or duplicate sound ID')
        seen.add(sound_id);selected.append((entry,sound_id,match.group(2).lower()))
    if not selected:raise ValueError('No original sound files in archive')
    return selected


def copy_member(archive,entry,destination):
    digest=sha256();count=0;temporary=destination.with_suffix(destination.suffix+'.part')
    with archive.open(entry) as source,temporary.open('xb') as target:
        while True:
            chunk=source.read(65536)
            if not chunk:break
            count+=len(chunk)
            if count>entry.file_size or count>192000000:raise ValueError('Actual decompression byte budget exceeded')
            target.write(chunk);digest.update(chunk)
    if count!=entry.file_size:raise ValueError('Decompressed member length mismatch')
    # Reading to EOF above verifies the ZIP CRC before this staged file is named.
    os.link(temporary,destination);temporary.unlink()
    return count,digest.hexdigest()


def import_pack(path):
    if path.stat().st_size>1200000000:raise ValueError('Import compressed-byte budget exceeded')
    metadata=json.loads((OUTPUT/'freesound-metadata.json').read_text());lookup={r['id']:r for r in metadata['records']}
    manifest=OUTPUT/'freesound-originals.json'
    if manifest.exists():raise ValueError('Original import already frozen')
    rows=[];digest=sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda:source.read(65536),b''):digest.update(chunk)
    with zipfile.ZipFile(path) as archive:
        selected=zip_inventory(archive,set(lookup))
        if any(not lookup[sound_id]['cc0'] for _,sound_id,_ in selected):raise ValueError('Unverified CC0 license')
        for entry,sound_id,extension in selected:
            expected={urllib.parse.unquote(url.rsplit('/',1)[-1]) for url in lookup[sound_id]['originalDownloadUrls']}
            if entry.filename.replace('\\','/').split('/')[-1] not in expected:raise ValueError('Filename differs from published original')
        staging=DATA/'originals-import';staging.parent.mkdir(parents=True,exist_ok=True)
        staging.mkdir() # Exclusive claim, including against interrupted import attempts.
        try:
            for entry,sound_id,extension in selected:
                destination=staging/f'{sound_id}.{extension}';size,checksum=copy_member(archive,entry,destination)
                rows.append(dict(id=sound_id,path=str(destination.relative_to(DATA)),bytes=size,sha256=checksum))
            payload=dict(archiveSha256=digest.hexdigest(),files=rows,missingIds=sorted(set(lookup)-{r['id'] for r in rows}),
                metadataSha256=sha256((OUTPUT/'freesound-metadata.json').read_bytes()).hexdigest(),audioDecoded=False,
                qualification='User-supplied original archive; filenames checked against publisher links and local bytes pinned. No publisher content checksum available.')
            temporary=staging/'manifest.json.part';write_json(temporary,payload)
            manifest.parent.mkdir(parents=True,exist_ok=True)
            os.link(temporary,manifest) # Atomic, exclusive publication; cannot overwrite a manifest.
            temporary.unlink()
        except BaseException:
            write_json(staging/'FAILED.json',dict(status='not admitted; no completed import',filesStaged=len(rows)))
            raise
    print(manifest)


def reserve():
    """Reserve source groups before decoding; this is not a completed fit protocol."""
    path=OUTPUT/'reservations-v2.json'
    if path.exists():raise ValueError('Group reservations already frozen')
    metadata=json.loads((OUTPUT/'freesound-metadata.json').read_text());rows=[]
    for record in metadata['records']:
        c=record['classification'];role='excluded-unsupported-or-unclassified'
        if record['cc0']:
            if c['kind']=='single-note' and c['nativeSupported']:
                if c['stringSet']=='old-stock':role='reserved-old-session-condition'
                elif 'M600' not in record['description']:role='pending-string-set-confirmation'
                elif c['fret'] in (0,4,8,12):role='transfer-audit-then-development'
                elif c['fret'] in (3,7,11):role='reserved-note-groups'
                else:role='development'
            elif c['kind']=='chord-strum':
                role='strum-reconstruction-calibration' if record['id'] in (726819,726820) else 'reserved-strum-recordings'
        group='new-open-C6-calibration' if record['id'] in (726819,726820) else c['group']
        rows.append(dict(id=record['id'],group=group,role=role,microphone=c['microphone']))
    grouped={}
    for row in rows:
        if row['group'] is not None:grouped.setdefault(row['group'],set()).add(row['role'])
    if any(len(roles)>1 for roles in grouped.values()):raise ValueError('A recording group spans multiple reserved roles')
    prior=OUTPUT/'reservations.json'
    value=dict(version=2,records=rows,roleCounts=dict(Counter(r['role'] for r in rows)),audioDecoded=False,
        supersedesSha256=sha256(prior.read_bytes()).hexdigest() if prior.exists() else None,
        amendment='Before audio access, give the two designated open-C6 calibration files their own conservative group; all other strums remain reserved. No role or source-byte changes.',
        metadataSha256=sha256((OUTPUT/'freesound-metadata.json').read_bytes()).hexdigest(),
        mahaloManifestSha256=sha256((OUTPUT/'mahalo-manifest.json').read_bytes()).hexdigest(),
        mahaloRole='Untouched final descriptive instrument transfer; no model selection on these recordings',
        primaryObservation='New M600 single-note recordings, NT5 left channel (12th fret). Finger/nail as jointly described by source; do not infer pure finger or pure nail.',
        microphonePolicy='Do not average NT5 channels. Group all views/takes conservatively; shared group does not assert simultaneous capture.',
        initialCandidates=['authored baseline','frozen FreePats source-1','frozen FreePats body-1'],
        nextGate='Original archive, bounded header inventory, frozen segmentation/quality/objective/render budgets and candidate hashes before any waveform decoding.',
        strumScope='Open C6 calibration recording reconstructs known open strings G4/C4/E4/A4. Supplied timing is conditional synthesis, not player-timing prediction. Other complete recordings remain reserved.',
        limitations=['No physical dimensions measured','Old/new strings confounded with recording session','336 files are not 336 independent takes','Prior FreePats notes are all previously examined'])
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps(value['roleCounts'],indent=2))


def mahalo():
    repo='NeoSoundFonts/SimonePiervergili-Ukulele';manifest=OUTPUT/'mahalo-manifest.json'
    if manifest.exists():raise ValueError('Archive already acquired; preserve its pinned identity')
    raw,_=fetch('https://api.github.com/repos/'+repo+'/commits/main',2000000);commit=json.loads(raw)['sha']
    if not re.fullmatch('[0-9a-f]{40}',commit):raise ValueError('Invalid commit ID')
    url=f'https://codeload.github.com/{repo}/zip/{commit}';raw,_=fetch(url,32000000);rows=[];sfz=None
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries=archive.infolist()
        if len(entries)>40 or sum(e.file_size for e in entries)>64000000:raise ValueError('Archive budget exceeded')
        for entry in entries:
            if entry.is_dir():continue
            parts=Path(entry.filename).parts[1:]
            if not 1<=len(parts)<=2 or any(p in ('.','..') or not re.fullmatch(r'[A-Za-z0-9 _.()-]+',p) for p in parts):raise ValueError('Unexpected archive path')
            if entry.file_size>8000000:raise ValueError('Archive member budget exceeded')
            content=archive.read(entry);path=DATA/'mahalo'/Path(*parts)
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
            rows.append(dict(path='/'.join(parts),bytes=len(content),sha256=sha256(content).hexdigest()))
            if path.suffix=='.sfz':sfz=content.decode('utf-8-sig')
    if sfz is None:raise ValueError('Missing sample mapping')
    write_json(manifest,dict(repository='https://github.com/'+repo,commit=commit,archiveUrl=url,
        archiveSha256=sha256(raw).hexdigest(),files=rows,
        mappedPitches=[int(p) for p in re.findall(r'pitch_keycenter=(\d+)',sfz)],audioDecoded=False,
        license='CC0-1.0 per repository; archived LICENSE retained',
        unknowns=['exact instrument size/model variant','physical dimensions','string/fret assignment','phone processing'],
        capture='Mono Samsung Galaxy A52 in a living room, per SFZ metadata. Do not apply SFZ envelope/tuning as raw recording evidence.'))
    print(manifest)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('catalog','probe','mahalo','metadata','import','reserve'))
    parser.add_argument('--archive',type=Path)
    args=parser.parse_args(arguments);action=args.action
    if action=='catalog':catalog()
    elif action=='probe':probe()
    elif action=='mahalo':mahalo()
    elif action=='metadata':metadata()
    elif action=='reserve':reserve()
    elif args.archive is None:parser.error('import requires --archive')
    else:import_pack(args.archive)


if __name__=='__main__':main()
