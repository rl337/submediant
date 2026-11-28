"""Render a short graph directly to integer samples and a WAV file."""
from pathlib import Path
import wave

from submediant import render_recipe


def main():
    recipe = {
        "version": 1,
        "engine": "wiggle-vm-v1",
        "kind": "sound",
        "nodes": [{
            "id": "tone", "op": "sine", "inputs": {},
            "params": {
                "durationMs": 100, "frequencyMilliHz": 440_000,
                "amplitudeMilli": 250, "phase": 0,
            },
        }],
        "output": "tone",
    }
    pcm = render_recipe(recipe)  # One-dimensional int32 storage; int16 signal range.
    output = Path("build/python-api")
    output.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output / "tone.wav"), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24_000)
        wav.writeframes(pcm.astype("<i2").tobytes())
    return pcm


if __name__ == "__main__":
    main()
