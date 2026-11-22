"""Preserve the exact bridge implementation associated with a measured report."""
from hashlib import sha256
import json
import argparse
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',choices=('v1','v2'),default='v2')
    args=parser.parse_args()
    run = root/f'build/fitted-mallet-bridge-{args.version}'
    report = json.loads((run/'report.json').read_text())
    for name, digest in report['source_sha256'].items():
        payload = (root/name).read_bytes()
        if sha256(payload).hexdigest()!=digest:
            raise ValueError(f'Bridge source already changed: {name}')
        destination = run/'frozen-source'/name
        destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.exists():
            if destination.read_bytes()!=payload: raise ValueError(f'Archive differs: {name}')
        else: destination.write_bytes(payload)
    print(f'Archived {len(report["source_sha256"])} bridge source files')


if __name__=='__main__': main()
