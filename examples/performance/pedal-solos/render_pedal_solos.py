"""Render an original five-solo performance through a switched chrome pedalboard."""
from collections import Counter
from pathlib import Path
import argparse
import json
import math
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pyiv import get_injector

from submediant import EquipmentStudio, EquipmentStudioDefinition, MusicalSong, PerformanceBinding
from submediant.combination_splitter import CombinationSplitter
from submediant.component_model import RATE, SignalRef
from submediant.mastering import MasteringConfig
from submediant.mastering_model import LinkedCompressor, MasteringSettings
from submediant.mastering_performance import MasteringPerformanceExporter
from submediant.studio_video import VideoOptions
from submediant.rig_geometry import center_of

SECTION = 14
WET_AT = 2
SOLO_AT = 3.85
FINALE_WET_AT = 3
FINALE_SOLO_AT = 6.5
# Console input calibration in dB, followed by high-band EQ in dB.
RETURN_LEVELS = {
    'dry': (2.5, 0), 'clean': (6.5, 0), 'blues': (-5.0, -5),
    'rock': (-4.5, -6), 'fuzz': (-3.8, -4), 'surf': (8.0, 2.5),
}
# Each note contains beat, duration in beats, MIDI pitch, string, velocity,
# and optional bend in semitones. The reference lick is identical in each pass.
REFERENCE = [
    (0, .39, 64, 3, .76), (.5, .37, 67, 3, .65), (1, .38, 69, 4, .82),
    (1.5, 1.16, 72, 5, .74, 1),
]
# A held E/B and a short upper note expose the pulse and the tail separately.
FINALE_REFERENCE = (
    (0, 3.2, 71, 5, .76), (0, 3.2, 76, 6, .77),
    (3.9, .34, 78, 6, .79),
)
SOLOS = (
    ('clean', 'Clean melodic', .58, (
        ('compressor', dict(threshold_db=-12, ratio=2, attack_ms=25, release_ms=110)),
        ('chorus', dict(rate_hz=.83, depth=.65, mix=.32)),
        ('reverb', dict(decay_s=.8, mix=.20)),
    ), (
        (0, 1.4, 64, 4, .57), (0, 1.4, 71, 5, .60), (1.5, .85, 69, 5, .66),
        (2.5, .7, 67, 4, .67), (3.5, 1.1, 72, 5, .69), (3.5, 1.1, 76, 6, .60),
        (5, .43, 74, 6, .62), (5.5, .40, 72, 5, .62), (6, 1.55, 71, 5, .61),
        (8, 1.4, 67, 4, .62), (8, 1.4, 72, 5, .62), (10, .46, 76, 6, .68),
        (10.5, .43, 74, 6, .59), (11, .75, 71, 5, .64), (12.2, 1.6, 72, 5, .73),
    )),
    ('blues', 'Blues-rock', .51, (
        ('overdrive', dict(drive=10, level=.52)),
        ('delay', dict(time_ms=105, feedback=.24, repeats=3, mix=.28)),
    ), (
        (0, .4, 64, 3, .78), (.5, .38, 67, 3, .73), (1, 1.38, 69, 4, .88, 2),
        (3, .35, 64, 3, .75), (3.5, .35, 67, 3, .75), (4, .42, 69, 4, .81),
        (4.5, .42, 70, 4, .79), (5, .42, 71, 4, .86), (5.6, 1.27, 74, 5, .83, 1),
        (7.25, .44, 72, 5, .81), (8, 1.5, 76, 6, .88, 2), (10.2, .31, 72, 5, .74),
        (10.6, .31, 71, 4, .77), (11, .4, 69, 4, .76), (11.5, .4, 67, 3, .74),
        (12, .88, 64, 3, .79), (13.5, 1.6, 69, 4, .84, .4),
    )),
    ('rock', 'Hard-rock lead', .47, (
        ('distortion', dict(drive=12, level=.42)),
        ('flanger', dict(rate_hz=.37, depth=.48, mix=.20)),
        ('delay', dict(time_ms=290, feedback=.34, repeats=3, mix=.23)),
    ), (
        (0,.21,69,4,.9), (.25,.20,71,4,.72), (.5,.21,72,5,.84), (.75,.20,74,5,.70),
        (1,.21,76,6,.89), (1.25,.20,77,6,.72), (1.5,.20,79,6,.85), (1.75,.20,81,6,.74),
        (2,1.55,83,6,.94,1.5), (4,.22,81,6,.88), (4.25,.20,79,6,.75),
        (4.5,.20,77,6,.82), (4.75,.20,76,6,.72), (5,.20,74,5,.89),
        (5.25,.20,72,5,.74), (5.5,.20,71,4,.79), (5.75,.20,69,4,.74),
        (6,.66,64,3,.86), (7,.35,67,3,.81), (7.5,.40,69,4,.89),
        (8,.42,72,5,.83), (8.5,.41,76,6,.88), (9,1.78,79,6,.93,2),
        (11.2,.30,76,6,.83), (11.6,.30,74,5,.76), (12,.36,72,5,.82),
        (12.5,.39,71,4,.78), (13,.80,69,4,.86), (14.25,2,76,6,.93,1.3),
    )),
    ('fuzz', 'Psychedelic fuzz', .60, (
        ('fuzz', dict(drive=24, level=.43)),
        ('phaser', dict(rate_hz=.49, depth=.92, mix=.53)),
    ), (
        (0,1.6,45,2,.84), (0,1.6,52,3,.72), (2.25,.62,48,2,.82),
        (3.1,1.68,55,3,.90,1.7), (5.2,.68,52,3,.84), (6.15,2.4,57,4,.91,1.25),
        (9.0,.40,55,3,.84), (9.5,.43,52,3,.74), (10.1,.92,50,3,.84),
        (11.5,1.68,45,2,.88), (11.5,1.68,52,3,.72),
    )),
    ('surf', 'Neoclassical finale', .50, (
        ('tremolo', dict(rate_hz=5.75, depth=.38)),
        ('reverb', dict(decay_s=.36, mix=.10)),
    ), (
        # E harmonic minor with a repeated B, diminished arpeggios, and a held resolution.
        (0,.21,71,5,.87), (.25,.21,75,5,.75), (.5,.21,71,5,.76), (.75,.21,76,6,.82),
        (1,.21,71,5,.82), (1.25,.21,78,6,.75), (1.5,.21,71,5,.75), (1.75,.21,79,6,.89),
        (2,.21,81,6,.90), (2.25,.21,79,6,.72), (2.5,.21,78,6,.79), (2.75,.21,76,6,.73),
        (3,.21,75,5,.88), (3.25,.21,72,5,.75), (3.5,.21,71,5,.78), (3.75,.21,69,4,.77),
        (4,.15,63,4,.90), (4.167,.14,66,4,.76), (4.333,.14,69,4,.78),
        (4.5,.15,72,5,.85), (4.667,.14,75,5,.81), (4.833,.14,78,6,.82),
        (5,.15,81,6,.91), (5.167,.14,84,6,.83), (5.333,.14,87,6,.87),
        (5.5,1.17,88,6,.93,.65),
        (7,.21,83,6,.88), (7.25,.21,79,6,.79), (7.5,.21,76,6,.78), (7.75,.21,71,5,.82),
        (8,.21,67,4,.88), (8.25,.21,64,4,.76), (8.5,.21,67,4,.82), (8.75,.21,71,5,.78),
        (9,.21,75,5,.89), (9.25,.21,78,6,.79), (9.5,.21,81,6,.84), (9.75,.21,84,6,.83),
        (10,.21,87,6,.88), (10.25,.21,84,6,.75), (10.5,.21,81,6,.82), (10.75,.21,78,6,.78),
        (11,.21,75,5,.87), (11.25,.21,72,5,.77), (11.5,.21,69,4,.82), (11.75,.21,66,4,.76),
        (12,.43,59,3,.86), (12.5,.38,63,4,.83), (13,1.8,76,6,.92,.4), (13,1.8,64,4,.76),
        (15,.42,75,5,.84), (15.5,.43,78,6,.80), (16,2.25,83,6,.85,.35),
        (16,2.25,76,5,.79),
    )),
)


def score():
    notes = []

    def phrase(onset, beat, events, *, release_gap=0):
        for index, (start, duration, pitch, string, velocity, *bend) in enumerate(events):
            start_frame = round((onset + start * beat) * RATE)
            frames = round(duration * beat * RATE)
            if release_gap:
                following = next((event[0] for event in events[index + 1:] if event[3] == string), None)
                if following is not None:
                    # Let the picked note decay before a re-pick truncates its string release.
                    following_frame = round((onset + following * beat) * RATE)
                    frames = min(frames, following_frame - start_frame - release_gap)
            note = dict(id=f'n-{len(notes)}', startFrame=start_frame,
                        durationFrames=frames, pitch=pitch, voice=f'string-{string}', velocity=velocity)
            if bend:
                amount = bend[0]
                note['bends'] = [
                    dict(offsetFrames=round(frames * offset), semitones=round(amount * value, 3))
                    for offset, value in ((.12, 0), (.46, 1), (.68, .91), (.81, 1), (.93, .92))
                ]
            notes.append(note)

    for index, (_, _, beat, _, events) in enumerate(SOLOS):
        start = index * SECTION
        if index == len(SOLOS) - 1:
            phrase(start + .15, .5, FINALE_REFERENCE)
            phrase(start + FINALE_WET_AT + .15, .5, FINALE_REFERENCE)
            phrase(start + FINALE_SOLO_AT, beat, events, release_gap=round(.07 * RATE))
        else:
            phrase(start + .15, .51, REFERENCE)
            phrase(start + WET_AT + .15, .51, REFERENCE)
            phrase(start + SOLO_AT, beat, events)
    duration = len(SOLOS) * SECTION + FINALE_SOLO_AT - SOLO_AT
    return dict(format='submediant.performance', version=1, title='Five Solos / Chrome Pedalboard',
                sampleRate=RATE, durationFrames=round(duration * RATE),
                parts=[dict(id='lead', family='string', notes=notes)])


def rig():
    names = [('dry', 'Dry reference'), *((slug, label) for slug, label, *_ in SOLOS)]
    cues = []
    for index, (slug, _, _, _, _) in enumerate(SOLOS):
        wet_at = FINALE_WET_AT if index == len(SOLOS) - 1 else WET_AT
        cues += [dict(startFrame=index * SECTION * RATE, output='dry'),
                 dict(startFrame=(index * SECTION + wet_at) * RATE, output=slug)]
    devices = [
        dict(id='guitar', label='Solid-body electric guitar', kind='simple-electric-guitar',
             neckVolume=8, neckTone=8, bridgeVolume=5, bridgeTone=8, showComponents=False),
        dict(id='splitter', label='Pedal selector', kind='combination-splitter',
             outputs=[dict(id=id_, label='Finale' if id_ == 'surf' else id_.title()) for id_, _ in names], cues=cues),
    ]
    routes = []
    neighbors = [dict(anchor='guitar', member='splitter', kind='adjacent')]

    def connect(source, output, target, input_, gain=1):
        routes.append(dict(source=[source, output], target=[target, input_], gain=gain))

    connect('guitar', 'out', 'splitter', 'in')
    connect('splitter', 'dry', 'console', 'dry')
    for slug, _, _, pedals, _ in SOLOS:
        previous, output = 'splitter', slug
        for effect, settings in pedals:
            name = f'{slug}-{effect}'
            devices.append(dict(id=name, label=effect.title(), kind='pedal', effect=effect, settings=settings))
            connect(previous, output, name, 'in')
            if previous != 'splitter':
                neighbors.append(dict(anchor=previous, member=name, kind='adjacent'))
            previous, output = name, 'out'
        connect(previous, output, 'console', slug)
    hidden = ('input_db', 'trim', 'low', 'mid', 'high', 'left', 'right', 'gain')
    def calibration(channel, parameter):
        level, high = RETURN_LEVELS[channel]
        return dict(input_db=level, low=-5 if channel == 'surf' else 0,
                    high=high, trim=1, left=1, right=1, gain=1).get(parameter, 0)

    devices.append(dict(id='console', label='Main stereo mixer', kind='stereo-mixer', gain=.58,
        channels=[dict(id=id_, label=label) for id_, label in names],
        parameterBindings=[dict(child=id_, parameter=parameter,
                                value=calibration(id_, parameter))
                           for id_, _ in names for parameter in hidden]))
    return dict(format='submediant.equipment-studio', version=1, id='chrome-solo-rig',
                layoutStyle='tabletop', layoutWidth=3260, layoutTensions=neighbors, devices=devices, connections=routes,
                master=['console', 'left'], masterRight=['console', 'right'])


def selector_face(pose, outputs, selected):
    """Place the detented knob inside the existing selector enclosure."""
    _, _, width, height = pose.box
    face = Image.new('RGBA', (width, height))
    draw = ImageDraw.Draw(face)
    draw.rectangle((10, 5, width - 13, 35), fill='#25292a')
    draw.rounded_rectangle((11, 30, width - 12, height - 17), radius=8,
                           fill='#25292a', outline='#586362', width=1)
    center = (width // 2, height // 2 - 2)

    def point(angle, radius):
        return (center[0] + math.cos(angle) * radius,
                center[1] + math.sin(angle) * radius)

    label_font = ImageFont.load_default(size=10)
    active_font = ImageFont.load_default(size=13)
    draw.text((width / 2, 17), 'PEDAL SELECTOR', font=label_font, fill='#e3eee9', anchor='mm')
    x, y = center
    draw.ellipse((x-28, y-28, x+28, y+28), fill='#15191a', outline='#7b8a88', width=2)
    draw.ellipse((x-22, y-22, x+22, y+22), fill='#435354', outline='#9cadaa', width=2)
    abbreviations = ('DRY', 'CLN', 'BLU', 'RCK', 'FUZ', 'FIN')
    for i, (output, mark) in enumerate(zip(outputs, abbreviations)):
        angle = math.radians(135 + i * 54)
        active = output.id == selected
        color = '#a2f4cd' if active else '#d4dcda'
        draw.line((point(angle, 30), point(angle, 35)), fill=color, width=3 if active else 1)
        draw.text(point(angle, 45), mark, font=label_font, fill=color, anchor='mm')
        if active:
            draw.line((point(angle, 4), point(angle, 19)), fill=color, width=4)
            draw.text((x, height - 34), output.label, fill=color, font=active_font, anchor='mm')
    rotated = face.rotate(pose.angle, resample=Image.Resampling.BICUBIC, expand=True)
    cx, cy = center_of(pose.box)
    return (round(cx - rotated.width / 2), round(cy - rotated.height / 2)), rotated


class SoloTitles:
    """Show the selected route on the knob and above the native board."""
    def __init__(self, board, splitter):
        self.board, self.splitter = board, splitter
        self.width, self.height = board.width, board.height
        self.title = ImageFont.load_default(size=32)
        layout = board.board.result.layout
        pose = next(pose for pose in layout.poses if pose.key == splitter.definition.id)
        self.faces = {output.id: selector_face(pose, splitter.definition.outputs, output.id)
                      for output in splitter.definition.outputs}

    def frame(self, index, fps):
        if index % (10 * fps) == 0:
            print(f'Painting {index // fps}s', flush=True)
        frame = self.board.frame(index, fps)
        sample = index * RATE // fps
        section = min(len(SOLOS) - 1, sample // (SECTION * RATE))
        _, label, _, pedals, _ = SOLOS[section]
        active, _ = self.splitter.level_at(sample)
        status = 'Dry reference' if active == 'dry' else ' → '.join(effect.title() for effect, _ in pedals)
        draw = ImageDraw.Draw(frame)
        draw.text((86, 69), f'{section + 1:02d} / {label}   ·   {status}', font=self.title, fill='#f5e6cb')
        position, face = self.faces[active]
        frame.paste(face, position, face)
        return frame


class AuditionExporter(MasteringPerformanceExporter):
    def _movie(self, encoder, board, audio, movie, root, options, report):
        result = board.board.result
        splitter = CombinationSplitter(next(device.definition for device in result.plan.devices
                                            if device.definition.id == 'splitter'))
        streams = {output.id: result.signals[SignalRef(('splitter',), output.id)]
                   for output in splitter.definition.outputs}
        passed = Counter()
        for start in range(0, len(next(iter(streams.values()))), 4096):
            samples = np.vstack([reader[start:start + 4096] for reader in streams.values()])
            assert np.all(np.count_nonzero(samples, axis=0) <= 1), 'Splitter outputs overlap'
            passed.update({name: int(count) for name, count in zip(streams, np.count_nonzero(samples, axis=1))})
        assert all(passed[name] > 0 for name in streams), 'A demo route was silent'
        report['splitter'] = dict(nonzeroSamples=passed, cues=[vars(cue) for cue in splitter.definition.cues])
        section_levels = {}
        console = result.signals[SignalRef(('console',), 'left')]
        for index, (slug, _, _, _, _) in enumerate(SOLOS):
            shift = FINALE_SOLO_AT - SOLO_AT if index == len(SOLOS) - 1 else 0
            start = round((index * SECTION + 4 + shift) * RATE)
            stop = round((index * SECTION + 12 + shift) * RATE)
            samples = console[start:stop]
            section_levels[slug] = dict(
                sectionRmsDbfs=round(float(10 * np.log10(np.mean(samples * samples))), 2),
                sectionPeak=float(np.max(np.abs(samples))),
            )
        report['soloLevels'] = section_levels
        print('Console solo levels:', section_levels, flush=True)
        titled = SoloTitles(board, splitter)
        super()._movie(encoder, titled, audio, movie, root, options, report)


class DemoMasteringConfig(MasteringConfig):
    def configure(self):
        super().configure()
        self.register(MasteringPerformanceExporter, AuditionExporter, singleton=True)


def make_playback(folder):
    """Add chapter markers and a broadly playable AAC stream to the video."""
    source = folder / 'five-solos-chrome.mp4'
    report = json.loads((folder / 'five-solos-report.json').read_text())
    duration_ms = report['outputFrames'] * 1000 // report['outputRate']
    chapters = [';FFMETADATA1']
    for index, (_, label, _, _, _) in enumerate(SOLOS):
        end = (index + 1) * SECTION * 1000 if index + 1 < len(SOLOS) else duration_ms
        chapters.extend(('[CHAPTER]', 'TIMEBASE=1/1000', f'START={index * SECTION * 1000}',
                         f'END={end}', f'title={label}'))
    with TemporaryDirectory(dir=folder) as staging:
        chapter_file = Path(staging) / 'chapters.txt'
        chapter_file.write_text('\n'.join(chapters) + '\n')
        candidate = Path(staging) / 'playback.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(source),'-f','ffmetadata',
                        '-i',str(chapter_file),'-map','0:v','-map','0:a','-map_chapters','1',
                        '-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(candidate)],
                       check=True)
        candidate.replace(folder / 'five-solos-playback.mp4')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--fps', type=int, default=8)
    parser.add_argument('--preflight', action='store_true')
    args = parser.parse_args()
    folder = args.directory
    folder.mkdir(parents=True, exist_ok=True)
    binding = dict(format='submediant.binding', version=1, assignments=[dict(part='lead', device='guitar')])
    for name, data in (('solos.song.json', score()), ('pedalboard.equipment.json', rig()), ('solos.binding.json', binding)):
        (folder / name).write_text(json.dumps(data, indent=2) + '\n')
    session = EquipmentStudio(EquipmentStudioDefinition.load(folder / 'pedalboard.equipment.json')).session(
        MusicalSong.load(folder / 'solos.song.json'), PerformanceBinding.load(folder / 'solos.binding.json'))
    print(f'Planned {session.plan.layout.width} x {session.plan.layout.height} board', flush=True)
    if args.preflight:
        return
    exporter = get_injector(DemoMasteringConfig()).inject(MasteringPerformanceExporter)
    exporter.export(session, folder / 'five-solos-master.wav',
        settings=MasteringSettings(target_lufs=-17, compressor=LinkedCompressor(enabled=False)),
        video=folder / 'five-solos-chrome.mp4', preview=folder / 'five-solos-board.png',
        metadata=folder / 'five-solos-report.json', options=VideoOptions(fps=args.fps), preview_seconds=4)
    make_playback(folder)
    print(f'Published {folder / "five-solos-playback.mp4"}', flush=True)


if __name__ == '__main__':
    main()
