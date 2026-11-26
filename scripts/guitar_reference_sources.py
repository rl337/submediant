"""Pinned metadata-first acquisition of public hollow-body guitar references."""
import argparse
from pathlib import Path
import json
from hashlib import sha256
import urllib.request
import urllib.parse

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'.env/data/cedar-guitar-v1'
REPOS={'black-green':('sfzinstruments/karoryfer.black-and-green-guitars','main'),
       'shiny':('sfzinstruments/karoryfer.shinyguitar','master'),
       'fsbs-direct':('freepats/electric-guitar-FSBS-direct','main'),
       'emily':('sfzinstruments/karoryfer.emilyguitar','master')}

def fetch_bytes(url,limit):
    request=urllib.request.Request(url,headers={'User-Agent':'Submediant-instrument-research/1'})
    with urllib.request.urlopen(request,timeout=45) as response:raw=response.read(limit+1)
    if len(raw)>limit:raise ValueError('Download exceeds byte budget')
    return raw

def save_new(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=raw:raise ValueError('Existing source differs: '+str(path))
    else:
        with path.open('xb') as stream:stream.write(raw)

def write(path,value):save_new(path,(json.dumps(value,indent=2,allow_nan=False)+'\n').encode())

def catalog():
    for name,(repo,branch) in REPOS.items():
        out=DATA/name
        if (out/'catalog.json').exists():continue
        commit=json.loads(fetch_bytes(f'https://api.github.com/repos/{repo}/commits/{branch}',1000000))['sha']
        tree=json.loads(fetch_bytes(f'https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1',3000000))
        if tree.get('truncated'):raise ValueError('Incomplete repository inventory')
        files=[dict(path=e['path'],bytes=e.get('size'),git_blob=e['sha']) for e in tree['tree'] if e['type']=='blob']
        metadata=[]
        for entry in files:
            p=Path(entry['path'])
            if p.name.lower() in ('readme.txt','license','license.txt') or p.suffix.lower() in ('.sfz','.sfh'):
                if not entry['bytes'] or entry['bytes']>500000:raise ValueError('Metadata size bound')
                url=f'https://raw.githubusercontent.com/{repo}/{commit}/'+urllib.parse.quote(entry['path'])
                raw=fetch_bytes(url,500000);save_new(out/'metadata'/entry['path'],raw)
                metadata.append(dict(entry,sha256=sha256(raw).hexdigest()))
        write(out/'catalog.json',dict(repository=repo,commit=commit,files=files,metadata=metadata,audio_decoded=False))
        print(name,commit,'files',len(files),'metadata',len(metadata),flush=True)

def inspect(name):
    data=json.loads((DATA/name/'catalog.json').read_text())
    print(json.dumps(dict(repository=data['repository'],commit=data['commit'],metadata=data['metadata']),indent=2))
    audio=[e for e in data['files'] if Path(e['path']).suffix.lower() in ('.wav','.flac')]
    print('Audio inventory',len(audio))
    for e in audio[:45]:print(e['path'],e['bytes'])


def main(argv):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('catalog');p=sub.add_parser('inspect');p.add_argument('source',choices=REPOS)
    args=parser.parse_args(argv)
    if args.action=='catalog':catalog()
    else:inspect(args.source)

if __name__=='__main__':
    import sys
    main(sys.argv[1:])
