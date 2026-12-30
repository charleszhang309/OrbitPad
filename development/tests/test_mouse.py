import ctypes as C,sys,unittest
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_mouse as m,pad_win as w,pad_profiles as pf,pad_center as pc

class MouseTests(unittest.TestCase):
    def setUp(self):
        self.g=m.Gesture()
        self.t=(10,2)
    def test_hold(self):
        g=self.g
        self.assertFalse(g.side(True,'hold',0,self.t,0))
        self.assertFalse(g.side(False,'hold',.25,self.t,0))
        self.assertFalse(g.side(True,'hold',1,self.t,0))
        self.assertTrue(g.tick(1.41,self.t,0))
        self.assertFalse(g.tick(2,self.t,0))
        self.assertFalse(g.side(False,'hold',3,self.t,0))
    def test_double(self):
        g=self.g
        for start in [0,.8]:
            self.assertFalse(g.side(True,'double',start,self.t,0))
            self.assertFalse(g.side(False,'double',start+.05,self.t,0))
        self.assertTrue(g.side(True,'double',1,self.t,0))
        self.assertFalse(g.side(False,'double',1.1,self.t,0))
    def test_switch(self):
        self.g.side(True,'hold',0,self.t,0)
        self.assertFalse(self.g.tick(.45,(9,9),0))
        self.assertFalse(self.g.tick(.5,self.t,0))
    def test_wheel(self):
        self.assertEqual([self.g.steps(n,2) for n in (40,40,40,-120,-240,120)], [0,0,-1,1,2,-1])
    def test_filter(self):
        r=w.Router()
        mouse=m.Mouse(r)
        mouse.setting=(2,'hold')
        def send(msg,delta):
            data=(C.c_int32*6)(0,0,delta<<16)
            return mouse.receive(0,msg,C.addressof(data))
        with patch.object(w,'u') as u,patch.object(w,'foreground',return_value=self.t):
            u.CallNextHookEx.return_value=0
            self.assertEqual(send(m.DOWN,1),0)
            self.assertEqual(send(m.DOWN,2),1)
            self.assertEqual(send(m.UP,2),1)
            self.assertEqual(send(m.WHEEL,120),0)
            r.open_menu(10)
            u.GetForegroundWindow.return_value=10
            self.assertEqual(send(m.WHEEL,120),1)
            self.assertEqual(r.q.get_nowait(),('mouse_wheel',(-1,1)))
            u.GetForegroundWindow.return_value=44
            self.assertEqual(send(m.WHEEL,-120),0)
    def test_cycle(self):
        c=pc.Center.__new__(pc.Center)
        c.cfg=pf.validate(pf.defaults());c.visible=True;c.drag=None;c.picking=False
        c.root=Mock();c.root.winfo_pointerxy.return_value=(290,170)
        c.draw=Mock();c.app='test';c.selected={};c.xy=(0,0);c.layer=0;c.choices=[0,1,3]
        c.mouse_cycle(-1)
        self.assertEqual((c.layer,c.hover),(3,'8'))
        c.mouse_cycle(1)
        self.assertEqual(c.layer,0)
    def test_invalid(self):
        with self.assertRaises(ValueError):pf.validate(dict(pf.defaults(),mouse_button=9))

    def test_release(self):
        import time
        c=pc.Center.__new__(pc.Center)
        c.router=w.Router();c.router.menu=10
        c.mouse=Mock(release=True)
        c.cfg=pf.validate(pf.defaults());c.visible=True;c.drag=None;c.picking=False
        c.layer=0;c.choices=[0,1];c.xy=(0,0);c.release_origin=(290,306)
        c.choose=Mock();c.cancel=Mock();c.hide=Mock()
        with patch.object(w,'foreground',return_value=self.t):
            for x,y in [(290,306),(290,278),(295,302)]:
                c.release_token=5
                c.release_mouse(5,x,y,time.monotonic())
            self.assertEqual(c.cancel.call_count,3)
            c.release_token=6
            for token in [5,6,6]:c.release_mouse(token,290,-240,time.monotonic())
            c.choose.assert_called_once_with('8')
        with patch.object(w,'foreground',return_value=(15,5)):
            c.release_token=7
            c.release_mouse(7,290,160,time.monotonic())
            c.hide.assert_called_once()
            self.assertEqual(c.choose.call_count,1)
    def test_second_press_and_right(self):
        r=w.Router();r.open_menu(10);r.mouse_menu=True
        mouse=m.Mouse(r);mouse.setting=(2,'hold')
        data=(C.c_int32*6)(0,0,2<<16)
        with patch.object(w,'foreground',return_value=self.t),patch.object(w.u,'GetForegroundWindow',return_value=10):
            for msg in [m.DOWN,m.UP,0x204,0x205]:
                self.assertEqual(mouse.receive(0,msg,C.addressof(data)),1)
        self.assertEqual(list(r.q.queue),[('mouse_cancel',1)]*2)
    def test_disarmed(self):
        r=w.Router();r.keyboard_enabled=False
        with patch.object(w,'matches_pad',return_value=True),patch.object(w,'foreground',return_value=self.t):
            for key in ('F13','Pause','F14','F19'):
                for up in (False,True):r.pad('kine',key,up)
        self.assertEqual(list(r.q.queue),[('basic_key',(self.t,0,'digit','1')),('basic_key',(self.t,0,'volume',-1))])
    def test_release_event(self):
        r=w.Router();mouse=m.Mouse(r);mouse.setting=(2,'hold');mouse.release=True
        data=(C.c_int32*6)(-800,750,2<<16)
        with patch.object(w,'foreground',return_value=self.t):
            mouse.fire(self.t,0)
            r.open_menu(10);r.mouse_menu=True
            mouse.receive(0,m.UP,C.addressof(data))
        show,release=list(r.q.queue)
        self.assertEqual(release[1][:3],(show[1][-1],-800,750))
    def test_immediate(self):
        import tempfile,tkinter as tk
        root=tk.Tk();self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as d,patch.object(pf,'CONFIG',Path(d)/'pad.json'),patch.object(m.Mouse,'configure'):
            c=pc.Center(root);c.cfg.update(mouse_button=2);c.edit();e=c.panel
            e.d['compact']=not c.cfg['compact']
            for k in ('mouse_enabled','keyboard_enabled'):
                e.inputs[k].set(False);e.toggle_input(k)
                self.assertFalse(pf.load()[k])
                self.assertEqual(pf.load()['compact'],c.cfg['compact'])
                e.inputs[k].set(True);e.toggle_input(k)
                self.assertTrue(pf.load()[k])
            e.close()

    def test_hold_click(self):
        import time
        c=pc.Center.__new__(pc.Center)
        c.router=w.Router();c.router.menu=10;c.mouse=m.Mouse(c.router)
        c.mouse.thread=Mock()
        c.mouse.configure(dict(mouse_button=2,mouse_hold_click=True))
        c.mouse.fire(self.t,0)
        c.release_token=c.mouse.armed
        self.assertTrue(c.release_token)
        c.visible=True;c.drag=None;c.picking=False
        c.pad=Mock();c.cancel=Mock();c.locate=Mock(return_value=('slot','8'))
        with patch.object(w,'foreground',return_value=self.t):
            c.click(None)
            c.pad.assert_called_once_with('8')
            c.mouse.armed=None
            c.click(None)
            c.pad.assert_called_once()
            c.release_mouse(c.release_token,1,1,time.monotonic())
            c.cancel.assert_called_once()
        c.mouse.configure(dict(mouse_button=2,mouse_gesture='double',mouse_release=True))
        self.assertFalse(c.mouse.release or c.mouse.hold_click)
        c.mouse.configure(dict(mouse_button=2))
        self.assertFalse(c.mouse.release or c.mouse.hold_click)

    def test_outside_tracks_all_directions(self):
        import math
        c=pc.Center.__new__(pc.Center)
        c.cfg=pf.validate(pf.defaults());c.picking=False;c.choices=[0,1]
        c.layer=0;c.xy=(-1700,260);c.hover=None;c.rotated=False;c.draw=Mock()
        for compact,tabs,cx,cy in [(True,False,202,202),(False,True,290,260),(False,False,290,306)]:
            for scale in (75,100,125):
                c.cfg.update(compact=compact,hide_tabs=tabs)
                c.cfg['theme']['scale']=scale
                x,y=c.release_origin=(c.xy[0]+cx*scale/100,c.xy[1]+cy*scale/100)
                for i,key in enumerate('89632147'):
                    a=math.tau*i/8
                    for radius in (145,220,1200):
                        c.track_direction(x+radius*math.sin(a)*scale/100,y-radius*math.cos(a)*scale/100)
                        self.assertEqual(c.hover,key)
                c.track_direction(x,y)
                self.assertIsNone(c.hover)
