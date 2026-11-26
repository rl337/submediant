"""Model-independent reference gates for the new recording-condition audit."""
import unittest
import importlib.util
import tempfile
from pathlib import Path
from unittest.mock import patch,MagicMock
import numpy as np

if importlib.util.find_spec('soundfile'):
    from scripts import ukulele_transfer_audit as audit
else:audit=None


@unittest.skipIf(audit is None,'optional research decoder unavailable')
class UkuleleTransferAuditTests(unittest.TestCase):
    def test_onset_and_pitch_recover_synthetic_delayed_note(self):
        t=np.arange(36000)/24000;f0=440*2**(-9/12)
        wave=np.r_[np.zeros(2400),.1*np.sin(2*np.pi*f0*t)*np.exp(-4*t)]
        start=audit.onset(wave)
        self.assertLess(abs(start-2400),24)
        actual=audit.fundamental(wave[start:start+21600],60)
        self.assertLess(abs(1200*np.log2(actual/f0)),.1)

    def test_pitch_gate_does_not_accept_wrong_label(self):
        t=np.arange(21600)/24000;wave=.1*np.sin(2*np.pi*440*t)*np.exp(-4*t)
        with self.assertRaisesRegex(ValueError,'pitch gate'):audit.fundamental(wave,60)

    def test_silence_and_short_tail_rejected(self):
        with self.assertRaisesRegex(ValueError,'Missing attack'):audit.onset(np.zeros(24000))
        with self.assertRaisesRegex(ValueError,'support'):audit.onset(np.ones(1000)*.1)

    def test_isolation_gate_accepts_decay_and_rejects_later_pluck(self):
        t=np.arange(21600)/24000;wave=.1*np.sin(2*np.pi*440*t)*np.exp(-8*t)
        audit.isolated(wave)
        repeated=wave.copy();repeated[9600:]+=wave[:12000]
        with self.assertRaisesRegex(ValueError,'additional excitation'):audit.isolated(repeated)

    def test_header_bound_precedes_waveform_allocation(self):
        manifest=dict(files=[dict(id=1,path='sample.wav',sha256='abc')])
        source=MagicMock(samplerate=48000,channels=2,format='WAV',frames=48000*16)
        context=MagicMock();context.__enter__.return_value=source
        with patch.object(audit.Path,'read_text',return_value='{"files":[{"id":1,"path":"sample.wav","sha256":"abc"}]}'),patch.object(audit,'checksum',return_value='abc'),patch.object(audit.sf,'SoundFile',return_value=context):
            with self.assertRaisesRegex(ValueError,'budget'):audit.decode(1,15)
        source.read.assert_not_called()


if __name__=='__main__':unittest.main()
