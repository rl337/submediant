"""Measure eleven spectral-energy shares over time; no recording-specific dependency."""
from pathlib import Path
from dataclasses import replace
import argparse,json
from pyiv import get_injector
from submediant.spectral_energy import BandAnalysisConfig,BandEnergyAnalyzer


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('audio',type=Path,nargs='+');p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--start',type=float,default=0);p.add_argument('--duration',type=float);p.add_argument('--display-hop',type=float,default=.1);p.add_argument('--quiet-dbfs',type=float,default=-70)
    args=p.parse_args()
    class Config(BandAnalysisConfig):
        def get_options(self):return replace(super().get_options(),quiet_dbfs=args.quiet_dbfs)
    analyzer=get_injector(Config()).inject(BandEnergyAnalyzer);reports=[]
    for path in args.audio:reports.append(analyzer.analyze_wav(path,start_seconds=args.start,duration_seconds=args.duration).report(args.display_hop))
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for i,report in enumerate(reports):
        destination=args.output_dir/f'{i+1}-{args.audio[i].stem}.bands.json';destination.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(destination)

if __name__=='__main__':main()
