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
    if len(sys.argv)>1 and sys.argv[1]=='luthier':
        bootstrap(True)
        from scripts.luthier import main as run_luthier
        run_luthier(sys.argv[2:]);return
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
    uke=commands.add_parser('ukulele');uke.add_argument('action',choices=('validate','compile','audition'))
    uke_native=commands.add_parser('ukulele-native');uke_native.add_argument('action',choices=('prepare','check','video','proofs'))
    uke_native.add_argument('--ffmpeg',type=Path)
    uke_fit=commands.add_parser('ukulele-fit');uke_fit.add_argument('action',choices=('fetch','register','fit','evaluate','audition','report'))
    uke_sources=commands.add_parser('ukulele-sources');uke_sources.add_argument('arguments',nargs=argparse.REMAINDER)
    uke_transfer=commands.add_parser('ukulele-transfer');uke_transfer.add_argument('action',choices=('headers','register','evaluate'))
    uke_strum=commands.add_parser('ukulele-strum');uke_strum.add_argument('action',choices=('inspect','render','audition'))
    timbre=commands.add_parser('timbre');timbre.add_argument('arguments',nargs=argparse.REMAINDER)
    damping=commands.add_parser('marimba-damping');damping.add_argument('arguments',nargs=argparse.REMAINDER)
    marimba=commands.add_parser('marimba');marimba.add_argument('action',choices=('fetch','develop','fit','evaluate','audition'))
    geometry=commands.add_parser('marimba-geometry');geometry.add_argument('action',choices=('inspect','fit','audition'))
    auto=commands.add_parser('auto-modeler');auto.add_argument('arguments',nargs=argparse.REMAINDER)
    validation=commands.add_parser('marimba-validation');validation.add_argument('action',choices=('fetch-score','fit','evaluate','resonances','arrange','render'))
    unified=commands.add_parser('modeler');unified.add_argument('arguments',nargs=argparse.REMAINDER)
    cedar=commands.add_parser('cedar-study');cedar.add_argument('arguments',nargs=argparse.REMAINDER)
    resonance=commands.add_parser('resonance-study');resonance.add_argument('arguments',nargs=argparse.REMAINDER)
    release=commands.add_parser('cedar-release');release.add_argument('arguments',nargs=argparse.REMAINDER)
    solid=commands.add_parser('solid-guitar');solid.add_argument('arguments',nargs=argparse.REMAINDER)
    georgia=commands.add_parser('georgia-physics');georgia.add_argument('arguments',nargs=argparse.REMAINDER)
    source_response=commands.add_parser('bowed-source-response');source_response.add_argument('arguments',nargs=argparse.REMAINDER)
    dynamic_layers=commands.add_parser('bowed-dynamic-layers');dynamic_layers.add_argument('arguments',nargs=argparse.REMAINDER)
    matched_analysis=commands.add_parser('bowed-matched-analysis');matched_analysis.add_argument('arguments',nargs=argparse.REMAINDER)
    resonance=commands.add_parser('bowed-resonance');resonance.add_argument('arguments',nargs=argparse.REMAINDER)
    reference=commands.add_parser('reference-bands');reference.add_argument('arguments',nargs=argparse.REMAINDER)
    residual=commands.add_parser('frequency-residual');residual.add_argument('arguments',nargs=argparse.REMAINDER)
    pulsegrid=commands.add_parser('bowed-pulse-grid');pulsegrid.add_argument('arguments',nargs=argparse.REMAINDER)
    pulse=commands.add_parser('bowed-pulse');pulse.add_argument('arguments',nargs=argparse.REMAINDER)
    texture=commands.add_parser('bowed-texture');texture.add_argument('arguments',nargs=argparse.REMAINDER)
    pressure=commands.add_parser('bowed-pressure');pressure.add_argument('arguments',nargs=argparse.REMAINDER)
    bite=commands.add_parser('bow-bite');bite.add_argument('arguments',nargs=argparse.REMAINDER)
    expression=commands.add_parser('urmp-expression');expression.add_argument('arguments',nargs=argparse.REMAINDER)
    urmp=commands.add_parser('urmp-phrases');urmp.add_argument('arguments',nargs=argparse.REMAINDER)
    position_bowed=commands.add_parser('bowed-position');position_bowed.add_argument('arguments',nargs=argparse.REMAINDER)
    contact_bowed=commands.add_parser('bowed-contact');contact_bowed.add_argument('arguments',nargs=argparse.REMAINDER)
    ablation_bowed=commands.add_parser('bowed-ablation');ablation_bowed.add_argument('arguments',nargs=argparse.REMAINDER)
    end_bowed=commands.add_parser('bowed-end-to-end');end_bowed.add_argument('arguments',nargs=argparse.REMAINDER)
    geometry_bowed=commands.add_parser('bowed-geometry');geometry_bowed.add_argument('arguments',nargs=argparse.REMAINDER)
    expanded=commands.add_parser('bowed-expanded');expanded.add_argument('arguments',nargs=argparse.REMAINDER)
    sources=commands.add_parser('bowed-sources');sources.add_argument('arguments',nargs=argparse.REMAINDER)
    bowed=commands.add_parser('bowed-physics');bowed.add_argument('arguments',nargs=argparse.REMAINDER)
    rock=commands.add_parser('rock-physics');rock.add_argument('arguments',nargs=argparse.REMAINDER)
    batch_report=commands.add_parser('physics-batch-report');batch_report.add_argument('arguments',nargs=argparse.REMAINDER)
    batch=commands.add_parser('physics-batch');batch.add_argument('arguments',nargs=argparse.REMAINDER)
    shared=commands.add_parser('shared-guitar');shared.add_argument('arguments',nargs=argparse.REMAINDER)
    hierarchy=commands.add_parser('physics-hierarchy');hierarchy.add_argument('arguments',nargs=argparse.REMAINDER)
    luthier=commands.add_parser('luthier',add_help=False)
    luthier.add_argument('arguments',nargs=argparse.REMAINDER)
    args=parser.parse_args()
    numerical=args.command in ('fit','evaluate','check','probe','vm','log-cabin','bridge','equipment','marimba','marimba-geometry','auto-modeler','marimba-validation','marimba-equipment','ukulele','ukulele-native','ukulele-fit','ukulele-sources','ukulele-transfer','ukulele-strum')
    bootstrap(numerical or args.command in ('luthier','timbre','marimba-damping','modeler','cedar-study','resonance-study','cedar-release','solid-guitar','physics-hierarchy','shared-guitar','physics-batch','physics-batch-report','rock-physics','bowed-physics','georgia-physics','bowed-sources','bowed-expanded','bowed-geometry','bowed-end-to-end','bowed-ablation','bowed-contact','bowed-position','urmp-phrases','urmp-expression','bow-bite','bowed-pressure','bowed-texture','bowed-pulse','bowed-pulse-grid','frequency-residual','reference-bands','bowed-resonance','bowed-source-response','bowed-dynamic-layers','bowed-matched-analysis'))
    if args.command=='luthier':
        from scripts.luthier import main as luthier_main
        luthier_main(args.arguments);return
    if args.command=='georgia-physics':
        from scripts.georgia_bowed_physics import main as georgia_main
        georgia_main(args.arguments);return
    if args.command=='bowed-matched-analysis':
        from scripts.bowed_matched_analysis import main as matched_main
        matched_main(args.arguments);return
    if args.command=='bowed-dynamic-layers':
        from scripts.bowed_dynamic_layers_study import main as dynamic_main
        sys.argv=[sys.argv[0],*args.arguments];dynamic_main();return
    if args.command=='bowed-source-response':
        from scripts.bowed_source_response_study import main as source_main
        source_main(args.arguments)
        return
    if args.command=='bowed-resonance':
        from scripts.bowed_resonance_study import main as resonance_main
        resonance_main(args.arguments)
        return
    if args.command=='reference-bands':
        from scripts.reference_band_study import main as reference_main
        reference_main(args.arguments)
        return
    if args.command=='frequency-residual':
        from scripts.frequency_residual_study import main as residual_main
        residual_main(args.arguments);return
    if args.command=='bowed-pulse-grid':
        from scripts.bowed_pulse_grid import main as pulse_grid_main
        pulse_grid_main(args.arguments);return
    if args.command=='bowed-pulse':
        from scripts.bowed_pulse_audition import main as pulse_main
        pulse_main(args.arguments);return
    if args.command=='bowed-texture':
        from scripts.bowed_texture_study import main as texture_main
        texture_main(args.arguments);return
    if args.command=='bowed-pressure':
        from scripts.bowed_pressure_study import main as pressure_main
        pressure_main(args.arguments);return
    if args.command=='bow-bite':
        from scripts.bow_bite_study import main as bite_main
        bite_main(args.arguments);return
    if args.command=='urmp-expression':
        from scripts.urmp_expression_study import main as expression_main
        expression_main(args.arguments);return
    if args.command=='urmp-phrases':
        from scripts.urmp_phrase_study import main as urmp_main
        urmp_main(args.arguments);return
    if args.command=='bowed-position':
        from scripts.bowed_position_study import main as position_main
        position_main(args.arguments);return
    if args.command=='bowed-contact':
        from scripts.bowed_contact_study import main as contact_main
        contact_main(args.arguments);return
    if args.command=='bowed-ablation':
        from scripts.bowed_ablation_study import main as ablation_main
        ablation_main(args.arguments);return
    if args.command=='bowed-end-to-end':
        from scripts.bowed_end_to_end_study import main as end_main
        end_main(args.arguments);return
    if args.command=='bowed-geometry':
        from scripts.bowed_geometry_study import main as geometry_main
        geometry_main(args.arguments);return
    if args.command=='bowed-expanded':
        from scripts.expanded_bowed_study import main as expanded_main
        expanded_main(args.arguments);return
    if args.command=='bowed-sources':
        from scripts.bowed_reference_sources import main as sources_main
        sources_main(args.arguments);return
    if args.command=='bowed-physics':
        from scripts.bowed_physics_study import main as bowed_main
        bowed_main(args.arguments);return
    if args.command=='rock-physics':
        from scripts.rock_physics_comparison import main as rock_main
        rock_main(args.arguments);return
    if args.command=='physics-batch-report':
        from scripts.physics_batch_report import main as batch_report_main
        batch_report_main(args.arguments);return
    if args.command=='physics-batch':
        from scripts.physics_batch_study import main as batch_main
        batch_main(args.arguments);return
    if args.command=='shared-guitar':
        from scripts.shared_guitar_study import main as shared_main
        shared_main(args.arguments);return
    if args.command=='physics-hierarchy':
        from scripts.physics_hierarchy import main as hierarchy_main
        hierarchy_main(args.arguments);return
    if args.command=='solid-guitar':
        from scripts.solid_guitar_study import main as solid_main
        solid_main(args.arguments);return
    if args.command=='cedar-release':
        from scripts.cedar_release import main as release_main
        release_main(args.arguments);return
    if args.command=='resonance-study':
        from scripts.resonance_study import main as resonance_main
        resonance_main(args.arguments);return
    if args.command=='cedar-study':
        from scripts.cedar_guitar_study import main as cedar_main
        cedar_main(args.arguments);return
    if args.command=='modeler':
        from scripts.physical_modeler import main as modeler_main
        modeler_main(args.arguments);return
    if args.command=='marimba-damping':
        if len(args.arguments)==1 and args.arguments[0] in ('package','audition','breakdown','diagnostics'):
            from scripts import marimba_damping_release as release
            getattr(release,args.arguments[0])();return
        if args.arguments==['blend']:
            from scripts.marimba_damping_blend import run as blend
            blend();return
        from scripts.marimba_damping_study import main as damping_main
        damping_main(args.arguments);return
    if args.command=='timbre':
        from scripts.instrument_timbre_study import main as timbre_main
        timbre_main(args.arguments);return
    if args.command=='ukulele-strum':
        from scripts.ukulele_strum_calibration import run
        run(args.action);return
    if args.command=='ukulele-transfer':
        from scripts.ukulele_transfer_audit import run
        run(args.action)
        if args.action=='evaluate':
            from scripts.instrument_timbre_study import audit_ukulele
            audit_ukulele()
        return
    if args.command=='ukulele-sources':
        from scripts.ukulele_reference_sources import main as sources_main
        sources_main(args.arguments);return
    if args.command=='ukulele-fit':
        if args.action=='report':
            from scripts.ukulele_fit_report import report
            report();return
        from scripts.ukulele_fit_study import run
        run(args.action);return
    if args.command=='ukulele-native':
        from scripts.ukulele_performance_study import run
        run(args.action,ffmpeg=args.ffmpeg);return
    if args.command=='ukulele':
        from scripts.ukulele_study import run
        run(args.action);return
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
