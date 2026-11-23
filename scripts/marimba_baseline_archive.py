"""Recover a historical research baseline from Git, never from runtime defaults."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build/marimba-damping-v1/baseline-profile.json'
BLOB='f053372b7c806e6064cf00bbb72f3a025e0f22dc'
SHA256='36582c5d0351665b6d09e820f2b518681d3bccd88af39ccf1557e9df6b2feb97'


def prepare():
    raw=subprocess.run(['git','cat-file','blob',BLOB],cwd=ROOT,check=True,capture_output=True).stdout
    if sha256(raw).hexdigest()!=SHA256:raise ValueError('Historical baseline digest mismatch')
    BASE.parent.mkdir(parents=True,exist_ok=True)
    if BASE.exists():
        if BASE.read_bytes()!=raw:raise ValueError('Existing baseline differs; preserve and inspect it')
    else:
        with BASE.open('xb') as out:out.write(raw)
    print(BASE)


def load_archived_baseline():
    if not BASE.exists():raise ValueError('Research baseline missing; run python3 scripts/marimba_baseline_archive.py prepare')
    raw=BASE.read_bytes()
    if sha256(raw).hexdigest()!=SHA256:raise ValueError('Historical baseline changed')
    from submediant.marimba_profile import NativeMarimbaProfile,MarimbaHitPin
    from submediant.sonic_model import SonicModel
    data=json.loads(raw)
    return NativeMarimbaProfile(data['id'],SonicModel.parse(json.dumps(data['model'])),
        tuple(MarimbaHitPin(**p) for p in data['pins']),data['numpyVersion'],data['scipyVersion'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare',))
    parser.parse_args();prepare()
