import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_center as pc,pad_profiles as pf,pad_win as win,pad_wheel as wheel,inputs
class Studio(unittest.TestCase):
 def setUp(self):
    self.cfg=pf.validate(dict(pf.defaults(),follow=True,rules=pf.preset()))
 def test_shop(self):
    c=self.cfg
    a,b=pf.catalog()
    pf.install(c,a)
    i=pf.add_ring(c,'chatgpt','调试',0)
    pf.install(c,b)
    self.assertEqual(pf.names(c)[i],'调试')
    self.assertEqual(pf.names(c)[pf.layer_for(c,'excel')],'Excel')
    pf.remove_pack(c,a)
    self.assertEqual(pf.names(c)[pf.rings(c,'chatgpt')[-1]],'调试')
    self.assertEqual(pf.names(c)[pf.layer_for(c,'excel')],'Excel')
    self.assertRaises(ValueError,pf.install,c,{'code':'no'})
 def test_compact(self):
    c=self.cfg
    self.assertEqual(pf.rings(c,'chatgpt'),[0,1])
    c['compact']=True
    image=wheel.paint(c,0,'8','chatgpt')
    self.assertEqual(image.size,(404,404))
    self.assertEqual(image.getpixel((0,0))[3],0)
    self.assertEqual(wheel.chooser(c,'ChatGPT',[0,1],1).height,212)
 def test_top(self):
    r=win.Router()
    with patch.object(win,'PINS',{'ba7816bf8f01cfea'}),patch.object(win,'foreground',return_value=(22,2)):
        r.pad('abc','Pause',False);self.assertTrue(r.q.empty())
        r.open_menu(22)
        for vk,action in [(145,-1),(19,1),(44,0)]:
            name=inputs.pad_name(vk,0)
            r.pad('other',name,False)
            r.pad('abc',name,False);r.pad('abc',name,True)
            self.assertEqual(r.q.get_nowait(),('ring',(action,1)))
        r.close_menu()
        r.pad('abc','Print',False);self.assertTrue(r.q.empty())
 def test_suppression(self):
    r=win.Router()
    with patch.object(win,'u') as u:
        u.GetForegroundWindow.return_value=123
        u.CallNextHookEx.return_value=0
        key=win.KBD(145,0,0,0,0)
        ptr=win.C.addressof(key)
        self.assertEqual(r.special(0,256,ptr),0)
        r.open_menu(123)
        for msg in [256,256,257]:self.assertEqual(r.special(0,msg,ptr),1)
        self.assertEqual(r.q.get_nowait(),('ring',(-1,1)))
        self.assertTrue(r.q.empty())
        u.GetForegroundWindow.return_value=456
        self.assertEqual(r.special(0,256,ptr),0)
        r.close_menu()
        self.assertEqual(r.special(0,256,ptr),0)
 def test_editor(self):
    root=pc.tk.Tk()
    self.addCleanup(root.destroy)
    with tempfile.TemporaryDirectory() as d,patch.object(pf,'CONFIG',Path(d)/'pad.json'):
        c=pc.Center(root);c.cfg=self.cfg;c.app='chatgpt';c.edit()
        e=c.panel
        for n in [1,3,4,0]:e.page(n)
        c.visible=True;c.exe='ChatGPT';c.choices=[0,1];c.ready=True
        c.cfg['compact']=True;c.draw();c.cycle(-1)
        self.assertEqual(c.layer,1)
        c.cycle(1);self.assertEqual(c.layer,0)
        c.picking=True;c.draw()
        c.picking=False;c.cfg['compact']=False;c.draw()
        e.close()
