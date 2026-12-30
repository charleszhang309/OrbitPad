"""Qt-only draft tests. No live input service or profile writes."""
import copy
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
try:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QPushButton, QLabel, QComboBox
except ImportError as exc:
    raise unittest.SkipTest('Qt editor unavailable') from exc

import pad_profiles as pf
import studio_input as inputs
import studio_schema as schema
import studio_words as words
from studio_input_en import EN


class Window(QMainWindow):
    """In-memory equivalent of the editor's validation and refresh contracts."""
    def __init__(self):
        super().__init__()
        self.cfg = pf.validate(schema.migrate(pf.first_run(), fresh=True))
        self.cfg.update(keyboard_enabled=True, mouse_enabled=True, mouse_button=2, follow=True, auto=True)
        self.app = 'codex'
        self.messages, self.immediate, self.errors = [], [], []
        self.go = self.messages.append
        self.toast = self.messages.append

    def change(self, fn, refresh=True):
        before = copy.deepcopy(self.cfg)
        try:
            fn()
            pf.validate(self.cfg)
        except Exception as exc:
            self.errors.append(str(exc))
            self.cfg = before
            return False
        if refresh:
            self.build(self.page)
        return True

    def master(self, key, value):
        self.immediate.append((key, value))
        self.cfg[key] = value
        self.build(self.page)

    def build(self, fn):
        self.page = fn
        self.setCentralWidget(fn(self))

    def control(self, key):
        widget = self.centralWidget().findChild(QWidget, key)
        if widget is None:
            raise AssertionError('No control named ' + key)
        return widget

    def select(self, key, value):
        combo = self.control(key)
        index = combo.findData(value)
        if index < 0:
            raise AssertionError(f'{key} has no {value!r}')
        combo.setCurrentIndex(index)
        combo.activated.emit(index)

    def click(self, label):
        for b in self.centralWidget().findChildren(QPushButton):
            if b.text() == words.tr(label) or b.accessibleName() == words.tr(label):
                b.click()
                return
        raise AssertionError('No button labeled ' + label)


class StudioInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication(['OrbitPad', '-platform', 'offscreen'])

    def setUp(self):
        self.addCleanup(words.language, words.LANG)
        words.language('zh')
        self.w = Window()
        self.addCleanup(self.w.deleteLater)
        self.cfg = self.w.cfg

    def tearDown(self):
        self.assertEqual(self.w.errors, [])
        pf.validate(self.w.cfg)

    def test_only_mouse_and_keyboard_masters_are_immediate(self):
        for fn, key in [(inputs.mouse, 'mouse_enabled'), (inputs.keyboard, 'keyboard_enabled'),
                        (inputs.wheel, 'wheel_enabled')]:
            self.w.build(fn)
            self.w.control(key).click()
            self.assertFalse(self.cfg[key])
        self.assertEqual(self.w.immediate, [('mouse_enabled', False), ('keyboard_enabled', False)])

    def test_protect_left_and_wheel_modifier_and_click_modes(self):
        self.cfg.update(mouse_hold_click=True)
        self.w.build(inputs.mouse)
        self.w.select('mouse_button', 5)
        self.assertEqual(self.cfg['mouse_mods'], 1)
        self.assertTrue(self.cfg['mouse_release'])
        self.assertFalse(self.w.control('mouse_hold_click').isEnabled())
        self.w.control('modifier_Ctrl').click()
        self.assertTrue(self.w.control('modifier_Ctrl').isChecked())
        self.assertEqual(self.cfg['mouse_mods'], 1)
        self.w.control('modifier_Alt').click()
        self.w.control('modifier_Ctrl').click()
        self.assertEqual(self.cfg['mouse_mods'], 4)
        self.w.select('mouse_button', 6)
        self.assertIsNone(self.w.centralWidget().findChild(QWidget, 'mouse_hold_ms'))
        self.w.control('modifier_Alt').click()
        self.assertEqual(self.cfg['mouse_mods'], 4)
        self.w.select('mouse_button', 0)
        self.assertEqual(self.cfg['mouse_mods'], 0)
        self.assertFalse(self.w.control('modifier_Alt').isEnabled())

    def test_hold_double_timing_and_confirmation(self):
        self.cfg.update(mouse_release=False, mouse_hold_click=False)
        self.w.build(inputs.mouse)
        self.w.click('持续按住')
        self.assertTrue(self.cfg['mouse_hold_click'])
        self.w.control('mouse_hold_click').click()
        self.assertTrue(self.cfg['mouse_release'])
        self.assertFalse(self.cfg['mouse_hold_click'])
        self.w.control('mouse_hold_ms').setValue(520)
        self.assertEqual(self.cfg['mouse_hold_ms'], 520)
        slider = self.w.control('mouse_hold_ms_slider')
        slider.setSliderDown(True)
        slider.setValue(640)
        self.assertEqual(self.cfg['mouse_hold_ms'], 520)
        slider.setSliderDown(False)
        self.assertEqual(self.cfg['mouse_hold_ms'], 640)
        self.w.click('双击留盘')
        self.assertEqual(self.cfg['mouse_gesture'], 'double')
        self.assertFalse(self.cfg['mouse_release'] or self.cfg['mouse_hold_click'])
        self.w.control('mouse_double_ms').setValue(800)
        self.assertEqual(self.cfg['mouse_double_ms'], 700)
        self.w.click('长按留盘')
        self.assertEqual(self.w.control('mouse_hold_ms').value(), 640)

    def test_recording_updates_binding_on_local_button_only(self):
        self.w.build(inputs.mouse)
        button = self.w.control('record_mouse')
        button.click()
        QTest.mouseClick(button, Qt.MouseButton.MiddleButton, Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual((self.cfg['mouse_button'], self.cfg['mouse_mods']), (3, 2))
        button = self.w.control('record_mouse')
        button.click()
        QTest.keyClick(button, Qt.Key_Escape)
        self.assertEqual((self.cfg['mouse_button'], self.cfg['mouse_mods']), (3, 2))
        self.assertFalse(button.recording)

    def test_app_specific_mode_does_not_touch_global_or_other_apps(self):
        self.w.build(inputs.keyboard)
        rules = copy.deepcopy(self.cfg['rules'])
        self.w.select('keyboard_app', 'chrome')
        self.w.select('app_mode', True)
        rules['chrome'][0] = True
        self.assertEqual(self.cfg['rules'], rules)
        self.assertFalse(self.cfg['macro'])
        self.w.select('mode_key', 'Scroll')
        self.assertEqual(self.cfg['mode_key'], 'Scroll')
        self.w.control('single').click()
        self.assertFalse(self.cfg['single'])
        self.w.select('keyboard_app', 'chrome')
        self.w.click('前往圆盘设计')
        self.assertEqual(self.w.messages[-1], 'design')
        self.assertTrue(self.w.layout_open and self.w.direct)
        self.assertEqual(self.w.app, 'chrome')
        self.assertEqual(self.w.idx, schema.app_wheels(self.cfg, 'chrome', 'keyboard')[0])

    def test_global_keyboard_mode_and_layout(self):
        self.w.app = schema.GLOBAL
        self.w.build(inputs.keyboard)
        self.assertFalse(self.w.control('app_mode').isEnabled())
        self.w.control('follow').click()
        self.w.click('独立宏')
        self.assertTrue(self.cfg['macro'])
        self.w.control('auto').click()
        self.w.select('layer', 3)
        self.assertEqual(pf.macro_layer(self.cfg, 'chrome'), 3)
        self.assertNotIn(schema.GLOBAL, self.cfg['rules'])

    def test_scroll_actions_and_reverse_are_independent(self):
        self.w.build(inputs.wheel)
        self.w.select('mouse_wheel', 'off')
        self.assertFalse(self.w.control('wheel_direction').isEnabled())
        self.w.select('encoder_wheel', 'page')
        self.w.control('encoder_direction').click()
        self.assertEqual((self.cfg['encoder_direction'], self.cfg['wheel_direction']), (-1, 1))
        self.w.select('mouse_wheel', 'select')
        self.assertTrue(self.w.control('wheel_direction').isEnabled())
        self.w.control('meter').click()
        self.assertFalse(self.cfg['meter'])

    def test_add_edit_delete_and_restore_volume(self):
        self.w.build(inputs.wheel)
        self.w.control('wheel_app').setEditText('Chrome.EXE')
        self.w.select('wheel_preset', '切换标签页')
        self.w.control('apply_wheel').click()
        self.assertEqual(self.cfg['wheels']['chrome'], ['Ctrl+Shift+Tab', 'Ctrl+Tab'])
        self.w.click('编辑规则 chrome')
        self.w.select('wheel_preset', 'Photoshop 笔刷')
        self.w.control('apply_wheel').click()
        self.assertEqual(self.cfg['wheels']['chrome'], [']', '['])
        self.w.select('wheel_preset', '系统音量')
        self.w.control('apply_wheel').click()
        self.assertNotIn('chrome', self.cfg['wheels'])
        self.w.select('wheel_preset', '页面缩放')
        self.w.control('apply_wheel').click()
        self.assertEqual(self.cfg['wheels']['chrome'], ['Ctrl+=', 'Ctrl+-'])
        self.qt.processEvents()
        self.w.click('删除规则 chrome')
        self.assertNotIn('chrome', self.cfg['wheels'])

    def test_invalid_rule_never_enters_draft(self):
        self.w.build(inputs.wheel)
        before = copy.deepcopy(self.cfg)
        for app, key in (('', 'Ctrl+Z'), ('__global__', '禁用'), ('bad/name', '音量'), ('code', 'F13'),
                         ('code', 'Ctrl+Alt+Space'), ('code', 'A')):
            self.w.control('wheel_app').setEditText(app)
            self.w.control('wheel_up').setText(key)
            self.w.control('apply_wheel').click()
            self.assertEqual(self.cfg, before)
            self.assertFalse(self.w.control('wheel_error').isHidden())

    def test_removing_one_app_keeps_another_apps_pending_edits(self):
        self.cfg['wheels']['chrome'] = ['Up', 'Down']
        self.w.build(inputs.wheel)
        self.w.control('wheel_up').setText('Ctrl+Shift+Tab')
        self.w.control('wheel_down').setText('Ctrl+Tab')
        self.w.click('删除规则 chrome')
        self.assertEqual(self.w.control('wheel_up').text(), 'Ctrl+Shift+Tab')
        self.assertEqual(self.w.control('wheel_down').text(), 'Ctrl+Tab')
        self.assertNotIn('codex', self.cfg['wheels'])
        self.w.control('apply_wheel').click()
        self.assertEqual(self.cfg['wheels']['codex'], ['Ctrl+Shift+Tab', 'Ctrl+Tab'])

    def test_english_labels_fit_and_rules_keep_canonical_tokens(self):
        with patch.dict(words.EN, EN):
            words.language('en')
            self.cfg.update(language='en', mouse_mods=7, mouse_button=4, mouse_release=True)
            for page in (inputs.mouse, inputs.keyboard, inputs.wheel):
                self.w.build(page)
                body = self.w.centralWidget()
                self.assertLessEqual(body.minimumSizeHint().width(), 730)
                for obj in body.findChildren(QWidget):
                    if isinstance(obj, (QLabel, QPushButton)):
                        self.assertIsNone(re.search('[\u4e00-\u9fff]', obj.text()), obj.text())
                    elif isinstance(obj, QComboBox):
                        self.assertIsNone(re.search('[\u4e00-\u9fff]', obj.currentText()), obj.currentText())
            self.w.control('wheel_up').setText('Volume')
            self.w.control('wheel_down').setText('disabled')
            self.w.control('apply_wheel').click()
            self.assertEqual(self.cfg['wheels']['codex'], ['音量', '禁用'])
            self.assertEqual(self.w.control('wheel_down').text(), 'Disabled')


if __name__ == '__main__':
    unittest.main()
