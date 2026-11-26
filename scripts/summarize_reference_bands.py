"""Print compact evidence from a completed reference-band diagnostic."""
import argparse,json
from pathlib import Path

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);args=p.parse_args(argv)
    report=json.loads((args.directory/'report.json').read_text())
    for track in report['tracks']:
        print('\n'+track['family'])
        result=track['results'];schema=result['selected']['static']['schema'];edges=schema['frequencyEdgesHz']
        for i,(lo,hi) in enumerate(zip(edges,edges[1:])):
            old=result['original']['framewise']['bands'][i];new=result['selected']['framewise']['bands'][i]
            print(f'{i}: {lo:.1f}–{hi:.1f} Hz ref {100*new["referenceShare"]:.1f}% model {100*new["modelShare"]:.1f}% error {100*new["errorShare"]:.1f}% NRMSE {old["normalizedErrorPercent"]} -> {new["normalizedErrorPercent"]} missing/excess {new["missingOverFullReference"]:.5f}/{new["excessOverFullReference"]:.5f}')
if __name__=='__main__':main()
