#!/usr/bin/env python3
"""Compare full-minute batch/spool signals and measure separate process peaks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import subprocess
import sys
import time
import numpy as np

ROOT=Path(__file__).resolve().parents[1]


def worker(name,mode,output,short=False):
    from submediant.equipment_studio import EquipmentStudio
    from submediant.equipment_model import EquipmentStudioDefinition
    from submediant.performance_model import MusicalSong,PerformanceBinding
    start=time.monotonic()
    session=EquipmentStudio(EquipmentStudioDefinition.load(ROOT/f'studios/{name}-room.equipment.json')).session(
        MusicalSong.load(ROOT/('tests/fixtures/guitar-techniques.song.json' if short else 'examples/performance/slide-study.song.json')),
        PerformanceBinding.load(ROOT/f'examples/performance/{name}.binding.json'))
    result=session.render() if mode=='batch' else session.export(output/f'{name}-spool.wav')
    with result:
        hashes={};files={};comparisons=[]
        previous=json.loads((output/f'{name}-batch.json').read_text()) if mode=='spool' else None
        for ref,signal in result.signals.items():
            digest=sha256()
            for offset in range(0,len(signal),65536): digest.update(signal[offset:offset+65536].tobytes())
            key='/'.join((*ref.path,ref.port));hashes[key]=digest.hexdigest()
            if mode=='batch':
                filename=f'{name}-oracle-{len(files):03d}.npy';np.save(output/filename,signal,allow_pickle=False);files[key]=filename
            else:
                oracle=np.load(output/previous['signalFiles'][key],mmap_mode='r');maximum=0.;index=0
                for offset in range(0,len(signal),65536):
                    actual=signal[offset:offset+65536];expected=oracle[offset:offset+65536];error=np.abs(actual-expected)
                    local=int(np.argmax(error))
                    if error[local]>maximum: maximum=float(error[local]);index=offset+local
                    np.testing.assert_allclose(actual,expected,atol=2e-12,rtol=0,err_msg=key)
                comparisons.append(dict(signal=key,maxAbsoluteError=maximum,sample=index,exact=hashes[key]==previous['signals'][key]))
                del oracle
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # Darwin reports bytes; Linux reports KiB.
        if sys.platform!='darwin': peak*=1024
        report=dict(studio=name,mode=mode,wav=result.wav_sha256,render=result.render_id,
                    frames=result.frames,signals=hashes,signalFiles=files,comparisons=comparisons,seconds=time.monotonic()-start,peakBytes=peak)
        if mode=='spool': report['residentSamples']=result.signals.resident_samples
    (output/f'{name}-{mode}.json').write_text(json.dumps(report,indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/spool-verification')
    parser.add_argument('--short',action='store_true',help='Use the short technique fixture for a same-settings duration comparison')
    parser.add_argument('--worker',nargs=2,metavar=('STUDIO','MODE'),help=argparse.SUPPRESS)
    args=parser.parse_args();output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True)
    if args.worker:
        name,mode=args.worker
        if name not in ('cedar','neon') or mode not in ('batch','spool'): parser.error('Invalid worker')
        worker(name,mode,output,args.short);return
    report={}
    for name in ('cedar','neon'):
        for mode in ('batch','spool'):
            subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',name,mode,'--output-dir',str(output),*(['--short'] if args.short else [])],check=True,cwd=ROOT)
        batch=json.loads((output/f'{name}-batch.json').read_text())
        spool=json.loads((output/f'{name}-spool.json').read_text())
        assert all(batch[key]==spool[key] for key in ('wav','render','frames')),'Batch/spool mismatch'
        assert spool['residentSamples']<=30_000_000
        report[name]=dict(wavSha256=spool['wav'],samples=spool['frames'],signalCount=len(spool['signals']),
                         allSignalsSampleExact=all(c['exact'] for c in spool['comparisons']),maxAbsoluteError=max(c['maxAbsoluteError'] for c in spool['comparisons']),batchPeakBytes=batch['peakBytes'],spoolPeakBytes=spool['peakBytes'],
                         retainedSamples=spool['residentSamples'])
        print(f"{name}: {len(spool['signals'])} signals within 2e-12, WAV exact; batch {batch['peakBytes']/1024**2:.1f} MiB, spool {spool['peakBytes']/1024**2:.1f} MiB")
    (output/'memory-verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(output/'memory-verification.json')


if __name__=='__main__': main()
