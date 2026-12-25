"""Single-instrument REF14 report from the private calibration and recaptures."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ReferenceHoldoutCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'reference-holdout'

    @classmethod
    def get_description(cls):
        return 'Score a frozen private reference against held-out controls'

    @staticmethod
    def default_config():
        from submediant.luthier_holdout_config import HoldoutConfig
        return HoldoutConfig()

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--instrument', choices=('piano','pluck','bow','surface'), required=True)
        parser.add_argument('--archive', type=Path, required=True, help='Private R01 ZIP')
        parser.add_argument('--captures', type=Path, required=True, help='Paired REF14 capture root')
        parser.add_argument('--baseline', type=Path, help='Compare against saved dry report')
        parser.add_argument('--samples', type=Path, help='New private directory for prepared WAV pairs')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_holdout_study import HoldoutMeasurement
        from submediant.luthier_holdout_study import normalized
        args = self.args
        if args.samples is not None and args.baseline is None:
            raise ValueError('--samples requires a paired comparison')
        measurement = self.injector.inject(HoldoutMeasurement)
        report, samples, profile = measurement.measure(args.instrument, args.archive, args.captures)
        if args.baseline is not None:
            from submediant.luthier_holdout_trial import HoldoutTrial
            trial = self.injector.inject(HoldoutTrial)
            report, outputs = trial.compare(args.baseline.read_bytes(), report, samples, profile)
            if args.samples is not None:
                args.samples.mkdir(mode=0o700, parents=True, exist_ok=False)
                for row, sample, corrected in zip(report['cases'],samples,outputs,strict=True):
                    stem = Path(row['event']['filename']).stem
                    for label, data in [('target',sample.target),('dry',normalized(sample.dry)),
                                        ('corrected',corrected)]:
                        with (args.samples / f'{stem}-{label}.wav').open('xb') as stream:
                            stream.write(data)
        publish_report(args.output, report)
        print(args.output)
