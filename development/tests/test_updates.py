from pathlib import Path
import sys,unittest,tempfile,io,hashlib,zipfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_updates as u

class Updates(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        self.url=u.HOME+'/releases/download/v8.2.4/'+u.ASSET
        raw=io.BytesIO()
        with zipfile.ZipFile(raw,'w') as z:z.writestr('OrbitPad/OrbitPad.exe',b'dummy')
        self.data=raw.getvalue()
        self.asset=dict(name=u.ASSET,digest='sha256:'+hashlib.sha256(self.data).hexdigest(),
                        size=len(self.data),browser_download_url=self.url)
        self.doc=dict(tag_name='v8.2.4',assets=[self.asset])
    def test_version(self):
        for key in ('draft','prerelease'):
            self.assertIsNone(u.release(dict(self.doc,**{key:True})))
        for v in ['v0.1.1',u.VERSION]:self.assertIsNone(u.release(dict(self.doc,tag_name=v)))
        self.assertRaises(ValueError,u.version,'../9.0.1')
        self.asset['browser_download_url']='https://example.com/fake.zip'
        self.assertRaises(ValueError,u.release,self.doc)
    def fake(self,*args,**kw):
        r=io.BytesIO(self.data)
        r.geturl=lambda:self.url
        return r
    def test_download(self):
        with patch.object(u,'urlopen',self.fake):
            v=u.stage(self.base,u.release(self.doc))
            self.assertEqual(u.exe(self.base,v).read_bytes(),b'dummy')
            self.assertFalse((self.base/'data/active-version').exists())
    def test_corrupt(self):
        with patch.object(u,'urlopen',self.fake):
            self.data=self.data[:-1]+b'!'
            self.assertRaises(ValueError,u.stage,self.base,u.release(self.doc))
        self.assertFalse(u.exe(self.base,'8.2.4').exists())
    def test_bad_path(self):
        for name in ['OrbitPad/../other','OrbitPad/C:/file','other/exe']:
            raw=io.BytesIO()
            with zipfile.ZipFile(raw,'w') as z:
                z.writestr('OrbitPad/OrbitPad.exe',b'dummy')
                z.writestr(name,b'')
            self.assertRaises(ValueError,u.unpack,raw,self.base)
    def test_offline(self):
        with patch.object(u,'urlopen',side_effect=TimeoutError):
            self.assertRaises(TimeoutError,u.latest)
            self.assertFalse(u.redirect(self.base))

    def test_rate_limited(self):
        import json
        from urllib.error import HTTPError
        response=io.BytesIO(json.dumps(self.doc).encode())
        response.geturl=lambda:'https://release-assets.githubusercontent.com/manifest'
        with patch.object(u,'urlopen',side_effect=[HTTPError(u.API,403,'rate limit',{},None),response]):
            self.assertEqual(u.latest()[0],'8.2.4')
