"""Authored VM demo, bounded cost measurement, and legacy pin acceptance.

Run through ``python3 scripts/instrument_study.py vm SUBCOMMAND``.
No reference recordings or fitted mallet profiles are used by this demo.
"""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import struct
import time

import numpy as np

from submediant.modal_synthesis import lower_damped_mode
from submediant.song_model import SongData, encode_node, ModalNode
from submediant.studio import Studio, StudioDefinition
from submediant.wiggle_vm import _plan, normalize_recipe, render_recipe
from submediant.wire_format import MODAL_ENGINE, RATE, canonical_hash

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'build/wiggle-modal'


def save(name, data):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT/name
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    print(path, flush=True)


def mode_wire(lowered):
    node = ModalNode('bar', {'in':'strike'}, [lowered.mode], 900)
    return encode_node(node)['params']['modes'][0]


def strike_recipe(pitch):
    fundamental = 440*2**((pitch-69)/12)
    # Authored ratios/decays, not measurements or the frozen fitted profile.
    authored = [(1., .6, .18), (2.76, .3, .08), (5.4, .18, .04)]
    lowered = [lower_damped_mode(fundamental*ratio, t60, gain)
               for ratio, t60, gain in authored if fundamental*ratio < RATE/2]
    recipe = normalize_recipe(dict(version=1, engine=MODAL_ENGINE, kind='sound', output='bar', nodes=[
        dict(id='strike', op='impulse', params={'amplitudeMilli':800}, inputs={}),
        dict(id='bar', op='modal', params=dict(modes=[mode_wire(m) for m in lowered], tailMs=900),
             inputs={'in':'strike'})]))
    return recipe, [asdict(m) for m in lowered]


def wave_bytes(samples):
    data = np.asarray(samples, dtype='<i2').tobytes()
    return struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', 36+len(data), b'WAVE', b'fmt ',
                       16, 1, 1, RATE, RATE*2, 2, 16, b'data', len(data))+data


def demo():
    assets = []; events = []; provenance = []; frames = 0; responses = []
    for index, pitch in enumerate((72,76,79,84)):
        recipe, lowering = strike_recipe(pitch)
        manifest = dict(id=f'bar-{pitch}', kind='Wiggle', schemaVersion=2, rendererVersion=MODAL_ENGINE,
                        recipe=recipe, recipeHash=canonical_hash(recipe))
        assets.append(dict(manifest, manifestHash=canonical_hash(manifest)))
        offset = index*9600; response = render_recipe(recipe); responses.append((offset,response))
        frames = max(frames, offset+len(response))
        events.append(dict(bus='music', bundle='bars', rootId=manifest['id'], offsetFrames=offset,
                           trimStartFrames=0, trimEndFrames=None, gainMode='ratio', gain=.8))
        provenance.append(dict(pitch=pitch, lowering=lowering))
    expected = np.zeros(frames, dtype=np.int32)
    for offset, response in responses:
        expected[offset:offset+len(response)] += np.floor(response*.8+.5).astype(np.int32)
    room = normalize_recipe(dict(version=1, engine='wiggle-vm-v1', kind='filter', output='dry', nodes=[
        dict(id='dry', op='input', params=dict(name='dry', maxDurationMs=1000), inputs={})]))
    sequence = dict(format='submediant.wiggle-sequence', version=1, sampleRate=RATE,
        title='Authored modal VM capability demo', frames=frames, outputFrames=frames,
        assets={'bars':assets}, events=events, drumGain=1, masterGain=1, roomRecipe=room,
        roomWindowFrames=24000, roomPrerollFrames=0, expectedWavSha256=sha256(wave_bytes(expected)).hexdigest())
    session = Studio(StudioDefinition.load(ROOT/'studios/modal.studio.json')).session(SongData.from_dict(sequence))
    started = time.perf_counter(); rendered = session.render_audio(); seconds = time.perf_counter()-started
    assert rendered == wave_bytes(expected)
    assert session.render_audio() == rendered
    save('demo.sequence.json', sequence)
    (OUTPUT/'demo.wav').write_bytes(rendered)
    save('demo.report.json', dict(engine=MODAL_ENGINE, wav_sha256=sha256(rendered).hexdigest(),
        frames=frames, render_seconds=seconds, repeated_render_identical=True,
        authored_not_fitted=True, lowering=provenance))


def benchmark():
    representative, _ = strike_recipe(72)
    modes = [mode_wire(lower_damped_mode(250+50*i, .5, .005)) for i in range(32)]
    # 238800 * (1 + 33 + 33) = 15,999,600 of the 16m shared work budget.
    near_limit = dict(version=1, engine=MODAL_ENGINE, kind='sound', output='second', nodes=[
        dict(id='strike', op='impulse', params={'durationMs':9950}, inputs={}),
        dict(id='first', op='modal', params=dict(modes=modes, tailMs=0), inputs={'in':'strike'}),
        dict(id='second', op='modal', params=dict(modes=modes, tailMs=0), inputs={'in':'first'})])
    results = []
    for name, recipe in (('representative-three-mode-strike',representative), ('near-work-limit',near_limit)):
        budget = [0,0]; plan = _plan(recipe, {}, {}, budget)
        started = time.perf_counter(); samples = render_recipe(recipe); seconds = time.perf_counter()-started
        result = dict(case=name, frames=plan.frames, charged_work=budget[1], seconds=seconds,
                      peak=int(np.max(np.abs(samples))), pcm_sha256=sha256(samples.astype('<i2').tobytes()).hexdigest())
        results.append(result); print(json.dumps(result), flush=True)
    save('benchmark.json', results)


def legacy_check():
    studio = Studio(StudioDefinition.load(ROOT/'studios/wiggle.studio.json'))
    from submediant.album import perform_album

    album_dir = OUTPUT/'legacy-album'
    album_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    tracks = []
    for name, relative in (
        ('zigzag-fill', 'tests/fixtures/zigzag-fill.sequence.json'),
        ('tabletop', 'examples/tabletop.sequence.json'),
    ):
        source = (ROOT/relative).read_bytes()
        song = SongData.from_json(source)
        rendered = studio.session(song).render_audio()
        assert sha256(rendered).hexdigest() == song.expected_wav_sha256
        results[name] = song.expected_wav_sha256
        (album_dir/(name+'.json')).write_bytes(source)
        tracks.append(dict(id=name, slot=f'A{len(tracks)+1}', sequence=name+'.json',
                           sequenceSha256=sha256(source).hexdigest(), wavSha256=song.expected_wav_sha256,
                           frameCount=song.output_frames, sideStartFrame=0))
    gap = 1200
    tracks[1]['sideStartFrame'] = tracks[0]['frameCount'] + gap
    tracks.append(dict(tracks[0], id='zigzag-reprise', slot='B1'))
    sides = {'A': {'trackIds': ['zigzag-fill','tabletop'],
                   'frames': sum(t['frameCount'] for t in tracks[:2]) + gap},
             'B': {'trackIds': ['zigzag-reprise'], 'frames': tracks[0]['frameCount']}}
    index = album_dir/'album.json'
    index.write_text(json.dumps(dict(format='submediant.wiggle-album',version=1,sampleRate=RATE,
                                     interTrackGapFrames=gap, tracks=tracks,sides=sides), indent=2)+'\n')
    album = perform_album(index, studio=studio)
    save('legacy-verification.json', dict(tracks=results,side_frames={k:v.frames for k,v in album.sides.items()}))


def run(action):
    if action == 'demo': demo()
    elif action == 'benchmark': benchmark()
    elif action == 'legacy-check': legacy_check()
    else: raise ValueError('Unknown modal VM study action')
