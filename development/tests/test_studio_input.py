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
from studio_session import Draft
import studio_words as words
from studio_input_en import EN


class Window(QMainWindow):
    """In-memory equivalent of the editor's validation and refresh contracts."""
    def __init__(self):
        super().__init__()
        cfg = pf.validate(schema.migrate(pf.first_run(), fresh=True))
        cfg.update(keyboard_enabled=True, mouse_enabled=True, mouse_button=2, follow=True, auto=True)
        self.draft = Draft(cfg, write=False)
        self.app = 'codex'
        self.messages, self.immediate, self.errors = [], [], []
        self.go = self.messages.append
        self.toast = self.messages.append

    @property
    def cfg(self):
        return self.draft.cfg

    def change(self, fn, refresh=True):
        before = copy.deepcopy(self.cfg)
        try:
            fn()
            pf.validate(self.cfg)
        except Exception as exc:
            self.errors.append(str(exc))
            self.draft.cfg = before
            return False
        self.draft.record(before)
        if refresh:
            self.build(self.page)
        return True

    def master(self, key, value):
        self.immediate.append((key, value))
        self.draft.master(key, value)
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

    def test_primary_quick_click_is_opt_in_and_resets_on_incompatible_input(self):
        before = copy.deepcopy(self.cfg)
        self.w.build(inputs.mouse)
        self.assertEqual(self.cfg, before)
        self.assertFalse(self.w.control('mouse_passthrough').isChecked())
        self.w.control('mouse_passthrough').click()
        self.w.click('持续按住')
        self.assertTrue(self.cfg['mouse_passthrough'])
        self.w.control('modifier_Ctrl').click()
        self.assertFalse(self.cfg['mouse_passthrough'])
        self.assertFalse(self.w.control('mouse_passthrough').isEnabled())
        self.w.control('modifier_Ctrl').click()
        self.w.select('mouse_button', 3)
        self.w.control('mouse_passthrough').click()
        self.w.click('双击留盘')
        self.assertFalse(self.cfg['mouse_passthrough'])
        self.assertFalse(self.w.control('mouse_passthrough').isEnabled())
        self.w.click('长按留盘')
        self.w.control('mouse_passthrough').click()
        self.w.select('mouse_button', 4)
        self.assertFalse(self.cfg['mouse_passthrough'])
        self.assertFalse(self.w.control('mouse_passthrough').isEnabled())
        self.assertEqual(self.w.immediate, [])

    def test_trigger_scope_and_stable_wheel_id_are_draft_only(self):
        name = pf.names(self.cfg)[0]
        schema.style(self.cfg, 0, edit=True)['label'] = 'My wheel'
        before = copy.deepcopy(self.cfg)
        self.w.build(inputs.mouse)
        self.assertNotIn('mouse_triggers', self.cfg)
        self.w.control('add_mouse_trigger').click()
        item = dict(button=1, mods=0, app='', ring='', mode='release', passthrough=False)
        self.assertEqual(self.cfg['mouse_triggers'], [item])
        self.w.select('mouse_trigger_0_app', 'chrome')
        self.w.select('mouse_trigger_0_ring', name)
        self.assertEqual(self.w.control('mouse_trigger_0_ring').currentText(), 'My wheel')
        self.w.control('mouse_trigger_0_passthrough').click()
        item.update(app='chrome', ring=name, passthrough=True)
        self.assertEqual(self.cfg, dict(before, mouse_triggers=[item]))
        self.w.control('mouse_trigger_0_remove').click()
        self.assertEqual(self.cfg, before)
        self.assertTrue(self.w.draft.step())
        self.w.build(inputs.mouse)
        self.assertEqual(self.w.cfg['mouse_triggers'], [item])
        self.assertTrue(self.w.control('mouse_trigger_0_passthrough').isChecked())
        self.assertTrue(self.w.draft.step(redo=True))
        self.assertEqual(self.w.cfg, before)
        self.assertEqual(self.w.immediate, [])

    def test_reject_duplicate_bindings_and_restore_controls(self):
        self.w.build(inputs.mouse)
        self.w.control('add_mouse_trigger').click()
        self.w.control('add_mouse_trigger').click()
        self.w.select('mouse_trigger_1_button', 1)
        self.assertEqual(self.w.control('mouse_trigger_1_button').currentData(), 3)
        self.w.select('mouse_trigger_1_app', 'chrome')
        self.w.select('mouse_trigger_1_button', 1)
        self.assertEqual([row['button'] for row in self.cfg['mouse_triggers']], [1, 1])
        before = copy.deepcopy(self.cfg)
        self.w.select('mouse_trigger_1_app', '')
        self.assertEqual(self.w.control('mouse_trigger_1_app').currentData(), 'chrome')
        self.w.select('mouse_trigger_1_button', 2)
        self.assertEqual(self.w.control('mouse_trigger_1_button').currentData(), 1)
        self.w.select('mouse_button', 1)
        self.assertEqual(self.w.control('mouse_button').currentData(), 2)
        self.assertEqual(self.w.messages[-1], '该组合已用于额外触发器')
        self.assertEqual(self.cfg, before)
        self.assertEqual(len(self.w.messages), 4)
        self.w.control('mouse_trigger_0_remove').click()
        self.w.select('mouse_button', 1)
        self.assertEqual(self.cfg['mouse_button'], 2)
        self.assertEqual(self.w.control('mouse_trigger_0_app').currentData(), 'chrome')

    def test_trigger_recorder_modifiers_and_click_confirmation(self):
        self.w.build(inputs.mouse)
        self.w.control('add_mouse_trigger').click()
        self.w.control('mouse_trigger_0_passthrough').click()
        self.w.select('mouse_trigger_0_mode', 'click')
        self.assertTrue(self.cfg['mouse_triggers'][0]['passthrough'])
        recorder = self.w.control('mouse_trigger_0_record_mouse')
        recorder.click()
        QTest.mouseClick(recorder, Qt.MouseButton.RightButton)
        self.assertTrue(recorder.recording)
        QTest.mouseClick(recorder, Qt.MouseButton.LeftButton, Qt.ControlModifier | Qt.ShiftModifier)
        item = self.cfg['mouse_triggers'][0]
        self.assertEqual((item['button'], item['mods'], item['mode']), (5, 3, 'release'))
        self.assertFalse(item['passthrough'])
        self.assertFalse(self.w.control('mouse_trigger_0_passthrough').isEnabled())
        self.assertEqual(self.w.control('mouse_trigger_0_mode').findData('click'), -1)
        self.w.control('mouse_trigger_0_modifier_Shift').click()
        self.w.control('mouse_trigger_0_modifier_Ctrl').click()
        self.assertEqual(self.cfg['mouse_triggers'][0]['mods'], 1)
        self.assertTrue(self.w.control('mouse_trigger_0_modifier_Ctrl').isChecked())
        self.w.select('mouse_trigger_0_button', 4)
        self.w.control('mouse_trigger_0_modifier_Ctrl').click()
        self.assertEqual(self.cfg['mouse_triggers'][0]['mods'], 1)
        self.assertEqual(self.w.control('mouse_trigger_0_button').count(), 5)

    def test_extra_timing_remains_editable_with_wheel_or_unbound_primary(self):
        self.w.build(inputs.mouse)
        self.w.select('mouse_button', 6)
        self.w.control('add_mouse_trigger').click()
        self.w.control('mouse_hold_ms').setValue(600)
        self.w.control('mouse_trigger_0_passthrough').click()
        self.w.select('mouse_trigger_0_mode', 'double')
        self.assertFalse(self.cfg['mouse_triggers'][0]['passthrough'])
        self.assertFalse(self.w.control('mouse_trigger_0_passthrough').isEnabled())
        self.w.select('mouse_button', 0)
        self.w.control('mouse_double_ms').setValue(410)
        self.w.control('add_mouse_trigger').click()
        self.assertEqual(self.w.control('mouse_hold_ms').value(), 600)
        self.assertEqual(self.cfg['mouse_double_ms'], 410)
        self.w.select('mouse_button', 3)
        for key in ('mouse_hold_ms', 'mouse_double_ms'):
            self.assertEqual(len(self.w.centralWidget().findChildren(QWidget, key)), 1)

    def test_trigger_limit_and_localized_layout(self):
        self.w.build(inputs.mouse)
        for _ in range(8):
            self.w.control('add_mouse_trigger').click()
        self.assertFalse(self.w.control('add_mouse_trigger').isEnabled())
        self.assertEqual(len({(t['button'], t['mods']) for t in self.cfg['mouse_triggers']}), 8)
        for lang in ('zh', 'en'):
            words.language(lang)
            self.cfg['language'] = lang
            self.w.build(inputs.mouse)
            body = self.w.centralWidget()
            self.assertLessEqual(body.minimumSizeHint().width(), 730)
            if lang == 'en':
                for obj in body.findChildren(QWidget):
                    if isinstance(obj, (QLabel, QPushButton)):
                        self.assertNotRegex(obj.text(), '[\u4e00-\u9fff]')
                    elif isinstance(obj, QComboBox):
                        for i in range(obj.count()):
                            self.assertNotRegex(obj.itemText(i), '[\u4e00-\u9fff]')
        self.w.control('mouse_trigger_4_remove').click()
        self.assertTrue(self.w.control('add_mouse_trigger').isEnabled())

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

    def test_adjuster_draft_is_independent_of_keyboard_dial_rules(self):
        self.w.build(inputs.wheel)
        before = copy.deepcopy(self.cfg)
        self.w.select('wheel_preset', '切换标签页')
        self.w.control('adjuster_name').setText('笔刷大小')
        self.w.select('adjuster_preset', 'Photoshop 笔刷')
        self.assertEqual(self.cfg, before)
        self.w.control('apply_adjuster').click()
        ident, = self.cfg['adjusters']
        item = dict(name='笔刷大小', up=']', down='[')
        self.assertEqual(self.cfg, dict(before, adjusters={ident: item}))
        self.assertEqual(self.w.control('wheel_up').text(), 'Ctrl+Shift+Tab')
        self.w.click('编辑调节器 笔刷大小')
        self.assertEqual(self.w.control('adjuster_preset').currentData(), 'Photoshop 笔刷')
        self.w.control('adjuster_name').setText('时间轴')
        self.w.select('adjuster_preset', 'Premiere 时间轴')
        self.w.control('apply_adjuster').click()
        changed = dict(name='时间轴', up='Right', down='Left')
        self.assertEqual(self.cfg['adjusters'], {ident: changed})
        self.w.click('删除调节器 时间轴')
        self.assertEqual(self.cfg, before)
        self.assertTrue(self.w.draft.step())
        self.assertEqual(self.w.cfg['adjusters'], {ident: changed})
        self.assertTrue(self.w.draft.step(redo=True))
        self.assertEqual(self.w.cfg, before)
        self.assertEqual(self.w.draft.base, before)
        self.assertEqual(self.w.immediate, [])

    def test_adjuster_rename_updates_default_labels_and_protects_bindings(self):
        self.w.build(inputs.wheel)
        self.w.control('adjuster_name').setText('缩放')
        self.w.select('adjuster_preset', '页面缩放')
        self.w.control('apply_adjuster').click()
        ident, = self.cfg['adjusters']
        token = 'OD:dial_user_' + ident
        schema.assign(self.cfg, 0, '8', ['缩放', token])
        schema.assign(self.cfg, 0, '6', ['自定义标签', token])
        self.w.click('编辑调节器 缩放')
        self.w.control('adjuster_name').setText('网页缩放')
        self.w.control('apply_adjuster').click()
        self.assertEqual(self.cfg['layers'][0]['8'], ['网页缩放', token])
        self.assertEqual(self.cfg['layers'][0]['6'], ['自定义标签', token])
        before = copy.deepcopy(self.cfg)
        self.w.click('删除调节器 网页缩放')
        self.assertEqual(self.cfg, before)
        self.assertEqual(self.w.control('adjuster_error').text(), '请先移除调节器的所有绑定')
        self.assertFalse(self.w.control('adjuster_error').isHidden())

    def test_invalid_adjuster_never_enters_draft(self):
        self.w.build(inputs.wheel)
        self.assertEqual(self.w.control('adjuster_preset').findData('禁用'), -1)
        self.assertGreaterEqual(self.w.control('wheel_preset').findData('禁用'), 0)
        self.w.control('adjuster_name').setText('Example')
        self.w.select('adjuster_preset', '系统音量')
        self.w.control('apply_adjuster').click()
        before = copy.deepcopy(self.cfg)
        for name, key in (('', 'Up'), ('调节缩放', 'Up'), ('example', 'Up'), ('关闭', 'Ctrl+W'),
                          ('保留键', 'F13'), ('双向禁用', '禁用'), ('多步', 'Ctrl+C,Ctrl+V')):
            self.w.control('adjuster_name').setText(name)
            self.w.control('adjuster_up').setText(key)
            self.w.control('adjuster_down').setText('禁用')
            self.w.control('apply_adjuster').click()
            self.assertEqual(self.cfg, before)
            self.assertFalse(self.w.control('adjuster_error').isHidden())
            self.assertEqual(self.w.control('adjuster_up').text(), key)
        self.assertEqual(len(self.w.draft.undo), 1)

    def test_adjuster_limit_allows_edit_cancel_and_removal(self):
        self.w.build(inputs.wheel)
        for n in range(12):
            self.w.control('adjuster_name').setText(f'Test {n}')
            self.w.select('adjuster_preset', '页面滚动')
            self.w.control('apply_adjuster').click()
        self.assertEqual(len(self.cfg['adjusters']), 12)
        self.assertFalse(self.w.control('apply_adjuster').isEnabled())
        self.w.click('编辑调节器 Test 11')
        self.assertTrue(self.w.control('apply_adjuster').isEnabled())
        self.w.control('adjuster_up').setText('Ctrl+U')
        self.w.click('删除调节器 Test 2')
        self.assertEqual(self.w.control('adjuster_up').text(), 'Ctrl+U')
        self.w.control('cancel_adjuster').click()
        self.assertEqual(self.w.control('adjuster_name').text(), '')
        self.assertTrue(self.w.control('apply_adjuster').isEnabled())
        self.assertEqual(len(self.cfg['adjusters']), 11)
        self.assertTrue(all(item['up'] == 'Up' for item in self.cfg['adjusters'].values()))

    def test_english_adjuster_fields_preserve_canonical_values(self):
        words.language('en')
        self.cfg['language'] = 'en'
        self.w.build(inputs.wheel)
        self.w.control('adjuster_name').setText('Quieter')
        self.w.control('adjuster_up').setText('Disabled')
        self.w.control('adjuster_down').setText('volume')
        self.w.control('apply_adjuster').click()
        item, = self.cfg['adjusters'].values()
        self.assertEqual(item, dict(name='Quieter', up='禁用', down='音量'))
        self.w.click('Edit adjuster Quieter')
        self.assertEqual(self.w.control('adjuster_up').text(), 'Disabled')
        self.assertEqual(self.w.control('adjuster_down').text(), 'Volume')
        self.assertLessEqual(self.w.centralWidget().minimumSizeHint().width(), 730)
        self.w.control('adjuster_down').setText('Disabled')
        self.w.control('apply_adjuster').click()
        self.assertEqual(self.w.control('adjuster_error').text(), 'Enable at least one scroll direction.')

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
