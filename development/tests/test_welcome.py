"""Isolated setup, input rehearsal and persistence tests. No global input."""
from pathlib import Path
from copy import deepcopy
import os, sys, tempfile, unittest
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from PySide6.QtCore import QEvent, QTimer, Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton
import pad_profiles as pf
import studio_session as session
import studio_words as words
from studio_window import Studio
from studio_welcome import Welcome


class Setup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setStyle('Fusion')

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'pad.json'
        for p in (patch.object(pf,'CONFIG',self.path),patch.object(session,'system_language',return_value='zh')):
            p.start()
            self.addCleanup(p.stop)
        self.host=Studio(scan=False)
        self.orig=deepcopy(self.host.cfg)
        self.d=Welcome(self.host,True)
        self.d.setAttribute(Qt.WA_DontShowOnScreen)
        self.d.show()
        self.app.processEvents()

    def tearDown(self):
        self.d.close()
        self.host.draft.discard()
        self.host.close()
        self.host.deleteLater()
        self.app.sendPostedEvents(None,QEvent.DeferredDelete)
        words.language('zh')

    def test_fresh_record_practice_restart(self):
        d=self.d
        d.devices(3)
        self.app.processEvents()
        record=next(b for b in d.findChildren(QPushButton,'record_mouse') if b.isVisible())
        record.click()
        QTest.mouseClick(record,Qt.MiddleButton,Qt.ControlModifier)
        self.assertEqual((d.cfg['mouse_button'],d.cfg['mouse_mods']),(3,1))
        d.gesture('release')
        d.cfg['mouse_hold_ms']=150
        d.forward.click()
        d.include('chrome',False)
        d.include('notepad',True)
        d.forward.click()
        self.app.processEvents()
        w=d.wheel
        center=w.rect().center()
        QTest.mousePress(w,Qt.MiddleButton,Qt.ControlModifier,center)
        QTest.qWait(205)
        self.assertTrue(w.armed)
        QTest.mouseRelease(w,Qt.MiddleButton,Qt.NoModifier,QPoint(center.x(),-10))
        self.assertEqual(w.key,'8')
        QTest.keyClick(w,Qt.Key_6)
        self.assertEqual(w.key,'6')
        d.preview('notepad')
        self.assertEqual(d.wheel.i,1)
        self.assertFalse(self.path.exists())
        self.assertEqual(self.orig,self.host.cfg)
        d.forward.click()
        self.assertEqual(d.result(),1)
        saved=session.load()
        self.assertEqual(self.host.cfg,saved)
        self.assertTrue(saved['mouse_release'] and saved['keyboard_enabled'])
        self.assertNotIn('chrome',saved['rules'])
        self.assertIn('notepad',saved['rules'])
        self.assertFalse(self.host.dirty)
        self.assertIsNotNone(self.host.draft.stamp)

    def test_skip_ignores_pending_changes(self):
        self.d.devices(2)
        self.d.skip()
        self.assertEqual(session.load(),self.orig)

    def test_double_left_trigger_does_not_also_choose_center(self):
        d=self.d
        d.cfg.update(mouse_enabled=True,mouse_button=5,mouse_mods=1)
        d.gesture('double')
        d.advance();d.advance()
        self.app.processEvents()
        wheel=d.wheel
        center=wheel.rect().center()
        choices=[]
        wheel.tried.connect(choices.append)
        QTest.mouseDClick(wheel,Qt.LeftButton,Qt.ControlModifier,center)
        QTest.mouseRelease(wheel,Qt.LeftButton,Qt.ControlModifier,center)
        self.assertTrue(wheel.armed)
        self.assertEqual(len(choices),1)
        QTest.mouseClick(wheel,Qt.LeftButton,Qt.NoModifier,center)
        self.assertEqual(len(choices),2)

    def test_guide_accepts_local_pad_events_only_during_practice(self):
        self.host.ipc=self.path.parent
        self.host.guard=True
        self.host.guide=self.d
        self.d.advance();self.d.advance()
        (self.host.ipc/'key').write_text('8','ascii')
        self.host.poll()
        self.assertEqual(self.d.wheel.key,'8')
        self.assertFalse((self.host.ipc/'key').exists())
        self.host.guard=False
        self.host.ipc=None

    def test_existing_cancel_and_conflict(self):
        self.d.skip()
        replay=Welcome(self.host)
        replay.devices(2)
        replay.skip()
        self.assertEqual(session.load(),self.orig)
        replay=Welcome(self.host)
        replay.include('code',False)
        replay.devices(2)
        replay.advance()
        replay.advance()
        self.assertIn('code',replay.candidate()['rules'])
        external=dict(self.orig,animations=False)
        pf.save(external)
        replay.advance()
        self.assertNotEqual(replay.message.text(),'')
        self.assertEqual(self.host.cfg,self.orig)
        self.assertEqual(session.load(),external)

    def test_navigation_and_scroll_conflict(self):
        d=self.d
        d.cfg.update(mouse_button=6,mouse_mods=1,wheel_enabled=False)
        d.advance()
        self.assertEqual(d.step,0)
        d.devices(2)
        d.advance()
        d.follow(False)
        d.advance()
        self.assertEqual(d.wheel.i,pf.names(d.cfg).index(d.cfg['global_ring']))
        d.back.click()
        d.back.click()
        self.assertEqual(d.step,0)
        d.reject()
        self.assertFalse(self.path.exists())

    def test_sidebar_reopen_and_dirty_guard(self):
        self.d.skip()
        self.host.cfg['language']='en'
        with patch('studio_welcome.Welcome') as dialog:
            self.host.welcome()
            dialog.assert_not_called()
        self.host.draft.discard()
        def close():
            self.app.activeModalWidget().reject()
        QTimer.singleShot(0,close)
        self.host.welcome()
        self.assertFalse(self.host.guard)
        self.assertEqual(self.host.cfg,self.orig)
