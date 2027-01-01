"""Exercise the Qt rule editor with in-memory drafts and synthetic windows only."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
from PySide6.QtCore import Qt, QEvent, QTimer
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QPushButton, QScrollArea, QWidget
import pad_context as ctx
import pad_profiles as pf
import studio_context as panel
import studio_schema as model
import studio_window as studio
import studio_words as words
from studio_ui import Combo, Form, Switch


class ContextEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])
        cls.qt.setStyle('Fusion')

    def setUp(self):
        self.probe = self.enterContext(patch.object(panel, 'probe'))
        cfg = model.migrate(pf.first_run(), True)
        cfg.update(animations=False, language='zh')
        self.w = studio.Studio(cfg, foreground='codex', scan=False)
        self.addCleanup(self.shutdown)
        self.w.setAttribute(Qt.WA_DontShowOnScreen)
        self.w.resize(1000, 650)
        self.w.show()
        self.button('应用管理').click()
        self.button('窗口与网站').click()
        self.assertFalse(self.w.draft.write)

    def shutdown(self):
        self.w.draft.discard()
        self.w.close()
        self.w.deleteLater()
        self.qt.sendPostedEvents(None, QEvent.DeferredDelete)
        words.language('zh')

    def visible(self, cls, parent=None):
        self.qt.processEvents()
        root = parent or self.w.centralWidget()
        return [obj for obj in root.findChildren(cls) if obj.isVisible()]

    def button(self, text, parent=None):
        return next(b for b in self.visible(QPushButton, parent)
                    if b.text().strip() == text or b.toolTip() == text)

    def switch(self, text):
        return next(s for s in self.visible(Switch) if s.accessibleName() == text)

    def dialog(self, button, fill):
        # Run the real Form.accept validation without starting a nested event loop.
        errors = []
        calls = []

        def interact(d):
            calls.append(d.windowTitle())
            d.setAttribute(Qt.WA_DontShowOnScreen)
            d.show()
            self.qt.processEvents()
            try:
                fill(d)
            except Exception as exc:
                errors.append(exc)
            result = d.result()
            d.hide()
            return result

        with patch.object(Form, 'exec', interact):
            button.click()
        self.assertEqual(len(calls), 1)
        if errors:
            raise errors[0]

    def choose(self, combo, value):
        i = combo.findData(value)
        self.assertGreaterEqual(i, 0)
        combo.setCurrentIndex(i)

    def test_create_edit_disable_undo_save_remove(self):
        def create(d):
            process, text = self.visible(QLineEdit, d)
            process.setText('Excel.exe')
            text.setText('Budget')
            self.choose(self.visible(Combo, d)[-1], '编辑')
            d.ok.click()

        self.dialog(self.button('添加窗口'), create)
        first = ctx.rule('excel', 'contains', 'Budget', '编辑')
        self.assertEqual(self.w.cfg['context_rules'], [first])
        self.switch('启用规则').click()

        def edit(d):
            mode, ring = self.visible(Combo, d)
            self.choose(mode, 'class')
            self.visible(QLineEdit, d)[-1].setText('XLMAIN')
            self.choose(ring, '工作区')
            d.ok.click()

        self.dialog(self.button('编辑规则'), edit)
        updated = ctx.rule('excel', 'class', 'XLMAIN', '工作区', enabled=False)
        self.assertEqual(self.w.cfg['context_rules'], [updated])
        self.w.undo()
        self.assertEqual(self.w.cfg['context_rules'], [dict(first, enabled=False)])
        self.w.undo(True)
        self.w.save_btn.click()
        self.assertFalse(self.w.dirty)
        self.assertEqual(self.w.draft.base['context_rules'], [updated])
        with patch.object(panel, 'confirm', side_effect=[False, True]):
            self.button('移除规则').click()
            self.assertFalse(self.w.dirty)
            self.button('移除规则').click()
        self.assertEqual(self.w.cfg['context_rules'], [])
        self.w.undo()
        self.assertFalse(self.w.dirty)

    def test_site_dialog_rejects_url_and_duplicate_without_side_effects(self):
        self.assertFalse(self.switch('网站识别').isChecked())

        def create(d):
            app, mode, ring = self.visible(Combo, d)
            self.choose(app, 'msedge')
            self.choose(mode, 'domain')
            self.choose(ring, 'VS Code')
            text = self.visible(QLineEdit, d)[0]
            text.setText('https://example.org/private')
            d.ok.click()
            self.assertTrue(d.error.isVisible())
            self.assertFalse(self.w.dirty)
            text.setText('Example.ORG')
            d.ok.click()

        self.dialog(self.button('添加网站'), create)
        row = ctx.rule('msedge', 'domain', 'example.org', 'VS Code')
        self.assertEqual(self.w.cfg['context_rules'], [row])
        self.assertFalse(self.w.cfg.get('site_matching'))
        self.assertTrue(self.w.save())

        def duplicate(d):
            app, mode, _ = self.visible(Combo, d)
            self.choose(app, 'msedge')
            self.choose(mode, 'domain')
            self.visible(QLineEdit, d)[0].setText('example.org')
            d.ok.click()
            self.assertTrue(d.error.isVisible())
            d.reject()

        self.dialog(self.button('添加网站'), duplicate)
        self.assertFalse(self.w.dirty)
        self.switch('网站识别').click()
        self.assertTrue(self.w.cfg['site_matching'])
        self.w.undo()
        self.assertFalse(self.w.dirty)

    def test_reorder_with_interleaved_site_and_window_entries(self):
        first = ctx.rule('chrome', 'host', 'a.example.org', '工作区')
        other = ctx.rule('excel', 'class', 'XLMAIN', '编辑')
        last = ctx.rule('', 'domain', 'example.org', '浏览器')
        self.w.change(lambda: self.w.cfg.update(context_rules=[first, other, last]))
        self.assertFalse(self.button('上移').isEnabled())
        self.button('下移').click()
        self.assertEqual(self.w.cfg['context_rules'], [last, other, first])
        self.w.undo()
        self.assertEqual(self.w.cfg['context_rules'], [first, other, last])

    def countdown(self, sample):
        self.probe.return_value = sample, ''
        identify = self.button('识别窗口')
        identify.click()
        timer = identify.findChild(QTimer)
        self.assertTrue(timer.isActive())
        timer.timeout.emit()
        timer.timeout.emit()
        self.probe.assert_not_called()
        timer.timeout.emit()
        self.assertFalse(timer.isActive())
        self.probe.assert_called_once_with(self.w)
        self.assertIn(sample.title, [v.text() for v in self.visible(QLabel)])

    def test_countdown_cancel_then_use_only_selected_title_text(self):
        identify = self.button('识别窗口')
        identify.click()
        identify.click()
        self.assertFalse(identify.findChild(QTimer).isActive())
        self.probe.assert_not_called()
        sample = ctx.Window('excel', 'Budget - Private sample', 'XLMAIN')
        self.countdown(sample)
        self.assertFalse(self.w.dirty)

        def from_title(d):
            process, text = self.visible(QLineEdit, d)
            self.assertEqual(process.text(), sample.app)
            self.assertEqual(text.text(), '')
            label = next(v for v in self.visible(QLabel, d) if v.text() == sample.title)
            label.setSelection(0, 6)
            self.button('使用选中的标题片段', d).click()
            self.assertEqual(text.text(), 'Budget')
            d.ok.click()

        self.dialog(self.button('添加窗口'), from_title)
        self.assertEqual(self.w.cfg['context_rules'][0]['value'], 'Budget')
        self.assertNotIn('Private sample', json.dumps(self.w.cfg))

    def test_leaving_panel_cancels_scheduled_probe(self):
        identify = self.button('识别窗口')
        identify.click()
        self.assertTrue(identify.findChild(QTimer).isActive())
        self.button('应用列表').click()
        self.qt.sendPostedEvents(None, QEvent.DeferredDelete)
        self.assertFalse(self.w.dirty)
        self.probe.assert_not_called()
        self.button('窗口与网站').click()
        self.assertFalse(self.button('识别窗口').findChild(QTimer).isActive())

    def test_preview_failure_does_not_keep_previous_title(self):
        sample = ctx.Window('excel', 'Only in preview', 'XLMAIN')
        self.countdown(sample)
        self.probe.return_value = None, '窗口已切换，请重试'
        identify = self.button('识别窗口')
        identify.click()
        for _ in range(3):
            identify.findChild(QTimer).timeout.emit()
        labels = [v.text() for v in self.visible(QLabel)]
        self.assertIn('窗口已切换，请重试', labels)
        self.assertNotIn(sample.title, labels)
        self.assertFalse(self.w.dirty)

    def test_one_shot_preview_is_dismissible_and_expires(self):
        sample = ctx.Window('excel', 'One-shot sample', 'XLMAIN')
        for manual in (True, False):
            with self.subTest(manual=manual):
                self.probe.reset_mock()
                self.countdown(sample)
                timer = next(t for t in self.w.centralWidget().findChildren(QTimer)
                             if t.isActive() and t.isSingleShot() and t.interval() == 60000)
                if manual:
                    self.button('清除预览').click()
                else:
                    timer.timeout.emit()
                self.assertFalse(timer.isActive())
                self.assertNotIn(sample.title, [v.text() for v in self.visible(QLabel)])
                self.assertFalse(self.w.dirty)

    def test_site_preview_creates_condition_for_selected_browser(self):
        self.switch('网站识别').click()
        sample = ctx.Window('chrome', 'Private sample', 'Chrome_WidgetWin_1', 'docs.example.org')
        self.countdown(sample)

        def from_site(d):
            app, mode, ring = self.visible(Combo, d)
            self.assertEqual(app.currentData(), 'chrome')
            self.assertEqual(mode.currentData(), 'host')
            self.assertEqual(self.visible(QLineEdit, d)[0].text(), sample.host)
            self.choose(ring, 'VS Code')
            d.ok.click()

        self.dialog(self.button('添加网站'), from_site)
        self.assertEqual(self.w.cfg['context_rules'], [ctx.rule('chrome','host',sample.host,'VS Code')])
        self.assertNotIn(sample.title, json.dumps(self.w.cfg))
        self.assertIn('VS Code', panel.preview_text(self.w.cfg, sample))

    def test_long_title_does_not_hide_actions_or_survive_cancellation(self):
        self.countdown(ctx.Window('notepad', 'A'*240, 'Notepad'))
        self.qt.processEvents()
        area = self.visible(QScrollArea)[0]
        self.assertEqual(area.horizontalScrollBar().maximum(), 0)
        self.dialog(self.button('添加窗口'),lambda d:d.reject())
        self.qt.sendPostedEvents(None, QEvent.DeferredDelete)
        self.assertFalse(self.w.findChildren(Form))
        self.assertFalse(self.w.dirty)

    def test_english_page_and_rule_dialogs(self):
        self.w.change(lambda: self.w.cfg.update(language='en', palette='light'))

        def english(parent):
            for item in self.visible(QWidget, parent):
                values = [item.toolTip(), item.accessibleName()]
                if isinstance(item, (QLabel, QLineEdit, QPushButton)):
                    values.append(item.text())
                if isinstance(item, QLineEdit):
                    values.append(item.placeholderText())
                if isinstance(item, Combo):
                    values.extend(item.itemText(n) for n in range(item.count()))
                for value in values:
                    self.assertNotRegex(value, r'[\u4e00-\u9fff]')

        english(self.w.centralWidget())
        self.assertEqual(self.w.width(), 1000)
        self.dialog(self.button('Add site'), english)
        self.dialog(self.button('Add window'), english)
        self.assertFalse(self.w.cfg.get('context_rules'))

    def test_install_site_presets_in_one_undo_step(self):
        original=len(self.w.cfg['layers'])
        def choose_all(d):
            for s in self.visible(Switch,d):s.click()
            d.ok.click()
        self.dialog(self.button('网站圆盘'),choose_all)
        self.assertEqual(len(self.w.cfg['layers']),original+3)
        self.assertFalse(self.w.cfg.get('site_matching'))
        self.assertEqual(len(self.w.cfg['context_rules']),3)
        self.dialog(self.button('网站圆盘'),choose_all)
        self.assertEqual(len(self.w.cfg['layers']),original+3)
        self.w.select_app('chrome')
        self.assertIn(original+2,self.w.shown_ids())
        self.w.select_ring(original+1)
        self.assertEqual(self.w.idx,original+1)
        self.w.undo()
        self.assertFalse(self.w.dirty)


if __name__ == '__main__':
    unittest.main()
