"""The narrowly scoped publisher validates transport before any release mutation."""
import hashlib
import io
import json
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
import zipfile
from scripts import publish_reed_bed_media as publisher


class MediaPublisherTests(unittest.TestCase):
    def fixture(self):
        content=b'Reviewed production-card publication.';out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as archive:archive.writestr('RIGHTS.txt',content)
        data=out.getvalue();ident=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest();digest=hashlib.sha256(data).hexdigest()
        plan=dict(bytes=len(data),sha256=digest,url='https://github.com/rl337/submediant/releases/download/media-reed-bed-card-v1/reed-bed-card-'+digest[:24]+'.zip',files={'RIGHTS.txt':dict(bytes=len(content),sha256=hashlib.sha256(content).hexdigest())})
        return data,ident,plan

    def test_exact_reconstruction_and_input_bounds(self):
        data,ident,plan=self.fixture();self.assertEqual(publisher.reconstruct([ident],plan,lambda _:data),data)
        self.assertEqual(publisher.chunk_ids(json.dumps([ident]),len(data)),[ident])
        for value in ('{}','["../bad"]','["'+'a'*40+'","'+'b'*40+'"]',' '*4097):
            with self.subTest(value=value[:50]),self.assertRaises(ValueError):publisher.chunk_ids(value,len(data))
        for wrong in (data[:-1],b'X'+data[1:]):
            with self.assertRaises(ValueError):publisher.reconstruct([ident],plan,lambda _:wrong)

    def test_bad_transport_or_member_pin_never_creates_release(self):
        data,ident,plan=self.fixture();calls=[]
        class Fake:
            def api(self,path,**kwargs):
                calls.append((path,kwargs));raise urllib.error.HTTPError(path,404,'missing',None,None)
            def blob(self,sha):return b'changed'
        with self.assertRaises(ValueError):publisher.publish(Fake(),[ident],plan,'a'*40,'b'*40)
        self.assertEqual(len(calls),1);self.assertNotIn('method',calls[0][1])
        changed={**plan,'files':{'RIGHTS.txt':dict(bytes=plan['files']['RIGHTS.txt']['bytes'],sha256='0'*64)}}
        with self.assertRaises(ValueError):publisher.reconstruct([ident],changed,lambda _:data)

    def test_verified_existing_asset_is_noop_and_conflict_fails(self):
        data,ident,plan=self.fixture();name=plan['url'].split('/')[-1]
        class Existing:
            def api(self,path,**kwargs):
                if path.startswith('/git/ref/'):return dict(object=dict(type='commit',sha='a'*40))
                if path.startswith('/contents/'):return dict(sha='b'*40)
                return dict(tag_name=publisher.TAG,target_commitish='a'*40,draft=False,prerelease=True,assets=[dict(name=name,size=plan['bytes'])])
            def blob(self,sha):raise AssertionError('Existing release must not depend on blob retention')
        with patch.object(publisher,'verify_public_asset') as verify:self.assertEqual(publisher.publish(Existing(),[ident],plan,'a'*40,'b'*40),'existing asset verified');verify.assert_called_once_with(plan)
        with patch.object(publisher,'verify_public_asset',side_effect=ValueError('changed')):
            with self.assertRaises(ValueError):publisher.publish(Existing(),[ident],plan,'a'*40,'b'*40)

    def test_authenticated_redirects_and_lookalike_destinations_rejected(self):
        github=publisher.GitHub('test-token')
        for url in ('http://api.github.com/repos/rl337/submediant/releases','https://api.github.com/repos/rl337/submediant-other/releases','https://api.github.com.evil.example/repos/rl337/submediant/releases','https://user@api.github.com/repos/rl337/submediant/releases'):
            with self.subTest(url=url),self.assertRaises(ValueError):github.request(url)
        request=urllib.request.Request('https://api.github.com/repos/rl337/submediant/releases',headers={'Authorization':'Bearer test-token'})
        with self.assertRaises(ValueError):publisher.NoRedirect().redirect_request(request,None,302,'redirect',{},'https://example.com/elsewhere')

    def test_public_asset_verification_supplies_no_authentication(self):
        data,ident,plan=self.fixture()
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def read(self,limit):return data[:limit]
        with patch.object(publisher.urllib.request,'urlopen',return_value=Response()) as opened:
            publisher.verify_public_asset(plan)
            self.assertEqual(opened.call_args.args,(plan['url'],))
            self.assertNotIn('headers',opened.call_args.kwargs)


if __name__=='__main__':unittest.main()
