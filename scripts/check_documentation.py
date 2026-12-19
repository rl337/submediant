"""Build public docs and verify retained URLs and the exact published PCM examples.

Run from a checkout with the docs extra installed. Outputs remain under build/.
This command does not require FFmpeg or install any packages.
"""
from collections import Counter
from html.parser import HTMLParser
import inspect
import io
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
from time import perf_counter
from urllib.parse import unquote, urlsplit
import wave

import numpy as np
import submediant

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / 'build/docs/html'
BASE = 'https://rl337.org/submediant/'


class Targets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids[attrs['id']] += 1
        if tag == 'a' and 'href' in attrs:
            self.links.append(attrs['href'])


def check_urls():
    inventory = json.loads((ROOT / 'tests/fixtures/documentation-urls.json').read_text())
    pages = {}
    for page, anchors in inventory.items():
        path = HTML / page
        assert path.is_file(), f'Missing published page: {page}'
        parsed = Targets()
        parsed.feed(path.read_text())
        pages[page] = parsed
        assert len(anchors) == len(set(anchors)), f'Duplicate inventory entry: {page}'
        for anchor in anchors:
            assert parsed.ids[anchor] == 1, f'Missing/duplicate published target: {page}#{anchor}'
    api = pages['api.html']
    for name in submediant.__all__:
        assert api.ids[f'submediant.{name}'] == 1, f'Undocumented/duplicate root export: {name}'
        obj = getattr(submediant, name)
        assert inspect.getdoc(obj), f'Missing public docstring: {name}'
    for link in pages['documentation-links.html'].links:
        if not link.startswith(BASE):
            continue
        target = urlsplit(link[len(BASE):])
        page = target.path or 'index.html'
        assert page in pages, f'Citation page missing from inventory: {link}'
        if target.fragment:
            assert unquote(target.fragment) in inventory[page], f'Uninventoried citation: {link}'
    print(f'Preserved {sum(map(len, inventory.values()))} anchors on {len(pages)} pages; '
          f'documented {len(submediant.__all__)} root exports')


def check_examples():
    examples = ROOT / 'docs/sphinx/examples'
    cases = (
        ('compose_pcm.py', '<i2', None, 'three-strikes.wav'),
        ('recipe_pcm.py', 'int32', 2400, 'tone.wav'),
        ('replay_pcm.py', '<i2', None, None),
    )
    for filename, dtype, frames, wav_file in cases:
        namespace = runpy.run_path(str(examples / filename))
        result = namespace['main']()
        pcm = result[0] if isinstance(result, tuple) else result
        wav_bytes = (ROOT / 'build/python-api' / wav_file).read_bytes() if wav_file else result[1]
        assert isinstance(pcm, np.ndarray) and pcm.ndim == 1, filename
        assert pcm.dtype == np.dtype(dtype) and len(pcm) > 0 and np.any(pcm), filename
        assert -32768 <= pcm.min() <= pcm.max() <= 32767, filename
        if frames is not None:
            assert len(pcm) == frames, filename
        with wave.open(io.BytesIO(wav_bytes), 'rb') as wav:
            assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 24_000), filename
            assert wav.getnframes() == len(pcm), filename
            decoded = np.frombuffer(wav.readframes(wav.getnframes()), dtype='<i2')
        np.testing.assert_array_equal(decoded, pcm, err_msg=filename)
        print(f'Checked published example: {filename}')


def check_cli():
    reference = (ROOT / 'docs/sphinx/cli.rst').read_text()
    for command in ('audio', 'video', 'album'):
        result = subprocess.run([sys.executable, '-m', 'submediant', command, '--help'],
                                capture_output=True, text=True, check=True, cwd=ROOT)
        # Every parser option must appear in the human-written reference.
        for option in set(re.findall(r'--[a-z][a-z-]*', result.stdout)):
            assert option in reference, f'CLI option absent from reference: {command} {option}'
    # The descriptor-loading example is planned without rendering the long demo.
    from submediant import EquipmentStudio, EquipmentStudioDefinition, MusicalSong, PerformanceBinding
    root = ROOT / 'examples/performance/xylophone-trio'
    studio = EquipmentStudio(EquipmentStudioDefinition.load(root / 'hardrubber.equipment.json'))
    studio.session(MusicalSong.load(root / 'song.json'), PerformanceBinding.load(root / 'binding.json'))
    print('Checked CLI help coverage and descriptor-loading example')


def check_production_cards():
    """Validate local audio URLs, accessibility and copied PCM at the published path."""
    page=HTML/'production-cards/riverbed-resonance.html'
    class Audio(HTMLParser):
        def __init__(self):
            super().__init__();self.items=[];self.links=[]
        def handle_starttag(self,tag,attributes):
            attrs=dict(attributes)
            if tag=='audio':self.items.append(attrs)
            if tag=='a':self.links.append(attrs.get('href',''))
    parsed=Audio();parsed.feed(page.read_text())
    manifest=json.loads((HTML/'_static/production-cards/riverbed-resonance/manifest.json').read_text())
    expected={clip['path']:clip for clip in manifest['clips']}
    assert len(parsed.items)==len(expected)==9
    assert 'production-media-verification' in page.read_text()
    if not manifest['exactReferenceSourceMatch']:
        assert 'not numerically verified against the reference audio' in page.read_text()
    for attrs in parsed.items:
        assert 'controls' in attrs and 'autoplay' not in attrs
        assert attrs.get('preload')=='none' and attrs.get('aria-label')
        source=attrs['src'];assert source in parsed.links
        path=(page.parent/source).resolve()
        assert path.is_relative_to(HTML.resolve()) and path.is_file()
        clip=expected[path.name]
        with wave.open(str(path)) as wav:
            assert wav.getframerate()==24000 and wav.getsampwidth()==2
            assert wav.getnframes()==round(clip['durationSeconds']*24000)
    print('Checked 9 inline production audio examples, controls, durations and download links')


def main():
    started = perf_counter()
    declarations = runpy.run_path(str(ROOT / 'scripts/luthier_documentation.py'))
    declarations['generate']()
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests',
                    '-p', 'test_documentation_examples.py'], check=True, cwd=ROOT)
    # Remove stale pages/source assets so this directory is the exact artifact.
    if HTML.exists():
        shutil.rmtree(HTML)
    gallery = runpy.run_path(str(ROOT / 'docs/sphinx/examples/render_components.py'))
    output = ROOT / 'build/docs/components'
    manifest = gallery['main'](output)
    previews = runpy.run_path(str(ROOT / 'docs/sphinx/examples/preview_piano_rooms.py'))
    from PIL import Image
    for filename in previews['main'](output):
        with Image.open(output / filename) as image:
            manifest.append(dict(file=filename, size=image.size))
    cards = runpy.run_path(str(ROOT / 'scripts/build_production_card_assets.py'))
    card_media = cards['prepare']()
    cards['prepare_project_card'](card_media)
    reed_bed = runpy.run_path(str(ROOT / 'scripts/build_reed_bed_card_assets.py'))
    reed_bed_card = reed_bed['prepare']()
    subprocess.run([sys.executable, '-m', 'sphinx', '-E', '-a', '-W', '--keep-going',
                    '-b', 'html', 'docs/sphinx', str(HTML)], check=True, cwd=ROOT)
    cards['publish'](card_media, HTML)
    reed_bed['publish'](reed_bed_card, HTML)
    reed_bed['check_published'](HTML)
    check_production_cards()
    check_urls()
    for entry in manifest:
        path = HTML / '_images' / entry['file']
        assert path.is_file(), f'Gallery image was not published: {path}'
        with Image.open(path) as image:
            assert image.size == tuple(entry['size']) and min(image.size) > 0, path
    print(f'Checked {len(manifest)} published component images')
    wav = tuple((HTML / '_downloads').glob('*/grand-piano.wav'))
    assert len(wav) == 1 and wav[0].read_bytes() == (output / 'grand-piano.wav').read_bytes()
    subprocess.run([sys.executable, '-m', 'sphinx', '-W', '-b', 'doctest',
                    'docs/sphinx', 'build/docs/doctest'], check=True, cwd=ROOT)
    check_cli()
    check_examples()
    print(f'Documentation checks passed in {perf_counter() - started:.1f}s')


if __name__ == '__main__':
    main()
