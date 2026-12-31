"""Temporary profiles only. No input host, HID or application launch."""
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_profiles as pf
import studio_session as session


class History(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(pf,'CONFIG',Path(tmp.name)/'pad.json'))
        self.d=session.Draft(session.load())

    def test_snapshots_only_for_changed_existing_profiles(self):
        self.d.apply()
        self.d.apply()
        self.d.master('mouse_enabled',False)
        self.assertEqual(session.snapshots(),[])
        old=pf.CONFIG.read_bytes()
        self.d.cfg['animations']=not self.d.cfg['animations']
        self.d.apply()
        self.assertEqual([p.read_bytes() for p in session.snapshots()],[old])
        current=pf.CONFIG.read_bytes()
        self.d.cfg['language']='invalid'
        with self.assertRaises(ValueError):self.d.apply()
        self.assertEqual(pf.CONFIG.read_bytes(),current)
        pf.CONFIG.write_bytes(old)
        self.d.discard()
        with self.assertRaises(ValueError):self.d.apply()
        self.assertEqual(len(session.snapshots()),1)

    def test_rotation_keeps_unrelated_files_and_migration_backup(self):
        self.d.apply()
        backup=session.backup()
        folder=pf.CONFIG.parent/'snapshots'
        folder.mkdir()
        extra=folder/'auto-mine.json'
        extra.write_text('keep')
        expected=[]
        for i in range(12):
            expected.append(pf.CONFIG.read_bytes())
            self.d.cfg['theme']['color']=f'#{i:06x}'
            self.d.apply()
        self.assertEqual([p.read_bytes() for p in session.snapshots()],expected[::-1][:10])
        self.assertEqual(extra.read_text(),'keep')
        self.assertEqual(backup.read_bytes(),expected[0])

    def test_failed_snapshot_leaves_disk_and_draft_intact(self):
        self.d.apply()
        old=pf.CONFIG.read_bytes()
        self.d.cfg['theme']['color']='#123456'
        with patch.object(session.shutil,'copyfile',side_effect=OSError):
            with self.assertRaises(OSError):self.d.apply()
        self.assertEqual(pf.CONFIG.read_bytes(),old)
        self.assertEqual(self.d.cfg['theme']['color'],'#123456')
        self.assertEqual(list((pf.CONFIG.parent/'snapshots').iterdir()),[])

    def test_failed_commit_with_full_history_keeps_all_ten(self):
        self.d.apply()
        for i in range(10):
            self.d.cfg['theme']['color']=f'#{i:06x}'
            self.d.apply()
        before={p:p.read_bytes() for p in session.snapshots()}
        self.assertEqual(len(before),10)
        self.d.cfg['theme']['color']='#001234'
        with patch.object(session,'persist',side_effect=OSError):
            with self.assertRaises(OSError):self.d.apply()
        self.assertEqual({p:p.read_bytes() for p in session.snapshots()},before)
        self.d.apply()
        self.assertEqual(len(session.snapshots()),10)

    def test_managed_snapshot_has_same_limit_as_the_working_profile(self):
        self.d.apply()
        # A valid local profile may exceed the external import limit.
        with pf.CONFIG.open('ab') as f:
            for _ in range(20):f.write(b' '*(1024*1024))
        current=session.load()
        draft=session.Draft(current)
        draft.cfg['animations']=not current['animations']
        draft.apply()
        self.assertEqual(session.read_snapshot(session.snapshots()[0]),current)
        with self.assertRaises(ValueError):session.read_snapshot(pf.CONFIG)

    def test_retry_and_master_changes_do_not_replace_previous_history(self):
        self.d.apply()
        old=pf.CONFIG.read_bytes()
        value=dict(self.d.cfg,animations=not self.d.cfg['animations'])
        with patch.object(session,'persist',side_effect=OSError):
            with self.assertRaises(OSError):self.d.save(value)
        self.d.save(value)
        self.d.master('keyboard_enabled',True)
        self.assertEqual([p.read_bytes() for p in session.snapshots()],[old])

    def test_preview_restore_preserves_master_and_undo(self):
        try:
            import studio_settings as settings
        except ImportError as e:self.skipTest(str(e))
        app=settings.QApplication.instance() or settings.QApplication([])
        self.d.apply()
        old=self.d.cfg['animations']
        self.d.cfg['animations']=not old
        self.d.apply()
        self.d.master('mouse_enabled',False)
        self.d.master('keyboard_enabled',True)
        self.d.cfg['theme']['color']='#123456'
        before=deepcopy(self.d.cfg)
        disk=pf.CONFIG.read_bytes()
        (pf.CONFIG.parent/'snapshots'/'auto-99990101-123456-123456.json').write_bytes(b'{}')
        w=settings.QWidget()
        w.draft=self.d
        w.cfg=self.d.cfg
        def change(fn):
            fn()
            self.d.record(before)
        w.change=change
        def choose(d):
            self.assertFalse(d.ok.isEnabled())
            d.findChild(settings.Combo).setCurrentIndex(1)
            self.assertTrue(d.ok.isEnabled())
            return 1
        with patch.object(settings.Form,'exec',choose):
            settings.history(w)
        self.assertEqual(self.d.cfg['animations'],old)
        self.assertFalse(self.d.cfg['mouse_enabled'])
        self.assertTrue(self.d.cfg['keyboard_enabled'])
        self.assertTrue(self.d.step())
        self.assertEqual(self.d.cfg,before)
        self.assertTrue(self.d.step(True))
        self.assertEqual(self.d.cfg['animations'],old)
        self.assertEqual(pf.CONFIG.read_bytes(),disk)
        w.deleteLater()
        app.processEvents()
