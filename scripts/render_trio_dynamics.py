"""Author wider Thread of Dusk dynamics and replay frozen physical candidates."""
import argparse
import copy
import json
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from pyiv import get_injector
from scripts.check_string_trio import build_session, DATA
from scripts import luthier_source_inference_study as archive
from scripts.urmp_phrase_study import save, digest
from scripts.bowed_source_response_study import NativeProbe, SourceStudyConfig
from submediant.audio_component import BlockOptions
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_physics import definition
from submediant.bowed_source_response import SourceResponseModel
from submediant.component_model import identity
from submediant.equipment_studio import EquipmentStudio
from submediant.equipment_dsp import AcousticRoom, Mixer
from submediant.instrument_description import canonical_json
from submediant.performance_model import MusicalSong
from submediant.luthier_violin_candidate import ViolinCandidateConfig, ViolinKernelRenderer

ROOT = Path(__file__).resolve().parents[1]
SCORE = DATA / 'thread-of-dusk-dynamics.song.json'
PLAN = DATA / 'thread-of-dusk-dynamics.json'
read = lambda p: json.loads(p.read_text())


def author():
    original = read(DATA / 'thread-of-dusk.song.json')
    score = copy.deepcopy(original)
    plan = read(PLAN)
    score['title'] = 'Thread of Dusk / wide dynamics'
    frames_per_beat = score['sampleRate'] * 60 / score['tempoBpm']
    for part in score['parts']:
        settings = plan['parts'][part['id']]
        knots = np.asarray(settings['velocityContour'])
        groups = {}
        for note in part['notes']:
            beat = note['startFrame'] / frames_per_beat
            # Retain local accents around the separately authored phrase contour.
            target = np.interp(beat, knots[:, 0], knots[:, 1])
            note['velocity'] = round(float(np.clip(target + .25 * (note['velocity'] - .6), .12, .98)), 4)
            if note['bow']['excitation'] == 'arco':
                groups.setdefault(note['bow'].get('stroke', note['id']), []).append(note)
        for notes in groups.values():
            beat = min(n['startFrame'] for n in notes) / frames_per_beat
            solo = settings['solo'][0] <= beat < settings['solo'][1]
            ending = beat >= 92
            shape = plan['shapes']['ending' if ending else 'solo' if solo else 'support']
            for note in notes:
                note['bow']['amplitude'] = {'points': [dict(at=t, level=v) for t, v in shape]}
    # Only dynamics may change: no accidental pitch/timing/articulation edits.
    stripped = copy.deepcopy(score)
    stripped['title'] = original['title']
    for before, after in zip(original['parts'], stripped['parts']):
        for a, b in zip(before['notes'], after['notes']):
            b['velocity'] = a['velocity']
            b['bow'].pop('amplitude', None)
    assert stripped == original
    SCORE.write_text(json.dumps(score, indent=2)+'\n')
    base, _ = build_session()
    session = EquipmentStudio(base.studio).session(MusicalSong.load(SCORE), base.binding)
    print(json.dumps({d.definition.id: dict(notes=len(d.notes), velocity=[min(n.velocity for n in d.notes), max(n.velocity for n in d.notes)]) for d in session.plan.devices if d.notes}, indent=2))


class Tiny(SourceStudyConfig):
    def get_block_options(self):
        return BlockOptions(137)


def render(out):
    if out.exists():
        raise ValueError('Use a new output directory; preserve prior auditions')
    parent = ROOT / 'build/luthier-family-body-v5'
    violin = ROOT / 'build/luthier-violin-trio-v1'
    archive.verify(parent)
    archive.verify(violin)
    base, _ = build_session()
    session = EquipmentStudio(base.studio).session(MusicalSong.load(SCORE), base.binding)
    out.mkdir(parents=True)
    shutil.copyfile(SCORE, out / SCORE.name)
    shutil.copyfile(PLAN, out / PLAN.name)
    save(out / 'protocol.json', dict(scoreHash=digest(SCORE), planHash=digest(PLAN), parentHash=digest(parent/'complete.json'), violinHash=digest(violin/'complete.json'), code=archive.archive(out), method='Authored velocity and stroke-amplitude changes; frozen sources, kernels, gains and violin shelf. No fitting or post-body envelope. Original score replay precedes revised rendering.'))
    probe = NativeProbe()
    other = get_injector(Tiny()).inject(BowedInstrumentFactory)
    renderer = get_injector(ViolinCandidateConfig()).inject(ViolinKernelRenderer)
    frames = session.plan.output_frames + 96000
    stems, checks = {}, {}
    for family in ('violin', 'viola', 'cello'):
        folder = violin if family == 'violin' else parent/'candidates'/family
        candidate = read(folder/'candidate.json')
        kernel = np.load(folder/('kernel-0.85.npy' if family == 'violin' else 'kernel.npy'))
        planned = next(d for d in session.plan.devices if d.definition.id == family)
        d = definition(SourceResponseModel.parse(canonical_json(candidate['source'])), level=planned.definition.level.as_dsp_float())
        def body(notes):
            drive = probe.factory.create(d).process(notes, {}, frames).outputs['pitched'] * d.level.as_dsp_float()
            y = renderer.render(drive, kernel)[0] * candidate['recordingGain']
            if family == 'violin':
                y = signal.lfilter(candidate['shelf']['b'], candidate['shelf']['a'], y)
            return drive, y
        print('Checking original and rendering revised '+family, flush=True)
        previous = next(q for q in base.plan.devices if q.definition.id == family)
        _, replay = body(previous.notes)
        expected, sr = sf.read(parent/'trio'/f'{family}-raw.wav')
        assert sr == 24000
        np.testing.assert_allclose(replay[:len(expected)], expected, rtol=1e-7, atol=1e-9)
        drive, stems[family] = body(planned.notes)
        repeat = other.create(d).process(planned.notes, {}, frames).outputs['pitched'] * d.level.as_dsp_float()
        np.testing.assert_array_equal(drive, repeat)
        solo = read(PLAN)['parts'][family]['solo']
        windows = sorted({start for n in planned.notes if solo[0] <= n.start_frame/15000 < solo[1]
                          for start in range(n.start_frame+720, n.end_frame-3120, 2400)})
        def active_range(x):
            levels = np.asarray([20*np.log10(max(1e-12, np.sqrt(np.mean(x[s:s+2400]**2)))) for s in windows])
            low, high = np.percentile(levels, [10,90])
            return dict(p10Db=float(low), p90Db=float(high), rangeDb=float(high-low), windows=len(windows))
        checks[family] = dict(block137Exact=True, originalReplayMaxError=float(np.max(abs(replay[:len(expected)]-expected))), candidateHash=digest(folder/'candidate.json'), noteCount=len(planned.notes), soloActiveDynamics=dict(previous=active_range(replay), revised=active_range(stems[family])))
    expected_routes = {(p,'out',t,'in',1.) for p in stems for t in ('room','master')} | {('room','out','master','in',1.)}
    assert {(c.source.device,c.source.port,c.target.device,c.target.port,c.gain.as_dsp_float()) for c in session.studio.connections} == expected_routes
    dry = sum(stems.values())
    room = next(d.definition for d in session.plan.devices if d.definition.id == 'room')
    master = next(d.definition for d in session.plan.devices if d.definition.id == 'master')
    wet = AcousticRoom(room).process((), {'in': dry}, frames).outputs['out']
    audio = Mixer(master).process((), {'in': dry+wet}, frames).outputs['out']
    assert np.isfinite(audio).all() and np.max(abs(audio[-24000:])) < 1e-8
    end = max(session.plan.output_frames, int(np.flatnonzero(abs(audio)>1e-8)[-1])+2401)
    audio = audio[:end]
    # Shared gain also applied to the old mix for an honest listening comparison.
    old, sr = sf.read(parent/'trio/thread-of-dusk.wav')
    old /= read(parent/'trio/checks.json')['commonPlaybackGain']
    peak = max(float(np.max(abs(signal.resample_poly(x,4,1)))) for x in (audio, old))
    gain = min(1., .9/peak)
    sf.write(out/'thread-of-dusk-dynamics.wav', audio*gain, 24000, subtype='PCM_24')
    sf.write(out/'previous-common-gain.wav', old*gain, sr, subtype='PCM_24')
    for family, x in stems.items():
        sf.write(out/f'{family}.wav', x[:end]*gain, 24000, subtype='FLOAT')
    save(out/'checks.json', dict(families=checks, performanceIdentity=identity(tuple((d.definition.id,d.notes) for d in session.plan.devices)), commonPlaybackGain=gain, truePeakAfterGain=peak*gain, seconds=end/24000, caveat='Original replay compares against float32 archived stems. Previous mix reconstructed from PCM24; comparison is not a new bit-exact baseline. Frozen instrument limitations remain.'))
    archive.finish(out)
    archive.verify(out)
    print(out/'thread-of-dusk-dynamics.wav', flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('author')
    sub.add_parser('render').add_argument('output', type=Path)
    args = parser.parse_args(argv)
    if args.command == 'author':
        author()
    else:
        render(args.output.resolve())


if __name__ == '__main__':
    main()
