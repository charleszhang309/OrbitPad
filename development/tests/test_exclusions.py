"""Process exclusion tests. No hooks, actual input or on-disk profiles."""
import os,sys,unittest
from pathlib import Path
from unittest.mock import patch,Mock
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_profiles as pf
import pad_win as win
import pad_mouse
import pad_center
import pad_routes
import studio_schema as model

class Exclusions(unittest.TestCase):
    def setUp(self):
        self.cfg=pf.validate(model.migrate(pf.first_run(),True))
        self.cfg.update(excluded_apps=['chrome'],keyboard_enabled=True,macro=True,follow=False)
        with patch.object(pad_routes,'routes',return_value={}):
            self.r=win.Router()
        self.r.excluded_apps=frozenset(self.cfg['excluded_apps'])
        self.target=(80,123456)
        self.fg=self.enterContext(patch.object(win,'foreground',return_value=self.target))
        self.exe=self.enterContext(patch.object(win,'exe',return_value='Chrome'))
        self.u=self.enterContext(patch.object(win,'u'))
        self.u.GetAsyncKeyState.return_value=0
        self.enterContext(patch.object(win,'matches_pad',return_value=True))

    def test_validation(self):
        self.assertEqual(pf.exclusions([' Chrome.EXE ','chrome','Game 2.exe']),['chrome','game 2'])
        for invalid in [None,{},'a',[''],['*.exe'],[False],['__global__'],['a/b'],['x\n'],['a']*257]:
            with self.assertRaises(ValueError):pf.validate(dict(self.cfg,excluded_apps=invalid))
        for name in ('chrome','codex'):self.cfg['rules'][name][0]=True
        for follow in (True,False):
            self.cfg['follow']=follow
            self.assertFalse(pf.is_macro(self.cfg,'chrome'))
            self.assertTrue(pf.is_macro(self.cfg,'codex'))

    def test_macro_test_is_blocked(self):
        c=Mock(cfg=self.cfg,busy=False,visible=False)
        with patch.object(win,'send') as send:
            self.assertFalse(pad_center.pad_runner.run(c,'OD:copy',self.target))
            c.notice.assert_called_once()
            send.assert_not_called()

    def test_mouse_and_wheel_pass_through_and_resume(self):
        m=pad_mouse.Mouse(self.r)
        m.thread=Mock()
        m.configure(dict(mouse_button=2))
        self.assertFalse(m._press(2))
        self.assertFalse(m._release(2,None))
        m.setting=(next(iter(pad_mouse.WHEELS)),'hold')
        m.mods=1
        with patch.object(m,'_matches_mods',return_value=True),patch.object(pad_mouse,'wheel_button',return_value=m.setting[0]):
            self.assertFalse(m._wheel(pad_mouse.WHEEL,120))
        self.assertTrue(self.r.q.empty())
        self.exe.return_value='other'
        m.configure(dict(mouse_button=2))
        self.assertTrue(m._press(2))
        self.assertTrue(m._release(2,None))

    def test_hotkey_registration_tracks_foreground(self):
        self.r.stop=Mock()
        self.r.stop.wait.side_effect=[False,False,False,True]
        self.fg.side_effect=[(1,1),(2,2),(3,3)]
        self.exe.side_effect=['Other','Chrome','Other']
        self.u.PeekMessageW.return_value=False
        self.r.hot()
        self.assertEqual(self.u.RegisterHotKey.call_count,2)
        self.assertEqual(self.u.UnregisterHotKey.call_count,2)

    def test_unknown_process_and_desktop(self):
        self.exe.return_value=''
        self.assertTrue(self.r.excluded(self.target))
        self.assertFalse(win.excluded(self.target,()))
        with patch.object(win,'shell_target',return_value=(82,19)):
            self.exe.return_value='explorer'
            self.assertFalse(self.r.excluded((None,0)))
            self.assertTrue(win.excluded((None,0),{'explorer'}))

    def test_kine_and_stale_trigger(self):
        r=self.r;r.action_input=True;r.mode_key='Pause';r.wheel_rules={'chrome':['Tab','Tab']}
        c=pad_center.Center.__new__(pad_center.Center)
        c.router=r;c.cfg=self.cfg;c.busy=c.visible=False;c.editor=None
        c.open(self.target,mouse=True)
        self.assertFalse(c.visible)
        for key in ('F13','Pause','F14','F19'):
            for up in (False,True):r.pad('test',key,up)
        with patch.object(win,'digit') as digit,patch.object(win,'volume') as volume:
            while not r.q.empty():
                event,data=r.q.get_nowait()
                self.assertEqual(event,'basic_key')
                c.basic_key(*data)
            digit.assert_called_once_with('1')
            volume.assert_called_once_with(-1)
        r.pad('test','F14',False)
        self.exe.return_value='Other'
        self.fg.return_value=(81,123457)
        r.pad('test','F14',True)
        self.assertTrue(r.q.empty())
        r.pad('test','F14',False)
        self.assertEqual(r.q.get_nowait()[0],'action_press')
        self.exe.return_value='Chrome'
        self.fg.return_value=self.target
        r.pad('test','F14',True)
        self.assertEqual(r.q.get_nowait(),('cancel_device','kine'))
        self.assertTrue(r.q.empty())
        self.assertFalse(r.down)
        self.assertFalse(r.origins)

    def test_draft_dialog(self):
        import studio_apps as apps,studio_window,studio_words
        app=apps.QApplication.instance() or apps.QApplication([])
        self.addCleanup(studio_words.language,'zh')
        for language in ('zh','en'):
            cfg=dict(self.cfg,language=language)
            w=studio_window.Studio(cfg,scan=False)
            w.go('apps')
            def accept(d):
                d.findChild(apps.QLineEdit).setText('Another.exe')
                d.validate()
                return 1
            with patch.object(apps.Form,'exec',accept),patch.object(apps,'collect_paths',return_value={}):
                apps.edit_exclusions(w)
            self.assertEqual(w.cfg['excluded_apps'],['another','chrome'])
            self.assertTrue(w.draft.step())
            self.assertEqual(w.cfg['excluded_apps'],['chrome'])
            w.draft.discard();w.close();w.deleteLater();app.processEvents()
