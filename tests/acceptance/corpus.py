"""Read isolated local recordings through the native modeling corpus boundary."""
from io import BytesIO
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

import numpy as np

from submediant.physical_modeler import CorpusEntry, CorpusReader, ModelingCorpus


OBSERVATIONS = {
    "read_recording": ("outcome", "exact", "immutable"),
    "split_recordings": ("outcome", "roles", "exposures"),
}


def recording(samples, rate=24000):
    stream = BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", ""))
        wav.writeframes(np.asarray(samples, dtype="<i2").tobytes())
    return stream.getvalue()


def entry(name, digest, role, exposure):
    return CorpusEntry(name, name+".wav", digest, 69, "bar-69", 440., role,
                       "Local synthetic probe", "Internal", "Original PCM", exposure)


class CorpusActions:
    def __init__(self, reader: CorpusReader):
        self.reader = reader

    def read_recording(self, *, samples: list, role: str, replacement: list, rate: int):
        with TemporaryDirectory() as root:
            path = Path(root)/"probe.wav"

            path.write_bytes(recording(samples, rate))
            pinned = entry("probe", sha256(path.read_bytes()).hexdigest(), role, "Previously observed")
            if replacement:
                path.write_bytes(recording(replacement, rate))
            try:
                result = self.reader.read(pinned, root, len(samples))
            except ValueError as exc:
                return dict(outcome=str(exc))
            return dict(outcome="read", exact=np.array_equal(result, np.asarray(samples)/32768.),
                        immutable=not result.flags.writeable)

    def split_recordings(self, *, first: list, second: list, roles: list, exposures: list):
        rows = [entry(name, sha256(recording(data)).hexdigest(), role, exposure)
                for name, data, role, exposure in zip(("old", "new"), (first, second),
                                                      roles, exposures, strict=True)]
        try:
            corpus = ModelingCorpus.parse(json.dumps(ModelingCorpus(rows).payload()))
        except ValueError as exc:
            return dict(outcome=str(exc))
        if corpus.entries != tuple(rows):
            raise ValueError("Corpus metadata changed")
        return dict(outcome="accepted", roles=",".join(e.role for e in corpus.entries),
                    exposures=",".join(e.exposure for e in corpus.entries))
