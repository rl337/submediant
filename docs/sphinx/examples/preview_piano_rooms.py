"""Generate the published piano and room previews from this checkout."""

from pathlib import Path

import numpy as np

from submediant import (
    EquipmentStudio, EquipmentStudioDefinition, MusicalPart, MusicalSong, Note,
    PerformanceBinding,
)
from submediant.component_model import InstrumentFamily
from submediant.performance_model import PartAssignment
from submediant.room_capture import RoomCaptureConfig, RoomScene

ROOT = Path(__file__).resolve().parents[3]


def render_piano(output):
    studio = EquipmentStudioDefinition.load(ROOT / 'studios/grand-piano.equipment.json')
    # Starts and key releases are measured in frames on a 24 kHz clock.
    notes = tuple(
        Note(f'n-{start}-{pitch}', start, duration, pitch, velocity, f'key-{pitch}')
        for start, duration, pitches, velocity in (
            (0, 6600, (48, 55, 64), .46),
            (8400, 6600, (50, 57, 65), .62),
            (16800, 13200, (43, 55, 67, 71), .78),
        )
        for pitch in pitches
    )
    song = MusicalSong('Grand piano preview', 31200,
                       (MusicalPart('keys', InstrumentFamily.STRING, notes),))
    binding = PerformanceBinding((PartAssignment('keys', 'piano'),))
    session = EquipmentStudio(studio).session(song, binding)
    with session.render() as result:
        assert result.pcm.ndim == 1 and np.any(result.pcm)
        (output / 'grand-piano.wav').write_bytes(result.wav)
        board = session.video.boards.create(result, song.title, result.plan.effective_studio,
                                           None, studio.skin)
        return board.frame(3, 30)


def render_rooms(output):
    template = EquipmentStudioDefinition.load(ROOT / 'studios/session-ensemble.equipment.json')
    capture = RoomCaptureConfig()
    for name in ('abbey-road-studio-two', 'rickshaw-stop'):
        scene = RoomScene.load(ROOT / 'studios/rooms' / f'{name}.room.json')
        recording = capture.compile(template, scene)
        microphones = [device for device in recording.devices if device.KIND == 'room-microphone']
        assert microphones and all(device.model_version == '3' for device in microphones)
        capture.illustrate(scene, recording, output / f'{name}.png')
        yield f'{name}.png'


def main(output=ROOT / 'build/docs/components'):
    output.mkdir(parents=True, exist_ok=True)
    render_piano(output).save(output / 'skin-piano.png')
    return ('skin-piano.png', *render_rooms(output))


if __name__ == '__main__':
    main()
