"""Optional raw CC0 reference preparation. Not needed to render or test synthesis."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sections', nargs='+', choices=['cymbals','toms','snare'])
    args = p.parse_args()
    m = json.loads((ROOT/'reference-files.json').read_text())
    base = f"https://raw.githubusercontent.com/{m['repository']}/{m['commit']}/"
    def section(path):
        if path.startswith(('validated_cymbals/','cymbal_refs/')): return 'cymbals'
        if path.startswith('velocity_tom/'): return 'toms'
        return 'snare'

    def fetch(entry):
        src, dst, sha, codec = entry
        out = ROOT/dst
        out.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(base+quote(src,safe='/'),timeout=40) as response:
            data = response.read()
        verify = hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
        if verify != sha:
            raise ValueError(f'Git blob mismatch for {src}')
        if codec == 'flac':
            out.write_bytes(data)
        else:
            with tempfile.NamedTemporaryFile(suffix='.flac') as f:
                f.write(data)
                f.flush()
                subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',f.name,'-map_metadata','-1','-c:a','pcm_s24le',str(out)],check=True)
        return dst

    selected = [e for e in m['files'] if section(e[1]) in args.sections]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for dst in pool.map(fetch,selected):
            print(dst,flush=True)
    print(f"Prepared {len(selected)} pinned reference files.")

if __name__ == '__main__':
    main()
