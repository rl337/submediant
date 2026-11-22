"""Print per-case failures and error decomposition without rerunning evidence."""
import json
import argparse
from pathlib import Path


def main():
    import numpy as np
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',choices=('v1','v2'),default='v2')
    args=parser.parse_args()
    path = Path(__file__).resolve().parents[1]/f'build/fitted-mallet-bridge-{args.version}/report.json'
    report = json.loads(path.read_text())
    with np.load(path.parent/'oracle.npz',allow_pickle=False) as oracle:
        for row in report['rows']:
            if not row['passed']:
                values=oracle[f"{row['kind']}_{row['pitch']}_{row['mallet']}"]*32767
                result={key:row[key] for key in ('kind','pitch','mallet','scope','failed_metrics','total_error','structural_error','integer_error')}
                result['independent_pcm_baselines']=dict(
                    truncation_relative_l2=float(np.linalg.norm(np.trunc(values)-values)/np.linalg.norm(values)),
                    nearest_integer_relative_l2=float(np.linalg.norm(np.rint(values)-values)/np.linalg.norm(values)))
                print(json.dumps(result,indent=2))


if __name__ == '__main__': main()
