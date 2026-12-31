"""Session pause, foreground policy and shortcut conflicts, without registering OS input."""
import os
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_center as pc
import pad_win as win
import pad_profiles as pf
import pad_routes
import studio_schema as model


class Pause(unittest.TestCase):
    def setUp(self):
        self.cfg=pf.validate(model.migrate(pf.first_run(),True))
        self.cfg.update(keyboard_enabled=True, mouse_release=True)
        self.target=(123,os.getpid()+1)
        self.enterContext(patch.object(win,'foreground',return_value=self.target))
        self.enterContext(patch.object(win,'window_app',return_value='chrome'))
        self.enterContext(patch.object(win,'window_class',return_value='Browser'))
        self.enterContext(patch.object(pf,'load',return_value=self.cfg))
        self.enterContext(patch.object(pad_routes,'routes',return_value={}))
        self.enterContext(patch.object(pc.tk,'Label'))
        self.u=self.enterContext(patch.object(win,'u'))
        self.u.GetAsyncKeyState.return_value=0
        self.c=c=pc.Center(Mock())
        c.mouse.thread=Mock()
        c.mouse.configure(c.cfg)
        c.notice=Mock()
        c.meter=Mock()
        self.r=c.router

    def test_hotkey_remains_available_with_keyboard_off_and_reports_conflict(self):
        self.r.pause_hotkey=True
        self.r.keyboard_enabled=False
        self.r.stop=Mock()
        self.r.stop.wait.side_effect=[False,False,True]
        self.u.RegisterHotKey.return_value=0
        self.u.PeekMessageW.return_value=False
        self.r.hot()
        self.u.RegisterHotKey.assert_called_once_with(None,104,0x4007,32)
        self.assertEqual(self.r.q.get_nowait(),('pause_conflict',None))
        self.assertTrue(self.r.q.empty())

    def test_pause_session_only_and_resume(self):
        c=self.c
        c.studio=True
        c.editor=SimpleNamespace(dir=Path(self.enterContext(tempfile.TemporaryDirectory())))
        before=deepcopy(c.cfg)
        self.assertTrue(c.mouse._press(2))
        self.r.q.put(('pause',None))
        c.poll()
        self.assertTrue(c.paused)
        self.assertTrue((c.editor.dir/'paused').exists())
        self.assertEqual(c.mouse.setting[0],0)
        self.assertFalse(self.r.keyboard_enabled)
        self.assertFalse(c.visible)
        self.assertIsNone(c.mouse.state.down)
        c.apply_inputs()
        self.assertEqual(c.mouse.setting[0],0)
        self.assertFalse(self.r.keyboard_enabled)
        with patch.object(win,'matches_pad',return_value=True),patch.object(win,'digit') as digit:
            for up in (False,True):self.r.pad('test','F14',up)
            c.poll()
            digit.assert_called_once_with('1')
        c.pause()
        c.poll()
        self.assertTrue(c.router.keyboard_enabled)
        self.assertFalse((c.editor.dir/'paused').exists())
        self.assertFalse(c.paused)
        self.assertTrue(c.mouse.release)
        self.assertEqual(c.mouse.setting[0],2)
        self.assertEqual(c.cfg,before)

    def test_fullscreen_same_hwnd_restores(self):
        c=self.c
        c.cfg['pause_fullscreen']=True
        self.r.pause_fullscreen=True
        with patch('pad_fullscreen.is_fullscreen',return_value=True) as check:
            c.watch()
            self.assertTrue(c.auto_paused)
            self.assertFalse(c.mouse._press(2))
            with patch.object(win,'send') as send:
                self.assertFalse(pc.pad_runner.run(c,'OD:copy',self.target))
                send.assert_not_called()
            check.return_value=False
            c.watch()
            self.assertFalse(c.auto_paused)
            self.assertTrue(c.mouse._press(2))

    def test_pause_flags_are_optional_strict_booleans(self):
        for k in ('pause_fullscreen','pause_hotkey'):
            with self.assertRaises(ValueError):
                pf.validate(dict(self.cfg,**{k:1}))
