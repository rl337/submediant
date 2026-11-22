"""One direct command for the instrument experiments and their artifacts.

python3 scripts/instrument_study.py summary build/mallet-transfer-v2
python3 scripts/instrument_study.py report build/mallet-transfer-v2
python3 scripts/instrument_study.py check --pattern 'test_mallet*.py'

Numerical commands reuse the checkout's venv, or its main checkout's venv for a
Git worktree. No shell, subshell, inline program or automatic installation is used.
"""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]


def project_interpreter():
    candidates=[ROOT/'.venv/bin/python']
    git_file=ROOT/'.git'
    if git_file.is_file():
        text=git_file.read_text().strip()
        if text.startswith('gitdir: '):
            git_dir=(ROOT/text[8:]).resolve()
            common_file=git_dir/'commondir'
            if common_file.is_file():
                common=(git_dir/common_file.read_text().strip()).resolve()
                candidates.append(common.parent/'.venv/bin/python')
    return next((path for path in candidates if path.is_file() and os.access(path,os.X_OK)),None)


def bootstrap(numerical):
    if numerical:
        selected=project_interpreter()
        if selected is not None and Path(sys.executable).absolute()!=selected.absolute():
            os.execv(str(selected),[str(selected),str(Path(__file__).resolve()),*sys.argv[1:]])
    # Keep the local project first; optional research wheels live only in build/.
    for path in (ROOT,ROOT/'build/research-deps',ROOT/'src'):
        sys.path.insert(0,str(path))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    for name in ('fit','evaluate'):
        command=commands.add_parser(name)
        command.add_argument('--output-dir',type=Path)
        command.add_argument('--data-dir',type=Path)
    for name in ('archive','summary','report'):
        commands.add_parser(name).add_argument('run',type=Path)
    compare=commands.add_parser('compare-freezes')
    compare.add_argument('first',type=Path);compare.add_argument('second',type=Path)
    check=commands.add_parser('check');check.add_argument('--pattern',default='test_*.py')
    probe=commands.add_parser('probe');probe.add_argument('kind',choices=('identifiability','relative-bands'))
    vm=commands.add_parser('vm');vm.add_argument('action',choices=('demo','benchmark','legacy-check'))
    cabin=commands.add_parser('log-cabin');cabin.add_argument('action',choices=('fetch-source','inspect-source','render','check'))
    bridge=commands.add_parser('bridge');bridge.add_argument('action',choices=('compare','check'))
    equipment=commands.add_parser('equipment');equipment.add_argument('action',choices=('package','score','render','check','video'))
    equipment.add_argument('--ffmpeg',type=Path)
    native=commands.add_parser('marimba-equipment');native.add_argument('action',choices=('package','prepare','check','video','duet-video'))
    native.add_argument('--ffmpeg',type=Path)
    marimba=commands.add_parser('marimba');marimba.add_argument('action',choices=('fetch','develop','fit','evaluate','audition'))
    geometry=commands.add_parser('marimba-geometry');geometry.add_argument('action',choices=('inspect','fit','audition'))
    auto=commands.add_parser('auto-modeler');auto.add_argument('arguments',nargs=argparse.REMAINDER)
    validation=commands.add_parser('marimba-validation');validation.add_argument('action',choices=('fetch-score','fit','evaluate','resonances','arrange','render'))
    args=parser.parse_args()
    numerical=args.command in ('fit','evaluate','check','probe','vm','log-cabin','bridge','equipment','marimba','marimba-geometry','auto-modeler','marimba-validation','marimba-equipment')
    bootstrap(numerical)
    if args.command=='marimba-equipment':
        from scripts.marimba_equipment_study import run
        run(args.action,ffmpeg=args.ffmpeg);return
    if args.command=='marimba-validation':
        from scripts.marimba_validation_study import main as validation_main
        validation_main([args.action]);return
    if args.command=='auto-modeler':
        from scripts.auto_modeler import main as auto_main
        auto_main(args.arguments);return
    if args.command in ('fit','evaluate'):
        from scripts.mallet_transfer_experiment import main as experiment
        forwarded=[args.command]
        if args.output_dir is not None:forwarded.extend(('--output-dir',str(args.output_dir)))
        if args.data_dir is not None:forwarded.extend(('--data-dir',str(args.data_dir)))
        experiment(forwarded)
    elif args.command in ('archive','summary','compare-freezes'):
        from scripts.mallet_experiment_artifacts import checked_run,archive,summary,compare_freezes
        if args.command=='compare-freezes':compare_freezes(checked_run(args.first),checked_run(args.second))
        elif args.command=='archive':archive(checked_run(args.run))
        else:summary(checked_run(args.run))
    elif args.command=='report':
        from scripts.report_mallet_transfer import generate
        generate(args.run)
    elif args.command=='check':
        import unittest
        sys.path.insert(0,str(ROOT/'tests'))
        suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern=args.pattern)
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful():raise SystemExit(1)
    elif args.command=='vm':
        from scripts.wiggle_modal_study import run
        run(args.action)
    elif args.command=='log-cabin':
        from scripts.log_cabin_study import run
        run(args.action)
    elif args.command=='bridge':
        from scripts.fitted_bridge_study import run
        run(args.action)
    elif args.command=='marimba-geometry':
        from scripts.marimba_geometry_study import run
        run(args.action)
    elif args.command=='marimba':
        from scripts.marimba_study import run
        run(args.action)
    elif args.command=='equipment':
        if args.action=='package':
            from scripts.package_xylophone_profile import package
            package()
        elif args.action=='score':
            from scripts.author_xylophone_trio import author
            author()
        else:
            from scripts.xylophone_equipment_study import run
            run(args.action,ffmpeg=args.ffmpeg)
    else:
        if args.kind=='identifiability':
            from scripts.probe_bar_identifiability import run_probe
            name='bar-identifiability.json'
        else:
            from scripts.probe_pitch_relative_bands import run_probe
            name='pitch-relative-bands.json'
        output=ROOT/'build/physics-graph-learning';output.mkdir(parents=True,exist_ok=True)
        destination=output/name;destination.write_text(json.dumps(run_probe(),indent=2,allow_nan=False)+'\n')
        print(destination)


if __name__=='__main__':main()
