"""Metadata-only catalogs for the multi-family scratch/extended trials."""
import argparse,json
from pathlib import Path
from scripts.guitar_reference_sources import fetch_bytes,save_new,write
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'.env/data/physics-batch-v1'
REPOS={'rusty':('sfzinstruments/karoryfer.big-rusty-drums','f07ce00df34a46b6b08375be56fe116cf15782bc'),'fashionbass':('sfzinstruments/karoryfer.fashionbass','master'),'growlybass':('sfzinstruments/karoryfer.growlybass','master'),'drums':('sfzinstruments/virtuosity_drums','9f04cf9a734527edfbb0a4eee1f674e45bbf71bc')}

def catalog():
    from hashlib import sha256
    for name,(repo,ref) in REPOS.items():
        target=DATA/name
        if (target/'catalog.json').exists():print(name,'already cataloged');continue
        commit=ref if len(ref)==40 else json.loads(fetch_bytes(f'https://api.github.com/repos/{repo}/commits/{ref}',1000000))['sha']
        tree=json.loads(fetch_bytes(f'https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1',8000000))
        if tree.get('truncated'):raise ValueError('Incomplete metadata tree')
        entries=[dict(path=e['path'],bytes=e.get('size'),git_blob=e['sha']) for e in tree['tree'] if e['type']=='blob']
        metadata=[]
        for e in entries:
            p=Path(e['path'])
            if p.name.lower().startswith(('license','readme')) or p.suffix.lower() in ('.sfz','.sfh'):
                if e['bytes']>1000000:continue
                raw=fetch_bytes(f'https://raw.githubusercontent.com/{repo}/{commit}/'+quote(e['path']),1000000)
                save_new(target/'metadata'/e['path'],raw);metadata.append(dict(e,sha256=sha256(raw).hexdigest()))
        write(target/'catalog.json',dict(repository=repo,commit=commit,files=entries,metadata=metadata,audio_opened=False))
        print(name,commit,len(entries),'files',flush=True)

def main(argv):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('catalog',));p.parse_args(argv);catalog()
if __name__=='__main__':
    import sys
    main(sys.argv[1:])
