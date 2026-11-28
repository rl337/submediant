"""Compose three mallet strikes using only typed public data and built-in profiles."""
from pathlib import Path

from submediant import (
    EquipmentStudio, EquipmentStudioDefinition, MusicalPart, MusicalSong,
    Note, PartAssignment, PerformanceBinding, XylophoneDefinition,
)
from submediant.component_model import InstrumentFamily
from submediant.equipment_model import Endpoint


def main():
    rate = 24_000
    notes = tuple(
        Note(f"strike-{i}", i * 6_000, 3_000, pitch, 0.6, f"bar-{pitch}")
        for i, pitch in enumerate((65, 69, 72))
    )
    song = MusicalSong(
        title="Three mallet strikes",
        duration_frames=18_000,
        parts=(MusicalPart("melody", InstrumentFamily.PERCUSSION, notes),),
    )
    definition = EquipmentStudioDefinition(
        id="mallet-demo",
        devices=(XylophoneDefinition("xylo", "Xylophone", level=0.3),),
        connections=(),
        master=Endpoint("xylo", "out"),
    )
    binding = PerformanceBinding((PartAssignment("melody", "xylo"),))
    studio = EquipmentStudio(definition)
    with studio.session(song, binding).render() as result:
        pcm = result.pcm.copy()  # Retain an array owned by this application.
        wav = result.wav
        print(f"{result.frames} frames at {rate} Hz; {pcm.dtype}; mono")
    output = Path("build/python-api")
    output.mkdir(parents=True, exist_ok=True)
    (output / "three-strikes.wav").write_bytes(wav)
    (output / "three-strikes.s16le").write_bytes(pcm.tobytes())
    return pcm, wav


if __name__ == "__main__":
    main()
