"""REF14. Verify source pairs and measure one native family without correction."""
from dataclasses import asdict, dataclass
from io import BytesIO
import inspect
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from scipy.io import wavfile

from . import luthier_reference_voices as voices
from .component_model import RATE, require
from .luthier_comparison import ComparisonRequest, LuthierComparison
from .luthier_reference_archive import ARCHIVE, ReferenceArchiveAudit, digest

PROTOCOL = dict(id='REF14-v1', rate_hz=RATE, frames=RATE, peak=.75, relative_limit=.85,
                surface_limit=25., alignment='First second, left channel, no shift',
                hypothesis='Frozen R01 observation transfers to every held-out control.',
                rule='Reduce shape error by at least 15% each. Groove absolute limit 25%. '
                     'Reject any calibration replay mismatch. No fitting.')


def wav(pcm):
    buf = BytesIO()
    wavfile.write(buf,RATE,pcm)
    return buf.getvalue()


def normalized(signal):
    require(signal.shape == (RATE,) and np.isfinite(signal).all(), 'Invalid one-second render')
    peak = np.max(abs(signal))
    require(peak > 0, 'Silent render')
    return wav(np.rint(signal/peak*PROTOCOL['peak']*32767).astype('<i2'))


@dataclass(frozen=True)
class HoldoutSample:
    target: bytes
    dry: np.ndarray


class HoldoutMeasurement:
    def __init__(self, audit: ReferenceArchiveAudit, instruments: voices.ReferenceVoices,
                 comparison: LuthierComparison):
        self.audit, self.instruments, self.comparison = audit, instruments, comparison

    def score(self, target, sample):
        with TemporaryDirectory() as folder:
            a, b = Path(folder)/'target.wav', Path(folder)/'native.wav'
            a.write_bytes(target)
            b.write_bytes(sample)
            request = ComparisonRequest(a,(b,),'unmatched-diagnostic')
            result = self.comparison.run(request)['candidates'][0]['percentile']
        return dict(shape=result['normalizedShapeErrorPercent'],
                    magnitude=result['fullSpectrumMagnitudeErrorPercent'])

    def source(self, captures, event):
        name = event.filename
        raw = (captures/'original'/name).read_bytes()
        require(raw == (captures/'repeat'/name).read_bytes(), 'Nonrepeatable source')
        pins = Path(__file__).with_name('data')/'luthier'/'ref14-sources.json'
        require(digest(raw) == json.loads(pins.read_bytes())[name], 'Changed REF14 source')
        return raw

    def measure(self, instrument, archive, captures):
        self.audit.inspect(archive)
        content = archive.read_bytes()
        require(digest(content) == ARCHIVE, 'Archive changed during audit')
        with ZipFile(BytesIO(content)) as z:
            profile = z.read(f'profiles/{instrument}.json')
            anchor = z.read(f'prepared/{instrument}.wav')
            expected = digest(z.read(f'reproductions/{instrument}.wav'))
            native = digest(z.read(f'native/{instrument}.wav')) if instrument != 'surface' else None
        rows, samples = [], []
        for index, event in enumerate(voices.EVENTS[instrument]):
            raw = self.source(captures,event)
            target = wav(self.audit.preparation.pcm(raw,instrument=='bow'))
            require(bool(index) or target == anchor, 'Source anchor mismatch')
            dry = self.instruments.dry(instrument,event)
            sample = normalized(dry)
            require(index or native is None or digest(sample)==native, 'Native anchor mismatch')
            samples.append(HoldoutSample(target,dry))
            rows.append(dict(event=asdict(event), calibration=index==0, source_sha256=digest(raw),
                             target_sha256=digest(target), dry_sha256=digest(sample),
                             before=self.score(target,sample)))
        require(len({r['source_sha256'] for r in rows})==len(rows), 'Duplicate source')
        report = dict(protocol=PROTOCOL, instrument=instrument, archive_sha256=ARCHIVE,
                      rights='Private diagnostic only', profile_sha256=digest(profile),
                      reproduction_sha256=expected, cases=rows,
                      measurement_sha256=digest(Path(__file__).read_bytes()),
                      voices_sha256=digest(Path(voices.__file__).read_bytes()),
                      scorer_sha256=digest(inspect.getsource(type(self.comparison)).encode()),
                      implementation=type(self.instruments).__qualname__)
        return report, samples, profile
