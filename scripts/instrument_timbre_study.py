"""Shared report-only diagnostics for explicitly onset-aligned instrument clips."""
import argparse
from pathlib import Path
import json
import wave
import numpy as np
from pyiv import get_injector
from submediant.instrument_timbre import InstrumentTimbreAnalyzer,TimbreAnalysisConfig


def service():return get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer)


def read_clip(path):
    # Header bounds precede decoding; conversion/channel/onset selection is explicit.
    with wave.open(str(path),'rb') as source:
        if source.getframerate()!=24000 or source.getnchannels()!=1 or source.getsampwidth()!=2 or not 0<source.getnframes()<=240000:
            raise ValueError('Expected <=10 second 24 kHz mono PCM16 onset-aligned WAV')
        frames=source.getnframes();raw=source.readframes(frames)
        if len(raw)!=frames*2:raise ValueError('Truncated WAV')
    return np.frombuffer(raw,dtype='<i2').astype(float)/32768


def write_new(path,report):
    path.parent.mkdir(parents=True,exist_ok=True)
    encoded=json.dumps(report,indent=2,allow_nan=False)+'\n'
    with path.open('x') as stream:stream.write(encoded)


def audit_ukulele(output=None):
    """Revisit only already-opened accepted notes; leave frozen evidence intact."""
    from scripts.ukulele_transfer_audit import verify,STUDY,decode,checksum
    from scripts.ukulele_fit_study import services,profile_from_dict
    output=output or STUDY/'timbre-sidecar-v2.json'
    if output.exists():raise ValueError('Diagnostic sidecar exists; preserve prior evidence')
    protocol=verify();result_path=STUDY/'results.json';results=json.loads(result_path.read_text())
    if results['protocolSha256']!=checksum(STUDY/'protocol.json'):raise ValueError('Audit result protocol mismatch')
    analyzer=service();renderer,_=services();rows=[]
    slots={s['id']:s for s in protocol['slots']}
    for row in results['rows']:
        if row['id'] not in slots:raise ValueError('Unexpected audit slot')
        if row['status']!='ok':
            rows.append(dict(id=row['id'],status='unavailable',reason='original audit reference failed'));continue
        samples=decode(row['id'],15);start=row['onsetFrame'];reference=samples[start:start+21600,0]
        c=slots[row['id']]['classification'];candidates={}
        for key,data in protocol['candidates'].items():
            predicted=renderer.render(profile_from_dict(data),c['midi'],row['f0'],
                voice={'G':'string-1','C':'string-2','E':'string-3','A':'string-4'}[c['string']])
            candidates[key]=analyzer.compare(reference,predicted,sample_rate=24000,fundamental_hz=row['f0'],
                partial_ratios=tuple(range(1,13)),anchor_source='original audit measured f0/onset; declared harmonic hypothesis')
        rows.append(dict(id=row['id'],status='ok',pitch=c['midi'],candidates=candidates))
    write_new(output,dict(qualification='Post-hoc diagnostic sidecar on previously opened development material; not part of the frozen audit, no fitting or reselection.',
        originalResultsSha256=checksum(result_path),originalProtocolSha256=checksum(STUDY/'protocol.json'),
        diagnosticCodeSha256=checksum(Path(__file__).resolve().parents[1]/'src/submediant/instrument_timbre.py'),rows=rows))
    print(output)


def main(arguments):
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='action',required=True)
    compare=commands.add_parser('compare')
    compare.add_argument('reference',type=Path);compare.add_argument('predicted',type=Path)
    compare.add_argument('--output',type=Path,required=True);compare.add_argument('--f0',type=float)
    compare.add_argument('--partials',type=float,nargs='+',default=[])
    compare.add_argument('--anchor-source',default='caller supplied CLI anchor and ratios')
    audit=commands.add_parser('audit-ukulele');audit.add_argument('--output',type=Path)
    mallets=commands.add_parser('audit-mallets');mallets.add_argument('--output',type=Path)
    args=parser.parse_args(arguments)
    if args.action=='audit-mallets':
        from scripts.mallet_timbre_backfill import run
        run(args.output);return
    if args.action=='audit-ukulele':audit_ukulele(args.output);return
    if args.output.exists():raise ValueError('Output exists; preserve prior evidence')
    analyzer=service();report=analyzer.compare(read_clip(args.reference),read_clip(args.predicted),sample_rate=24000,
        fundamental_hz=args.f0,partial_ratios=args.partials,anchor_source=args.anchor_source)
    report['files']=dict(reference=str(args.reference.resolve()),predicted=str(args.predicted.resolve()))
    write_new(args.output,report);print(args.output)
