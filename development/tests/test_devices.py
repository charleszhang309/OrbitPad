"""No real HID I/O. FakeUSB implements just the six allowlisted VIA commands."""
import sys,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_devices as d,pad_via as v,pad_profiles as pf,pad_routes as r

class FakeUSB:
    def __init__(self):
        self.state={}
        self.calls=[]
        self.fail=0
        self.writes=0
        self.version=13
    def write(self,data):
        assert len(data)==33 and data[0]==0
        self.reply=b=bytearray(data[1:])
        cmd,l,row,col=b[:4]
        self.calls.append(cmd)
        assert cmd in (1,17,4,5,20,21)
        if cmd==1:b[2]=self.version
        elif cmd==17:b[1]=2
        else:
            key=f'{l},'+('e' if cmd>=20 else '')+f'{row},{col}'
            if cmd in (5,21):
                self.writes+=1
                self.state[key]=int.from_bytes(b[4:6],'big')
                if self.fail==self.writes:b[0]=255
            else:b[4:6]=self.state.get(key,4 if cmd==4 else 169).to_bytes(2,'big')
        return 33
    def read(self,*args):return self.reply

def endpoint(uid='a'):
    return dict(id=uid,paths=[d.fingerprint('path'+uid)])

class Devices(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        cfg=patch.object(pf,'CONFIG',Path(temp.name)/'pad.json')
        cfg.start();self.addCleanup(cfg.stop)
        self.p=v.parse(Path(v.__file__).with_name('via-demo.json').read_bytes())
        self.h=FakeUSB()
        self.link=d.Link(self.h)
        self.snap=self.link.read(self.p)
        self.plan=d.compile_plan(self.p,{0:'启动',2:'9'},self.snap,1,'e0')
    def apply(self,uid='a'):
        d.transfer(self.link,self.p,endpoint(uid),self.snap,self.plan)
    def test_restore(self):
        self.apply()
        self.assertEqual(self.link.read(self.p)['map'],self.snap['map']|self.plan['changes'])
        self.assertEqual(len(r.routes()),1)
        d.transfer(self.link,self.p,endpoint(),restore=True)
        self.assertEqual(self.link.read(self.p),self.snap)
        self.assertFalse(r.routes())
        self.assertEqual(len(list((d.folder()/'backups').glob('*.json'))),1)
    def test_bad_ack_rollback(self):
        self.h.fail=2
        with self.assertRaisesRegex(IOError,'已校验回退'):self.apply()
        self.assertEqual(self.link.read(self.p),self.snap)
        self.assertFalse(r.routes())
    def test_stale_preview(self):
        self.h.state['1,1,1']=23
        self.assertRaises(ValueError,self.apply)
        self.assertEqual(self.h.writes,0)
    def test_drift(self):
        self.apply()
        self.h.state['1,1,1']=23
        self.assertRaises(ValueError,d.transfer,self.link,self.p,endpoint(),restore=True)
        self.assertEqual(self.h.state['1,1,1'],23)
    def test_refusal(self):
        self.h.version=8
        self.assertRaises(ValueError,self.link.read,self.p)
        for value in (0,1,0x424a,0x5c00):
            self.snap['map']['0,0,0']=value
            self.assertRaises(ValueError,d.compile_plan,self.p,{0:'启动'},self.snap)
        self.assertRaises(ValueError,d.compile_plan,self.p,{0:'9'},self.snap)
    def test_separate(self):
        self.apply()
        second=d.Link(FakeUSB())
        d.transfer(second,self.p,endpoint('b'),self.snap,self.plan)
        self.assertEqual(len(r.routes()),2)
        d.transfer(second,self.p,endpoint('b'),restore=True)
        self.assertEqual(list(r.routes()),endpoint()['paths'])
    def test_raw_filter(self):
        import pad_win as win
        self.apply()
        router=win.Router()
        self.assertTrue(router.accept('PathA'))
        self.assertFalse(router.accept('pathb'))
        router.pad('pathb','F13',False)
        self.assertTrue(router.q.empty())
        router.pad('patha','F13',False)
        self.assertEqual(router.q.get()[1][0],'a')
    def test_gestures(self):
        g=r.Gesture()
        def tap(uid,start,length=.05,mode=1,active=False,name='F13'):
            return [a[1] for up in [False,True] for a in g.feed(uid,dict(self.plan,gesture=mode),name,up,(2,3),1,start+up*length,active)]
        self.assertEqual(tap('a',0),[])
        self.assertEqual(tap('b',.1),[])
        self.assertEqual(tap('a',.2),['启动'])
        self.assertEqual(g.tick(.6)[0][:2],('b','还原'))
        self.assertEqual(tap('a',1,mode=2),['还原'])
        self.assertEqual(tap('a',2,.6,2),['启动'])
        self.assertEqual(tap('a',3,mode=0),['启动'])
        self.assertEqual(tap('a',4,active=True),['启动'])
    def test_wrong_window(self):
        import pad_win as win
        c=Mock();c.router.generation=1;c.visible=False
        c.router.excluded.return_value=False
        with patch.object(win,'foreground',return_value=(1,2)):
            r.dispatch(c,('a','启动',4,(2,3),1,0))
            c.open.assert_not_called()
            r.dispatch(c,('a','启动',4,(1,2),1,0))
            c.open.assert_called_once_with((1,2),'a')
            c.router.excluded.return_value=True
            r.dispatch(c,('a','启动',4,(1,2),1,0))
            c.open.assert_called_once_with((1,2),'a')
    def test_compact(self):
        g=r.Gesture()
        plan=d.compile_plan(self.p,{0:'启动',1:'+',2:'Enter'},self.snap)
        for name,expect in [('F14','*'),('F15','0')]:
            g.feed('a',plan,name,False,(2,3),1,0,True)
            self.assertEqual(g.feed('a',plan,name,True,(2,3),1,.6,True)[0][1],expect)
    def test_same_model(self):
        rows=[dict(path=i.encode(),usage_page=0xff60 if i.startswith('v') else 1,usage=97 if i.startswith('v') else 6) for i in ['v1','v2','k1','k2']]
        with patch('hid.enumerate',return_value=rows),patch.object(d,'container',side_effect=lambda path:path[1:]):
            self.assertEqual([a['paths'] for a in d.endpoints(self.p)],[[d.fingerprint('k1')],[d.fingerprint('k2')]])
        with patch('hid.enumerate',return_value=rows),patch.object(d,'container',return_value=b'x'):
            self.assertFalse(d.endpoints(self.p))

    def test_disconnect_recover(self):
        original=self.h.write
        def unplug(data):
            if self.h.writes>=1:raise IOError('unplug')
            return original(data)
        with patch.object(self.h,'write',side_effect=unplug):
            with self.assertRaisesRegex(IOError,'恢复未完成'):self.apply()
        self.assertFalse(r.routes())
        d.transfer(self.link,self.p,endpoint(),restore=True)
        self.assertEqual(self.link.read(self.p),self.snap)
    def test_menu_ownership(self):
        import pad_win as win
        c=Mock();c.router.generation=2;c.router.owner='a';c.router.menu=1;c.visible=True
        with patch.object(win,'foreground',return_value=(1,2)):
            for uid in ('a','b'):
                r.dispatch(c,(uid,'+',4,(1,2),2,0))
                r.dispatch(c,(uid,'*',4,(1,2),2,0))
            c.pad.assert_called_once_with('+')
            c.router.q.put.assert_called_once_with(('ring',(1,2)))
    def test_uwu_ignored(self):
        import pad_win as win
        self.apply()
        router=win.Router()
        for path in ('HID#VID_31E3&PID_1512','HID#VID_0001&PID_1234'):
            self.assertFalse(router.accept(path))
            router.pad(path,'F13',False)
        self.assertTrue(router.q.empty())
