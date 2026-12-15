"""Packaged DI-backed reference comparison command."""
from pathlib import Path
import json
import os
import tempfile
from pyiv.command import CLICommand


def publish_report(output, report):
    """Publish complete JSON exclusively; failure never exposes a partial report.

    Serialize before reserving a temporary file beside the destination. Linking
    the closed file is the commit point and never replaces an existing path.
    Only this invocation's temporary file is cleaned up.
    """
    encoded=json.dumps(report,indent=2,allow_nan=False)+'\n'
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    descriptor,name=tempfile.mkstemp(prefix='.luthier-comparison-',suffix='.pending',dir=output.parent)
    pending=Path(name)
    owner=os.fstat(descriptor)
    try:
        with os.fdopen(descriptor,'w') as stream:stream.write(encoded)
        current=pending.lstat()
        if (current.st_dev,current.st_ino)!=(owner.st_dev,owner.st_ino):
            raise ValueError('Pending report ownership changed')
        os.link(pending,output)
    finally:
        try:
            current=pending.lstat()
            if (current.st_dev,current.st_ino)==(owner.st_dev,owner.st_ino):pending.unlink()
        except FileNotFoundError:pass


class CompareCommand(CLICommand):
    """Compare prepared mono PCM16 24 kHz WAVs using an injected service.

    Use ``luthier compare REFERENCE CANDIDATE... --output REPORT.json --performance
    matched``. Clips must share support and contain at most ten seconds by default.
    The output is exclusive-create JSON; existing reports are never overwritten.
    No fitting, alignment, gain matching or corpus lookup occurs. The preparation
    label is caller supplied; it does not verify reference-derived controls.

    Examples:
        >>> CompareCommand.get_name()
        'compare'
    """
    migration_status='native'
    @classmethod
    def get_name(cls): return 'compare'
    @classmethod
    def get_description(cls): return 'Compare prepared clips with reference-energy percentile bands'
    @classmethod
    def add_args(cls, parser):
        parser.epilog='Prepare aligned mono PCM16 24 kHz WAVs (default maximum: 10 seconds). No automatic alignment, gain matching or fitting is performed. Example: luthier compare reference.wav candidate.wav --output report.json --performance matched'
        parser.add_argument('reference',type=Path,help='Prepared reference WAV; defines the energy-percentile bands')
        parser.add_argument('candidates',type=Path,nargs='+',help='Prepared candidate WAVs with the same temporal support')
        parser.add_argument('--output',type=Path,required=True,help='New JSON report path; existing files are never overwritten')
        parser.add_argument('--performance',required=True,choices=('matched','flat-counterfactual','percussive-decay','unmatched-diagnostic'),help='Declare how expression was prepared; this label does not verify matching')
        parser.add_argument('--legacy-absolute',action='store_true',help='Also include historical absolute-band diagnostics')
    def run(self):
        from submediant.luthier_comparison import ComparisonRequest, LuthierComparison
        a=self.args
        if a.output.exists(): raise ValueError('Output exists; preserve prior evidence')
        service=self.injector.inject(LuthierComparison)
        report=service.run(ComparisonRequest(a.reference,tuple(a.candidates),a.performance,a.legacy_absolute))
        publish_report(a.output,report)
        print(a.output)
