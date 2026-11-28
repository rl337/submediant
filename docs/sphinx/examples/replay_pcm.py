"""Replay the distributable imported performance and decode its verified WAV."""
import gzip
import io
from pathlib import Path
import wave

import numpy as np
from submediant import SongData, Studio


def main():
    source = Path("tests/fixtures/black-canal.sequence.json.gz")
    with gzip.open(source, "rb") as stream:
        song = SongData.from_json(stream.read())
    session = Studio().session(song)
    wav_bytes = session.render_audio()  # Includes a WAV header; verifies the approved hash.
    with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 24_000)
        pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").copy()
    assert len(pcm) == song.output_frames
    print(f"Verified {len(pcm)} mono PCM frames")
    return pcm, wav_bytes


if __name__ == "__main__":
    main()
