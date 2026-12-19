"""Pinned publication media fail closed without a private checkout or network."""
from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
import wave
import zipfile
from scripts import build_reed_bed_card_assets as cards
try:
    from PIL import Image
except ImportError:
    Image=None


@unittest.skipIf(Image is None,'Published card media require the docs/Pillow extra')
class PublishedCardMediaTests(unittest.TestCase):
    def payload(self):
        audio=io.BytesIO()
        with wave.open(audio,'wb') as stream:
            stream.setnchannels(2);stream.setsampwidth(2);stream.setframerate(24000);stream.writeframes(bytes(2400*4))
        image=io.BytesIO();Image.new('RGB',(2,2),'white').save(image,format='PNG')
        return {'clip.wav':audio.getvalue(),'chart.png':image.getvalue(),'RIGHTS.txt':b'Richard Lee; selected publication only.'}

    def archive(self,payload,extra=None,symlink=None):
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for name,content in payload.items():
                info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=((stat.S_IFLNK if name==symlink else stat.S_IFREG)|0o644)<<16
                archive.writestr(info,content)
            if extra:archive.writestr(extra,b'not declared')
        return data.getvalue()

    def plan(self,payload,data):
        digest=sha256(data).hexdigest()
        return dict(schema='submediant.published-card-media/1',url='https://github.com/rl337/submediant/releases/download/media-test/reed-bed-card-'+digest[:24]+'.zip',sha256=digest,bytes=len(data),files={name:dict(bytes=len(content),sha256=sha256(content).hexdigest()) for name,content in payload.items()})

    def test_clean_and_warm_cache_verify_media_without_refetch(self):
        payload=self.payload();data=self.archive(payload);plan=self.plan(payload,data);calls=[]
        with tempfile.TemporaryDirectory() as tmp:
            def fetch(value):calls.append(value['url']);return data
            first=cards.cached_media(plan,Path(tmp),fetch);second=cards.cached_media(plan,Path(tmp),fetch)
            self.assertEqual(first,second);self.assertEqual(len(calls),1)
            for name,content in payload.items():self.assertEqual((first/name).read_bytes(),content)

    def test_corrupted_archive_or_payload_never_satisfies_warm_cache(self):
        for member in ('archive','clip.wav','symlink'):
            with self.subTest(member=member),tempfile.TemporaryDirectory() as tmp:
                payload=self.payload();data=self.archive(payload);plan=self.plan(payload,data);cache=cards.cached_media(plan,Path(tmp),lambda _:data)
                if member=='symlink':
                    outside=Path(tmp)/'outside.wav';outside.write_bytes(payload['clip.wav']);(cache/'clip.wav').unlink();(cache/'clip.wav').symlink_to(outside)
                else:
                    target=Path(tmp)/(plan['sha256']+'.zip') if member=='archive' else cache/member;target.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError,'changed|inventory'):cards.cached_media(plan,Path(tmp),lambda _:self.fail('refetched corrupt cache'))

    def test_bad_download_and_incomplete_cache_fail_closed(self):
        payload=self.payload();data=self.archive(payload);plan=self.plan(payload,data)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'differs from pin'):cards.cached_media(plan,Path(tmp),lambda _:data+b'changed')
            (Path(tmp)/plan['sha256']).mkdir()
            with self.assertRaisesRegex(ValueError,'inventory'):cards.cached_media(plan,Path(tmp),lambda _:self.fail('refetched incomplete cache'))

    def test_traversal_absolute_drive_symlink_duplicate_missing_and_extra_rejected(self):
        payload=self.payload()
        for extra in ('../escape.wav','/absolute.wav','C:/escape.wav','folder\\escape.wav','extra.txt','clip.wav'):
            with self.subTest(extra=extra),tempfile.TemporaryDirectory() as tmp:
                import warnings
                with warnings.catch_warnings():warnings.simplefilter('ignore',UserWarning);data=self.archive(payload,extra=extra)
                with self.assertRaisesRegex(ValueError,'archive members'):cards.cached_media(self.plan(payload,data),Path(tmp),lambda _:data)
                self.assertFalse((Path(tmp)/sha256(data).hexdigest()).exists())
        for data in (self.archive(payload,symlink='clip.wav'),self.archive({'clip.wav':payload['clip.wav']})):
            with tempfile.TemporaryDirectory() as tmp,self.assertRaises(ValueError):cards.cached_media(self.plan(payload,data),Path(tmp),lambda _:data)

    def test_bounds_format_and_private_locator_checks(self):
        payload=self.payload();data=self.archive(payload);plan=self.plan(payload,data)
        for change in (dict(bytes=cards.MAX_BYTES+1),dict(bytes=True),dict(url='https://example.com/latest.zip'),dict(files={'../escape.wav':plan['files']['clip.wav']})):
            with self.subTest(change=change),self.assertRaises(ValueError):cards.validate_plan({**plan,**change})
        with self.assertRaises(ValueError):cards.validate_media('summary.json',json.dumps({'path':'/Users/private/source'}).encode())
        bad=io.BytesIO()
        with wave.open(bad,'wb') as stream:stream.setnchannels(4);stream.setsampwidth(2);stream.setframerate(24000);stream.writeframes(bytes(8))
        with self.assertRaises(ValueError):cards.validate_media('clip.wav',bad.getvalue())
        with self.assertRaises(ValueError):cards.validate_media('chart.png',b'not an image')

    def test_public_declaration_has_distinct_identity_and_no_private_graph(self):
        descriptor=cards.load(cards.PROJECT/'production-project.json');plan=cards.validate_plan(cards.load(cards.PROJECT/'media-release.json'))
        self.assertEqual(descriptor['edition'],'score-closeout-card-publication-v1');self.assertEqual(descriptor['edition'],plan['edition'])
        self.assertEqual(descriptor['artifacts'],[]);self.assertEqual(descriptor['handoffs'],[]);self.assertEqual(descriptor['dependencies'],[])
        self.assertEqual(descriptor['card']['permalink'],'https://rl337.org/submediant/production-cards/reed-bed.html')
        for value in ('/Users/','/home/','local-music/'):self.assertNotIn(value,json.dumps(descriptor))


if __name__=='__main__':unittest.main()
