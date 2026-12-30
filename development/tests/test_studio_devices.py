"""Offscreen VIA wizard checks. All USB operations use the in-memory FakeUSB."""
import json
from copy import deepcopy
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'source'), str(Path(__file__).resolve().parent)]
from PySide6.QtCore import QCoreApplication, QEvent, QMimeData, QPoint, QPointF, QUrl, Qt, QTimer
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QMainWindow, QPlainTextEdit, QPushButton

import studio_devices as wizard
import studio_words as words
import pad_devices as dev
from test_devices import FakeUSB


class DevicesUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(dev, 'folder', return_value=self.temp / 'devices'))
        self.usb = FakeUSB()
        self.link = dev.Link(self.usb)
        self.uid, self.other = 'a' * 64, 'b' * 64
        self.worker_ids = []
        self.mock_scan = self.enterContext(patch.object(dev, 'endpoints', side_effect=self.scan))
        self.mock_io = self.enterContext(patch.object(dev, 'operate', side_effect=self.operate))
        self.addCleanup(words.language, words.LANG)
        words.language('zh')
        self.window = QMainWindow()
        self.window.cfg = {}
        self.window.toast = Mock()
        self.window.signal_routes = Mock()
        self.window.via_busy = False
        self.addCleanup(self.window.close)
        self.addCleanup(self.wait)
        self.create_page()
        self.definition = json.loads(Path(wizard.via.__file__).with_name('via-demo.json').read_bytes())
        self.definition.update(name='Mock keypad', vendorId='0x1234', productId='0x9876')

    def scan(self, layout):
        self.worker_ids.append(threading.get_ident())
        return [{'id': uid} for uid in (self.uid, self.other)]

    def operate(self, layout, uid, **kwargs):
        self.worker_ids.append(threading.get_ident())
        if kwargs:
            return dev.transfer(self.link, layout, {'id': uid, 'paths': [uid]}, **kwargs)
        return self.link.read(layout)

    def create_page(self):
        self.page = wizard.devices(self.window)
        self.window.setCentralWidget(self.page)
        self.window.resize(730, 700)
        self.window.show()
        self.app.processEvents()

    def wait(self):
        deadline = time.monotonic() + 3
        while self.window.via_busy and time.monotonic() < deadline:
            QTest.qWait(5)
        self.assertFalse(self.window.via_busy)

    def definition_file(self):
        path = self.temp / 'keypad.json'
        path.write_text(json.dumps(self.definition), encoding='utf8')
        return path

    def load_device(self, read=True):
        self.page.ingest(self.definition_file())
        self.page.check.click()
        self.assertTrue(self.window.via_busy)
        self.assertFalse(self.page.isEnabled())
        self.wait()
        self.assertEqual(self.page.devices.currentData(), self.uid)
        self.assertFalse(self.page.apply.isEnabled())
        if read:
            self.page.read.click()
            self.wait()
            self.assertEqual(self.page.layer.count(), 2)
            self.assertTrue(self.page.apply.isEnabled())

    def test_drop_selection_and_draft_never_call_usb(self):
        self.assertFalse(self.page.check.isEnabled())
        mime = QMimeData()
        path = self.definition_file()
        mime.setUrls([QUrl.fromLocalFile(str(path))])
        drag = QDragEnterEvent(QPoint(20, 20), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
        self.page.dragEnterEvent(drag)
        self.assertTrue(drag.isAccepted())
        drop = QDropEvent(QPointF(20, 20), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
        self.page.dropEvent(drop)
        self.assertTrue(drop.isAccepted())
        self.assertEqual(self.page.key, '1234:9876')
        self.app.processEvents()
        board = self.page.board
        self.assertEqual(len(board.cells()), 10)
        self.assertTrue(all(board.rect().contains(rect.center().toPoint()) for rect in board.cells()))
        QTest.mouseClick(board, Qt.LeftButton, pos=board.cells()[2].center().toPoint())
        self.assertEqual(self.page.roles[2], '启动')
        self.assertEqual(self.page.roles[0], '8')
        QTest.mouseClick(board, Qt.RightButton, pos=board.cells()[0].center().toPoint())
        self.assertNotIn(0, self.page.roles)
        self.page.tool.setCurrentIndex(1)
        self.page.select(0)
        self.assertEqual(self.page.roles[0], '8')
        self.page.tool.setCurrentIndex(2)
        self.page.role.setCurrentIndex(self.page.role.findData('Enter'))
        self.page.select(0)
        self.assertEqual(self.page.roles[0], 'Enter')
        self.page.gesture.setCurrentIndex(2)
        self.page.store()
        self.page.ingest(path)
        self.create_page()
        self.assertEqual(self.page.roles[2], '启动')
        self.assertEqual(self.page.gesture.currentIndex(), 2)
        self.assertEqual(self.page.roles[0], 'Enter')
        self.assertFalse(self.mock_scan.called or self.mock_io.called)
        self.assertFalse(dev.folder().exists())

    def test_edits_are_undoable_without_rebuilding_the_settings_page(self):
        undo = []

        def change(callback, refresh=True):
            self.assertFalse(refresh)
            undo.append(deepcopy(self.window.cfg))
            callback()
            return True

        self.window.change = change
        self.page.ingest(self.definition_file())
        self.page.select(6)
        self.assertEqual(len(undo), 2)
        self.assertEqual(undo[0], {})
        captured = undo[1]['via'][self.page.key]['roles']
        self.assertEqual(captured['0'], '启动')
        self.assertEqual(self.window.cfg['via'][self.page.key]['roles']['6'], '启动')
        self.window.cfg = undo[1]
        self.create_page()
        self.assertEqual(self.page.roles[0], '启动')

    def test_demo_and_kine_never_enable_writes(self):
        self.page.demo()
        with patch.object(self.page, 'review', return_value=True) as review:
            self.page.preview_demo()
            self.assertEqual(len(review.call_args.args), 2)
            self.assertIsNone(self.page.snapshot)
            self.page.scan()
            self.page.read_device()
            self.page.preview_device()
            self.page.restore_device()
        self.definition.update(vendorId='0x36B0', productId='0x3124')
        self.page.ingest(self.definition_file())
        self.assertFalse(self.page.check.isEnabled())
        self.page.scan()
        self.page.preview_device()
        self.assertFalse(self.mock_scan.called or self.mock_io.called)

    def test_conflicting_definition_and_invalid_file_leave_draft_untouched(self):
        path = self.definition_file()
        self.page.ingest(path)
        self.page.select(4)
        saved = json.dumps(self.window.cfg)
        self.definition['layouts']['keymap'][0].pop()
        self.page.ingest(self.definition_file())
        self.assertIn('未覆盖', self.window.toast.call_args.args[0])
        path.write_text('[]')
        self.page.ingest(path)
        self.assertIn('导入失败', self.window.toast.call_args.args[0])
        self.assertEqual(json.dumps(self.window.cfg), saved)
        self.assertFalse(self.mock_scan.called or self.mock_io.called)

    def test_toggle_target_and_reopen_discard_live_snapshot(self):
        self.load_device()
        self.page.devices.setCurrentIndex(1)
        self.page.select_target(self.other)
        self.assertIsNone(self.page.snapshot)
        self.assertFalse(self.page.apply.isEnabled())
        with patch.object(self.page, 'review') as review:
            self.page.preview_device()
            review.assert_not_called()
        self.page.read.click()
        self.wait()
        self.assertEqual(self.page.read_uid, self.other)
        self.create_page()
        self.assertIsNone(self.page.snapshot)
        self.assertFalse(self.page.targets)
        self.assertFalse(self.page.apply.isEnabled())
        self.assertEqual(self.usb.writes, 0)
        self.assertNotIn(threading.get_ident(), self.worker_ids)

    def test_both_user_confirmations_and_stable_plan_are_required(self):
        self.load_device()
        with (patch.object(self.page, 'review', return_value=False) as review,
              patch.object(wizard, 'confirm', return_value=False) as confirm):
            self.page.apply.click()
            confirm.assert_not_called()
            review.return_value = True
            self.page.apply.click()
            confirm.assert_called_once()
            confirm.side_effect = lambda *_: (self.page.select(5), True)[1]
            self.page.apply.click()
            self.assertIn('已停止', self.page.status.text())
            confirm.side_effect = lambda *_: (self.page.devices.setCurrentIndex(1), True)[1]
            self.page.apply.click()
            self.assertIn('目标发生变化', self.page.status.text())
        self.assertEqual(self.mock_io.call_count, 1)
        self.assertEqual(self.usb.writes, 0)
        self.assertFalse(dev.folder().exists())

    def test_enter_cancels_each_live_confirmation_by_default(self):
        self.load_device()
        observed = []

        def enter():
            dialog = self.app.activeModalWidget() or self.page.findChild(wizard.Form)
            if dialog:
                observed.append(dialog.windowTitle())
                QTest.keyClick(dialog, Qt.Key_Return)
                if dialog.isVisible():
                    dialog.reject()

        QTimer.singleShot(20, enter)
        with patch.object(wizard, 'confirm', return_value=False) as confirm:
            self.page.apply.click()
            confirm.assert_not_called()
        with patch.object(self.page, 'review', return_value=True):
            QTimer.singleShot(20, enter)
            self.page.apply.click()
        self.assertEqual(observed, ['写入预览', '确认写入选定设备'])
        self.assertFalse(self.window.via_busy)
        self.assertEqual(self.usb.writes, 0)

    def test_malformed_backup_blocks_writing_and_restore(self):
        dev.folder().mkdir()
        (dev.folder() / (self.uid + '.json')).write_text('{}')
        self.load_device(read=False)
        self.assertFalse(self.page.read.isEnabled())
        self.assertFalse(self.page.restore.isEnabled())
        self.assertFalse(self.page.apply.isEnabled())
        self.page.restore_device()
        self.page.preview_device()
        self.mock_io.assert_not_called()

    def test_full_mock_write_readback_backup_recovery_and_restore(self):
        self.load_device()
        original = self.page.snapshot
        self.page.layer.setCurrentIndex(1)
        self.page.change_layer()
        self.page.gesture.setCurrentIndex(1)
        self.page.encoder.setCurrentIndex(1)
        self.page.change_encoder('e0')
        with (patch.object(self.page, 'review', return_value=True),
              patch.object(wizard, 'confirm', return_value=True)):
            self.page.apply.click()
            self.wait()
        self.assertGreater(self.usb.writes, 0)
        self.assertTrue(all(k.startswith('1,') for k in self.usb.state))
        self.assertEqual(self.page.layer.currentData(), 1)
        self.assertEqual(self.page.gesture.currentIndex(), 1)
        self.assertEqual(self.page.encoder.currentData(), 'e0')
        self.assertTrue(self.page.restore.isEnabled())
        self.assertFalse(self.page.apply.isEnabled())
        self.assertFalse(self.page.edit.isEnabled())
        self.assertEqual(len(list((dev.folder() / 'backups').glob('*.json'))), 1)
        self.window.signal_routes.assert_called_once()
        writes = self.usb.writes
        self.window.cfg.clear()
        self.create_page()
        self.page.find_backups()
        self.wait()
        self.assertEqual(self.page.key, '1234:9876')
        self.page.scan()
        self.wait()
        self.assertTrue(self.page.restore.isEnabled())
        with (patch.object(self.page, 'review', return_value=True),
              patch.object(wizard, 'confirm', return_value=False) as confirm):
            self.page.restore.click()
            self.assertEqual(self.usb.writes, writes)
            confirm.return_value = True
            self.page.restore.click()
            self.wait()
        self.assertEqual(self.link.read(self.page.layout_data), original)
        self.assertFalse(self.page.restore.isEnabled())
        self.assertFalse((dev.folder() / (self.uid + '.json')).exists())
        self.assertEqual(self.window.signal_routes.call_count, 2)
        self.assertNotIn(threading.get_ident(), self.worker_ids)

    def test_stale_device_or_partial_failure_stops_and_rolls_back(self):
        for drift in (True, False):
            with self.subTest(drift=drift):
                self.load_device()
                if drift:
                    self.usb.state['1,1,1'] = 6
                else:
                    self.usb.fail = 2
                with (patch.object(self.page, 'review', return_value=True),
                      patch.object(wizard, 'confirm', return_value=True)):
                    self.page.apply.click()
                    self.wait()
                self.assertIn('未完成', self.page.status.text())
                if drift:
                    self.assertEqual(self.usb.writes, 0)
                    self.usb.state.clear()
                else:
                    self.assertIn('已校验回退', self.page.status.text())
                    self.assertEqual(self.usb.state['0,0,0'], 4)
                self.assertFalse(self.page.apply.isEnabled())
                self.assertIsNone(self.page.snapshot)
        self.window.signal_routes.assert_not_called()

    def test_ui_busy_survives_page_deletion(self):
        self.page.ingest(self.definition_file())
        gate = threading.Event()
        self.mock_scan.side_effect = lambda _: gate.wait(1) and []
        self.page.scan()
        self.assertTrue(self.window.via_busy)
        self.page.scan()
        self.window.takeCentralWidget().deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        gate.set()
        self.wait()
        self.mock_scan.assert_called_once()

    def test_localized_preview_is_plain_text_and_has_no_live_path(self):
        words.language('en')
        self.create_page()
        self.page.demo()
        dialogs = []

        def inspect():
            dialog = self.app.activeModalWidget()
            if dialog:
                dialogs.append(dialog.windowTitle() + ' ' + ' '.join(
                    w.text() for w in dialog.findChildren(QLabel)) + ' ' +
                    dialog.findChild(QPlainTextEdit).toPlainText())
                dialog.reject()

        QTimer.singleShot(20, inspect)
        self.page.preview_demo()
        self.assertTrue(dialogs)
        values = [w.text() for cls in (QLabel, QPushButton) for w in self.page.findChildren(cls)]
        values += [c.itemText(i) for c in self.page.findChildren(QComboBox) for i in range(c.count())]
        values += dialogs + [wizard._reason('操作失败，已校验回退 · 键位读回失败 0,0,0'),
                             wizard._reason('0,1 是特殊键或层键，请换键')]
        self.assertFalse([v for v in values if re.search('[\u4e00-\u9fff]', v)])
        self.assertIn('Simulation', dialogs[0])
        self.assertFalse(self.mock_scan.called or self.mock_io.called)


if __name__ == '__main__':
    unittest.main()
