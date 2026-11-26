import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import wave
import numpy as np
from scripts.luthier import compare, main

class LuthierTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
    def wav(self,name,x):
        p=self.root/name
        with wave.open(str(p),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000)
            w.writeframes((x*32767).astype('<i2').tobytes())
        return p
    def test_shared_reference_and_excess(self):
        t=np.arange(24000)/24000;x=.2*np.sin(2*np.pi*440*t)
        ref=self.wav('r.wav',x);extra=self.wav('e.wav',x+.1*np.sin(2*np.pi*9000*t))
        out=self.root/'report.json'
        compare(ref,[ref,extra],out,'matched',True)
        report=json.loads(out.read_text());a,b=report['candidates']
        self.assertEqual(a['percentile']['schemaId'],b['percentile']['schemaId'])
        self.assertEqual(a['percentile']['fullSpectrumMagnitudeErrorPercent'],0)
        self.assertGreater(b['percentile']['fullSpectrumMagnitudeErrorPercent'],0)
        self.assertGreater(b['percentile']['predictedToReferencePower'],1)
        bands=b['percentile']['bands'];total=b['percentile']['reference']['totalPower']
        self.assertAlmostEqual(sum(v['squaredDiscrepancy'] for v in bands)/total,(b['percentile']['fullSpectrumMagnitudeErrorPercent']/100)**2)
        self.assertFalse(report['performancePreparation']['provenanceVerified'])
        original=out.read_bytes()
        with self.assertRaises(ValueError):compare(ref,[extra],out,'matched')
        self.assertEqual(out.read_bytes(),original)
    def test_silence_and_support_fail_explicitly(self):
        silent=self.wav('s.wav',np.zeros(24000));out=self.root/'x.json'
        with self.assertRaises(ValueError):compare(silent,[silent],out,'unmatched-diagnostic')
        self.assertFalse(out.exists())
        short=self.wav('short.wav',np.zeros(12000))
        with self.assertRaises(ValueError):compare(silent,[short],out,'unmatched-diagnostic')
    def test_preparation_required(self):
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as raised:
            main(['compare','r.wav','p.wav','--output','o.json'])
        self.assertEqual(raised.exception.code,2)
    def test_routed_help(self):
        for name in ('matched','bands','residual','timbre','model','experiments','experiment-report','experiment-components','body-feed','body-feed-report','body-response','body-response-report','hollow-body','hollow-report','buzz-isolation'):
            with self.subTest(name=name),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as raised:
                main([name,'--help'])
            self.assertEqual(raised.exception.code,0)

    def test_gain_and_invalid_declaration(self):
        t=np.arange(24000)/24000;x=.2*np.sin(2*np.pi*440*t)
        ref=self.wav('r.wav',x);gain=self.wav('g.wav',x*2);out=self.root/'gain.json'
        compare(ref,[gain],out,'flat-counterfactual')
        report=json.loads(out.read_text())['candidates'][0]['percentile']
        self.assertGreater(report['fullSpectrumMagnitudeErrorPercent'],99)
        self.assertLess(report['normalizedShapeErrorPercent'],.02)
        with self.assertRaises(ValueError):compare(ref,[gain],self.root/'bad.json','unknown')
