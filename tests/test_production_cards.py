"""Stable production identity, frozen evidence and verified publication media."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

try:
    from scripts import build_production_card_assets as cards
except ImportError:
    cards=None


@unittest.skipIf(cards is None,'Production-card assets require the docs extra')
class ProductionCardTests(unittest.TestCase):
    def test_official_identity_retains_original_score(self):
        card=cards.load(cards.CARD)
        provenance=cards.load(cards.EXAMPLE/'provenance.json')
        score=cards.load(cards.EXAMPLE/'data/composition.json')
        self.assertEqual(card['title'],provenance['title'])
        self.assertEqual(card['title'],'Riverbed Resonance')
        self.assertEqual(card['productionId'],'riverbed-001')
        self.assertEqual(card['permalink'],'https://rl337.org/submediant/production-cards/riverbed-resonance.html')
        self.assertEqual(score['title'],'Cave of Small Hours')
        self.assertEqual(cards.digest(cards.EXAMPLE/'data/composition.json'),provenance['originalCompositionSha256'])
        self.assertEqual(card['musicSeconds']+sum(card['creditSeconds'].values()),226)
        for clip in card['clips']:
            self.assertGreater(clip['durationSeconds'],0)
            self.assertLessEqual(clip['startSeconds']+clip['durationSeconds'],216)

    def test_permalink_and_anchors_are_in_retained_inventory(self):
        inventory=cards.load(cards.ROOT/'tests/fixtures/documentation-urls.json')
        self.assertIn('riverbed-resonance',inventory['production-cards/riverbed-resonance.html'])
        self.assertIn('production-cards',inventory['production-cards/index.html'])
        self.assertIn('riverbed-production',inventory['foley.html'])

    def test_qr_keeps_four_white_quiet_zone_modules(self):
        from PIL import Image
        base=cards.ROOT/'build';base.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base,prefix='qr-test-') as temp:
            folder=Path(temp);card=cards.load(cards.CARD)
            metadata=cards.qr_assets(card['permalink'],folder)
            self.assertEqual(metadata['payload'],card['permalink'])
            self.assertEqual(metadata['quietZoneModules'],4)
            self.assertEqual(metadata['errorCorrection'],'Q')
            with Image.open(folder/'production-qr.png') as image:
                image=image.convert('L');border=metadata['quietZoneModules']*metadata['boxPixels']
                self.assertEqual(image.size,((metadata['modules']+8)*8,)*2)
                self.assertEqual(image.crop((0,0,image.width,border)).getextrema(),(255,255))
                self.assertEqual(image.crop((0,0,border,image.height)).getextrema(),(255,255))
            self.assertTrue((folder/'production-qr.svg').is_file())

    def test_cache_reuses_verified_assets_and_rejects_corruption(self):
        base=cards.ROOT/'build';base.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base,prefix='card-cache-test-') as temp:
            def build(folder,inputs,runtime):
                (folder/'asset.txt').write_text('original')
                cards.write_json(folder/'manifest.json',dict(files={'asset.txt':dict(sha256=cards.digest(folder/'asset.txt'))}))
            with patch.object(cards,'BASE',Path(temp)),patch.object(cards,'fingerprint',return_value=('key',{},{})),patch.object(cards,'build',side_effect=build) as producer:
                first=cards.prepare();second=cards.prepare()
                self.assertEqual(first,second);self.assertEqual(producer.call_count,1)
                (Path(temp)/'cache/key/asset.txt').write_text('changed')
                with self.assertRaisesRegex(ValueError,'Cached production media changed'):
                    cards.prepare()
