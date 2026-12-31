import unittest,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_wheel as w,pad_meter as m,pad_profiles as pf,pad_win as win

class Navigation(unittest.TestCase):
    def test_badges_follow_trigger(self):
        cfg=pf.validate(dict(pf.defaults(),compact=True))
        def frame(mouse,keyboard,release=False):
            return w.paint(dict(cfg,_mouse=mouse,keyboard_enabled=keyboard,_release=release),
                           0,'8','Codex',ready=not mouse).tobytes()
        for release in (True,False):
            self.assertEqual(frame(True,True,release),frame(True,False,release))
        self.assertNotEqual(frame(False,True),frame(False,False))

    def test_gauge(self):
        def frame(v):return m.gauge('Volume',v,0,100,'test').tobytes()
        self.assertEqual(frame(-1),frame(0))
        self.assertEqual(frame(101),frame(100))
        self.assertNotEqual(frame(20),frame(80))
    def test_hover(self):
        cfg=pf.validate(dict(pf.defaults(),compact=True))
        base=w.paint(cfg,0,'8','Codex')
        hover=w.paint(dict(cfg,_hover='9'),0,'8','Codex')
        self.assertNotEqual(base.tobytes(),hover.tobytes())
        self.assertEqual(hover.getpixel((0,0))[3],0)
    def test_notify_once(self):
        router=win.Router()
        router.meter=True
        with patch.object(win,'volume',return_value=True) as vol,patch.object(win,'PINS',{'ba7816bf8f01cfea'}):
            router.pad('abc','F19',False)
            router.pad('abc','F19',True)
            vol.assert_called_once_with(-1)
            self.assertEqual(router.q.get_nowait(),('volume_meter',None))
            self.assertTrue(router.q.empty())

    def test_editor_background(self):
        import os,pad_center as pc
        from unittest.mock import Mock
        c=pc.Center.__new__(pc.Center)
        c.visible=c.busy=False
        c.editor=Mock()
        c.notice=Mock()
        c.meter=Mock()
        c.finish_dial=Mock()
        target=(123,os.getpid()+1)
        with patch.object(win,'foreground',return_value=target), patch.object(win,'exe',return_value='') as exe:
            c.open((123,os.getpid()))
            c.open(target)
            exe.assert_not_called()
            c.editor.grab_current.return_value=None
            c.open(target)
            exe.assert_called_once_with(target[1])

    def test_project_ring(self):
        import copy
        original=pf.validate(dict(pf.defaults(),follow=True,rules=pf.preset()))
        cfg=pf.add_project_ring(copy.deepcopy(original))
        for app in ['codex','chatgpt']:
            self.assertEqual(pf.rings(cfg,app),[0,1,6])
        self.assertEqual(cfg['layers'][:6],original['layers'])
        self.assertEqual(cfg['direct'][:6],original['direct'])
        self.assertEqual(cfg['rules'],original['rules'])
        self.assertEqual(pf.original(cfg,6),cfg['layers'][6])
        cfg['layers'][6]['8']=['用户配置','Ctrl+F']
        self.assertEqual(pf.add_project_ring(copy.deepcopy(cfg)),cfg)

    def test_app_icon(self):
        from PIL import Image
        with Image.open(Path(__file__).resolve().parents[1]/'source/kine.ico') as icon:
            for n in (16,24,32,48,256):
                self.assertIn((n,n),icon.ico.sizes())

    def test_clean_install(self):
        c=pf.first_run()
        self.assertEqual(pf.rings(c,'chatgpt'),[0,1,6])
        self.assertFalse(pf.is_macro(c,'codex'))
        self.assertEqual(pf.rings(c,'codex'),[0,1,6])
        for mi in ['00','02&Col04']:
            self.assertTrue(win.matches_pad('HID#VID_36B0&PID_3124&MI_'+mi+'#NEW-PC'))
        for path in ['HID#VID_36B0&PID_3124&MI_01#A','VID_36B0&PID_3124&MI_02&Col03#A','VID_1111&PID_3124&MI_00#A']:
            self.assertFalse(win.matches_pad(path))

    def test_pack_on_first_run(self):
        c=pf.first_run()
        pf.install(c,next(item for item in pf.catalog() if item['id']=='office'))
        self.assertEqual(pf.names(c)[pf.layer_for(c,'winword')],'Word')
        self.assertFalse(pf.is_macro(c,'winword'))

    def test_tray_icon_detached(self):
        import io,pad_center as pc
        c=pc.Center.__new__(pc.Center)
        c.cfg=pf.validate(pf.defaults())
        c.app='codex'
        for flag in [False,True]:
            c.cfg['macro']=flag
            image=c.mode_image()
            result=io.BytesIO()
            image.save(result,format='ICO')
            self.assertGreater(len(result.getvalue()),100)
