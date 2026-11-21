from pathlib import Path
import argparse
import json,subprocess,concurrent.futures
sha='9f04cf9a734527edfbb0a4eee1f674e45bbf71bc'
parser = argparse.ArgumentParser(description="Historical tom-strike download helper; use fetch_references.py for the pinned fit.")
parser.add_argument("tree_json", type=Path, help=f"Git tree JSON for Virtuosity at {sha}")
tree = json.loads(parser.parse_args().tree_json.read_text())["tree"]
ps=[r['path'] for r in tree if r['path'].startswith(('Samples/mid/htom/','Samples/mid/ltom/')) and r['path'].endswith('.flac')]
def f(p):
 out=Path(p).name
 rr=subprocess.run(['curl','-fsSL','--retry','1','--max-time','22',f'https://raw.githubusercontent.com/sfzinstruments/virtuosity_drums/{sha}/{p}','-o',out])
 return rr.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex: print('ok',sum(x==0 for x in ex.map(f,ps)),len(ps))
