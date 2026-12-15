"""Public command discovery, injected execution and compatibility contracts."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import wave
from unittest.mock import patch
import numpy as np
from pyiv.command import CLICommand
from submediant.luthier_cli import main, discover_commands
from submediant.luthier_comparison import LuthierConfig, LuthierComparison
from submediant.reference_energy_bands import ReferenceBandAnalyzer, ReferenceBandOptions


class MeasuredAnalyzer(ReferenceBandAnalyzer):
    def compare_analyses(self, *args, **kwargs):
        report = super().compare_analyses(*args, **kwargs)
        report['injectedAnalyzerUsed'] = True
        return report


class MeasuredComparison(LuthierComparison):
    def run(self, request):
        result = super().run(request)
        result['injectedComparisonUsed'] = True
        return result


class FiveBandConfig(LuthierConfig):
    def get_reference_band_options(self): return ReferenceBandOptions(5)
    def get_reference_band_analyzer_class(self): return MeasuredAnalyzer
    def get_comparison_class(self): return MeasuredComparison


class LuthierCommandTests(unittest.TestCase):
    def test_native_execution_uses_overrides_and_isolates_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); clip = root/'clip.wav'
            with wave.open(str(clip), 'wb') as wav:
                wav.setparams((1, 2, 24000, 0, 'NONE', 'not compressed'))
                wav.writeframes((np.random.default_rng(11).normal(0, .1, 12000)*32767).astype('<i2').tobytes())
            reports=[]
            for config in (FiveBandConfig(), LuthierConfig()):
                output=root/f'{len(reports)}.json'
                with contextlib.redirect_stdout(io.StringIO()):
                    code=main(['compare',str(clip),str(clip),'--output',str(output),'--performance','matched'],config=config)
                self.assertEqual(code,0);reports.append(json.loads(output.read_text()))
                before=output.read_bytes()
                with self.assertLogs():
                    self.assertEqual(main(['compare',str(clip),str(clip),'--output',str(output),'--performance','matched']),1)
                self.assertEqual(output.read_bytes(),before)
            self.assertEqual([r['schema']['targetBands'] for r in reports],[5,11])
            self.assertTrue(reports[0]['injectedComparisonUsed'])
            self.assertTrue(reports[0]['candidates'][0]['percentile']['injectedAnalyzerUsed'])
            self.assertNotIn('injectedComparisonUsed',reports[1])
            self.assertEqual(reports[1]['candidates'][0]['percentile']['fullSpectrumMagnitudeErrorPercent'],0)

    def test_discovery_and_help_do_not_initialize_services(self):
        with patch('submediant.luthier_cli.get_injector',side_effect=AssertionError('unexpected injector')):
            output=io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(['list','--json']),0)
            rows=json.loads(output.getvalue())
            names={r['name'] for r in rows}
            self.assertTrue({'compare','model','family-body','trio-dynamics','family-body-report'}<=names)
            self.assertTrue(all(issubclass(c,CLICommand) for c in discover_commands().values()))
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as raised:
                main(['--help'])
            self.assertEqual(raised.exception.code,0)
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as raised:
                main(['compare','--help'])
            self.assertEqual(raised.exception.code,0)

    def test_legacy_help_and_invalid_arguments(self):
        for name,cls in discover_commands().items():
            if not getattr(cls,'checkout_only',False): continue
            with self.subTest(name=name), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([name,'--help']),0)
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as raised:
            main(['unknown-command'])
        self.assertEqual(raised.exception.code,2)

    def test_legacy_forwarding_and_installed_failure(self):
        with patch('scripts.luthier_family_body.main',return_value=7) as forwarded:
            self.assertEqual(main(['family-body','audit','a folder','--unknown']),7)
            forwarded.assert_called_once_with(['audit','a folder','--unknown'])
        with patch('submediant.luthier_command_base.checkout_root',return_value=None),contextlib.redirect_stderr(io.StringIO()) as error:
            self.assertEqual(main(['family-body','audit','unused']),2)
        self.assertIn('source checkout',error.getvalue())

    def test_duplicate_names_fail_and_snapshot_contains_commands(self):
        from submediant.luthier_commands.compare import CompareCommand
        from scripts.physical_modeler import snapshot
        with patch.object(CompareCommand,'get_aliases',return_value=['model']):
            with self.assertRaisesRegex(ValueError,'Duplicate'):
                discover_commands()
        self.assertIn('src/submediant/luthier_commands/compare.py',snapshot())

    def test_foreign_cached_research_namespace_rejected(self):
        import scripts
        with patch.object(scripts,'__path__',['/private/tmp/other-submediant/scripts']),self.assertLogs():
            self.assertEqual(main(['family-body','--help']),1)

    def test_existing_vessel_routes_are_retained(self):
        self.assertTrue({'vessels','can-contact','liquid-matrix'} <= set(discover_commands()))
        with patch('scripts.luthier_vessel_study.main',return_value=7) as forwarded:
            self.assertEqual(main(['vessels','audit','a folder']),7)
            forwarded.assert_called_once_with(['audit','a folder'])

    def test_comparison_bounds_precede_pcm_allocation(self):
        import struct
        from pyiv import get_injector
        from submediant.luthier_comparison import ComparisonRequest
        service=get_injector(LuthierConfig()).inject(LuthierComparison)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'header.wav'
            # Valid PCM header claims far more frames than the accepted budget.
            size=2_000_000
            path.write_bytes(struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+size,b'WAVE',b'fmt ',16,1,1,24000,48000,2,16,b'data',size))
            with patch('submediant.luthier_comparison.np.frombuffer',side_effect=AssertionError('PCM allocation ran')):
                with self.assertRaisesRegex(ValueError,'bounded'):
                    service.run(ComparisonRequest(path,(path,),'matched'))
                with path.open('r+b') as stream:stream.truncate(2_000_001)
                with self.assertRaisesRegex(ValueError,'byte budget'):
                    service.run(ComparisonRequest(path,(path,),'matched'))
            candidates=tuple(Path(tmp)/f'{i}.wav' for i in range(33))
            with self.assertRaisesRegex(ValueError,'candidate inventory'):
                service.run(ComparisonRequest(path,candidates,'matched'))

    def test_truncated_wav_does_not_publish_a_report(self):
        import struct
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'header.wav';output=Path(tmp)/'report.json';size=24000
            path.write_bytes(struct.pack('<4sI4s4sIHHIIHH4sI',b'RIFF',36+size,b'WAVE',b'fmt ',16,1,1,24000,48000,2,16,b'data',size)+bytes(128))
            before=path.read_bytes()
            with self.assertLogs():
                self.assertEqual(main(['compare',str(path),str(path),'--output',str(output),'--performance','matched']),1)
            self.assertFalse(output.exists());self.assertEqual(path.read_bytes(),before)

    def test_failed_report_write_and_destination_race_preserve_outputs(self):
        import os
        from submediant.luthier_commands.compare import publish_report
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);output=root/'report.json';real_fdopen=os.fdopen
            class FailedWrite:
                def __init__(self,descriptor,mode):self.stream=real_fdopen(descriptor,mode)
                def __enter__(self):return self
                def write(self,text):
                    self.stream.write(text[:5]);self.stream.flush()
                    raise OSError('write failed')
                def __exit__(self,*args):self.stream.close()
            with patch('submediant.luthier_commands.compare.os.fdopen',side_effect=FailedWrite):
                with self.assertRaisesRegex(OSError,'write failed'):publish_report(output,{'complete':True})
            self.assertEqual(list(root.iterdir()),[])
            def racing_writer(source,destination):
                Path(destination).write_text('manual file')
                raise FileExistsError('destination claimed')
            with patch('submediant.luthier_commands.compare.os.link',side_effect=racing_writer):
                with self.assertRaises(FileExistsError):publish_report(output,{'complete':True})
            self.assertEqual(output.read_text(),'manual file')
            self.assertEqual(list(root.iterdir()),[output])

    def test_changed_input_is_rejected_after_analysis(self):
        from pyiv import get_injector
        from submediant.luthier_comparison import ComparisonRequest
        with tempfile.TemporaryDirectory() as tmp:
            clip=Path(tmp)/'clip.wav'
            with wave.open(str(clip),'wb') as wav:
                wav.setparams((1,2,24000,0,'NONE','not compressed'))
                wav.writeframes((np.random.default_rng(12).normal(0,.1,1200)*32767).astype('<i2').tobytes())
            service=get_injector(LuthierConfig()).inject(LuthierComparison)
            original=service.analyzer.compare_analyses
            def changed(*args,**kwargs):
                result=original(*args,**kwargs)
                clip.write_bytes(clip.read_bytes()+b'changed')
                return result
            with patch.object(service.analyzer,'compare_analyses',side_effect=changed):
                with self.assertRaisesRegex(ValueError,'Input changed'):
                    service.run(ComparisonRequest(clip,(clip,),'matched'))

    def test_documentation_uses_the_canonical_gate(self):
        with patch('scripts.luthier_documentation.subprocess.run') as run:
            self.assertEqual(main(['docs','check']),0)
        self.assertEqual(Path(run.call_args.args[0][1]).name,'check_documentation.py')

    def test_configuration_failure_prevents_execution(self):
        class Broken(LuthierConfig):
            def configure(self): raise RuntimeError('broken configuration')
        with self.assertRaisesRegex(RuntimeError,'broken configuration'):
            main(['compare','r.wav','p.wav','--output','out.json','--performance','matched'],config=Broken())

    def test_lifecycle_cleanup_once(self):
        for failing in (False,True):
            calls=[]
            class Probe(CLICommand):
                @classmethod
                def get_name(cls): return 'probe'
                def run(self):
                    calls.append('run')
                    if failing: raise ValueError('expected failure')
                def cleanup(self): calls.append('cleanup')
            with self.subTest(failing=failing),patch('submediant.luthier_cli.discover_commands',return_value={'probe':Probe}),self.assertLogs() if failing else contextlib.nullcontext():
                self.assertEqual(main(['probe']),1 if failing else 0)
            self.assertEqual(calls,['run','cleanup'])
