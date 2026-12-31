"""Mouse binding simulations. No global hooks, HID devices or input injection."""
import ctypes as C
import importlib.util
import os
from pathlib import Path
from queue import Queue
import sys
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
import pad_mouse as mouse


class MouseInputs(unittest.TestCase):
    def setUp(self):
        self.router = SimpleNamespace(generation=0, mouse_menu=False, enabled=Event(), q=Queue(), menu=None)
        self.win = SimpleNamespace(HookCallback=lambda f: f, foreground=lambda: self.target, u=Mock())
        self.win.u.CallNextHookEx.return_value = 0
        self.win.u.GetAsyncKeyState.side_effect = lambda vk: -32768 if vk in self.keys else 0
        self.win.u.GetForegroundWindow.side_effect = lambda: self.target[0]
        self.clock = 20
        self.keys = set()
        self.target = (123, os.getpid() + 42)
        with patch.dict(sys.modules, pad_win=self.win):
            self.mouse = mouse.Mouse(self.router)
        self.mouse.thread = Mock()  # never start the native pump
        clock = patch.object(mouse, 'time', SimpleNamespace(monotonic=lambda: self.clock))
        clock.start()
        self.addCleanup(clock.stop)

    def config(self, button, mods=0, **extra):
        self.mouse.configure(dict(mouse_button=button, mouse_mods=mods, **extra))

    def send(self, msg, data=0, flags=0, code=0):
        event = (C.c_int32 * 6)(-640, 820, data << 16, flags)
        return self.mouse.receive(code, msg, C.addressof(event))

    def menu(self):
        self.target = (23, os.getpid())
        self.router.enabled.set()
        self.router.generation += 1
        self.router.mouse_menu = True
        self.router.menu = 23

    def events(self):
        return list(self.router.q.queue)

    def test_validation_and_legacy_defaults(self):
        for cfg in ({}, dict(mouse_button=1), dict(mouse_button=2, mouse_gesture='double')):
            mouse.validate_mouse(cfg)
        for button in mouse.BUTTONS:
            mouse.validate_mouse(dict(mouse_button=button, mouse_mods=3))
        for button in (5, *mouse.WHEELS):
            with self.assertRaises(ValueError):
                mouse.validate_mouse(dict(mouse_button=button))
        for key, invalid in [('mouse_mods', (-1, 8, True, 1.5)), ('mouse_button', (9, 11, '1', True)),
                             ('mouse_gesture', ('click', 'wheel')), ('mouse_hold_ms', (149, 1501)),
                             ('mouse_double_ms', (149, 701)), ('mouse_wheel', ('auto', None)),
                             ('mouse_enabled', (1, 'yes')), ('wheel_enabled', (1, 'true'))]:
            for value in invalid:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    mouse.validate_mouse({key: value})
        with self.assertRaises(ValueError):
            self.config(5, 1, mouse_hold_click=True)
        self.assertEqual(mouse.describe_input(3, 5), 'Ctrl + Alt + 中键')
        self.assertEqual(mouse.BUTTONS_EN.keys(), mouse.BUTTONS.keys())
        self.assertEqual(mouse.describe_input(10, 3, 'en'), 'Ctrl + Shift + Tilt right')

    def test_binding_conflicts_and_unsafe_clicks(self):
        row = dict(button=1, mods=0, app='', ring='A', mode='release')
        self.config(2, mouse_triggers=[row,dict(row, app='codex')])
        for items in [[row,row], [dict(row,button=2)], [dict(row,button=5)],
                      [dict(row,button=4)], [dict(row,button=True)], [dict(row,mods=8)],
                      [dict(row,button=5,mods=1,mode='click')], [dict(row,mode='double',passthrough=True)],
                      [dict(row,mods=1,passthrough=True)], [dict(row,mode='unknown')],
                      [dict(row,app=str(i)) for i in range(9)], None, [None]]:
            with self.subTest(items=items), self.assertRaises(ValueError):
                self.config(2, mouse_triggers=items)
        for params in [dict(mouse_passthrough=1),dict(mouse_passthrough=True,mouse_gesture='double')]:
            with self.assertRaises(ValueError):
                self.config(2, **params)

    def test_specific_app_beats_fallback_and_primary_keeps_release(self):
        row=dict(button=1,mods=0,app='',ring='Editing',mode='hold')
        scoped=dict(row,app='codex',ring='Codex',mode='click')
        self.config(2,mouse_release=True,mouse_triggers=[row,scoped])
        for name,button,expected in [('Codex',1,scoped),('Chrome',1,row),('Codex',2,None)]:
            self.win.window_app=lambda target:name
            self.assertEqual(self.send(mouse.DOWN,button),1)
            self.clock+=.5
            self.mouse.tick()
            kind,payload=self.router.q.get_nowait()
            if expected:
                self.assertEqual((kind,payload[-1]),('mouse_trigger',expected))
            else:
                self.assertEqual(kind,'mouse_show')
            self.assertEqual(self.mouse.release,expected is None)
            self.assertEqual(self.mouse.hold_click,expected==scoped)
            self.send(mouse.UP,button)
            if expected!=row:
                self.assertEqual(self.router.q.get_nowait()[0],'mouse_release')
            self.assertFalse(self.events())

    def test_extra_without_primary_and_pause(self):
        row=dict(button=3,mods=1,app='code',ring='',mode='release')
        self.config(0, mouse_triggers=[row])
        self.assertTrue(self.mouse.bound)
        self.keys={17}
        self.win.window_app=lambda target:'codex'
        self.assertEqual(self.send(0x207),0)
        self.assertEqual(self.send(0x208),0)
        self.win.window_app=lambda target:'Code'
        self.assertEqual(self.send(0x207),1)
        self.clock+=.2
        self.config(0, mouse_triggers=[row], mouse_enabled=False)
        self.assertFalse(self.mouse.bound)
        self.assertEqual(self.send(0x208),1)
        self.assertEqual(self.send(0x207),0)
        self.assertFalse(self.events())

    def test_doubles_do_not_mix_across_buttons_or_modifiers(self):
        row=dict(button=1,mods=0,app='',ring='A',mode='double')
        self.config(2, mouse_gesture='double',mouse_triggers=[row,dict(row,mods=1)])
        for key,ctrl in [(2,False),(1,False),(1,True),(1,True)]:
            self.keys={17} if ctrl else set()
            for msg in (mouse.DOWN, mouse.UP):
                self.assertEqual(self.send(msg,key),1)
                self.clock+=.04
        self.assertEqual(len(self.events()),1)
        self.assertEqual(self.events()[0][1][-1]['mods'],1)

    def test_pass_short_click_only_on_matching_window_and_no_modifier(self):
        self.win.click_window=lambda *args:42
        row=dict(button=1,mods=0,app='',ring='',mode='release',passthrough=True)
        self.config(2,mouse_passthrough=True,mouse_triggers=[row])
        for key in (1,2):
            self.send(mouse.DOWN,key)
            self.clock+=.06
            self.send(mouse.UP,key)
            self.assertEqual(self.router.q.get_nowait(),
                             ('mouse_tap',(self.target,0,self.clock,key,42,-640,820)))
        for why in ('modifier','window','epoch','scroll','drag','reconfigure'):
            self.keys.clear()
            self.send(mouse.DOWN,1)
            self.clock+=.04
            if why=='modifier':self.keys={16}
            if why=='window':self.target=(456,self.target[1])
            if why=='epoch':self.router.generation+=1
            if why=='scroll':self.send(mouse.WHEEL,120)
            if why=='reconfigure':self.config(2,mouse_triggers=[row])
            if why=='drag':
                event=(C.c_int32*6)(-641,912,1<<16,0)
                self.mouse.receive(0,mouse.UP,C.addressof(event))
            else:self.send(mouse.UP,1)
            self.assertFalse(self.events(),why)
        self.send(mouse.DOWN,1)
        self.clock+=.5
        self.mouse.tick()
        self.send(mouse.UP,1)
        self.assertEqual([x[0] for x in self.events()],['mouse_trigger','mouse_release'])

    def test_buttons_open_once_and_keep_release_coordinates(self):
        for button, down, up, data in ((1, mouse.DOWN, mouse.UP, 1), (2, mouse.DOWN, mouse.UP, 2),
                                      (3, 0x207, 0x208, 0), (4, 0x204, 0x205, 0), (5, 0x201, 0x202, 0)):
            with self.subTest(button=button):
                self.config(button, 3, mouse_release=True, mouse_hold_ms=600)
                self.keys = {16, 17}
                self.assertEqual(self.send(down, data), 1)
                self.clock += .5
                self.mouse.tick()
                self.assertFalse(self.events())
                self.clock += .11
                self.mouse.tick()
                self.mouse.tick()
                self.keys.clear()  # let go of modifiers before releasing the mouse
                self.assertEqual(self.send(up, data), 1)
                self.assertEqual(self.send(up, data), 0)
                self.assertEqual(len(self.events()), 2)
                show, release = self.router.q.get_nowait(), self.router.q.get_nowait()
                self.assertEqual((show[0], release[0]), ('mouse_show', 'mouse_release'))
                self.assertEqual(release[1][:3], (show[1][-1], -640, 820))

    def test_exact_modifiers_and_unpaired_ups(self):
        self.config(5, 1)
        for keys in (set(), {16}, {16, 17}, {17, 18}, {17, 91}, {17, 92}):
            self.keys = keys
            self.assertEqual(self.send(0x201), 0)
            self.keys = {17}
            self.assertEqual(self.send(0x202), 0)
        self.assertEqual(self.send(0x201), 1)
        self.keys.clear()
        self.clock += .1
        self.assertEqual(self.send(0x202), 1)
        self.assertFalse(self.events())
        self.menu()
        self.assertEqual(self.send(0x201), 0)
        self.assertEqual(self.send(0x202), 0)

    def test_unrelated_injected_and_disabled_are_passed_through(self):
        self.config(3)
        for msg, data in ((0x200, 0), (mouse.DOWN, 3), (mouse.DOWN, 1), (0x201, 0), (mouse.WHEEL, 120)):
            self.assertEqual(self.send(msg, data), 0)
        self.assertEqual(self.send(0x207, flags=1), 0)
        self.assertEqual(self.send(0x207, code=-1), 0)
        self.assertFalse(self.win.u.GetAsyncKeyState.called)
        self.config(3, mouse_enabled=False)
        self.assertEqual(self.send(0x207), 0)
        self.menu()
        self.assertEqual(self.send(mouse.WHEEL, 120), 0)
        self.assertFalse(self.events())

    def test_process_exclusion_and_focus_loss(self):
        self.config(2)
        original = self.target
        self.mouse.ignore_pid = 791
        for pid in (os.getpid(), 791, 0):
            self.target = (23, pid)
            self.assertEqual(self.send(mouse.DOWN, 2), 0)
            self.assertEqual(self.send(mouse.UP, 2), 0)
        self.target = original
        self.assertEqual(self.send(mouse.DOWN, 2), 1)
        self.target = (42, 33)
        self.clock += .45
        self.mouse.tick()
        self.target = original
        self.assertEqual(self.send(mouse.UP, 2), 1)
        self.assertFalse(self.events())

    def test_reconfigure_during_gesture(self):
        self.config(3)
        self.assertEqual(self.send(0x207), 1)
        self.config(4)
        self.clock += .45
        self.mouse.tick()
        self.assertEqual(self.send(0x208), 1)
        self.assertEqual(self.send(0x207), 0)
        self.assertFalse(self.events())

    def test_pump_disables_after_pairing_a_reserved_release(self):
        self.config(4)
        self.router.stop = Mock()
        self.router.stop.is_set.side_effect = (False, False, False, True)
        self.win.k = Mock()
        self.win.u.SetWindowsHookExW.return_value = 88
        self.win.u.PeekMessageW.return_value = 0

        def pump(*args):
            if self.mouse.setting[0]:
                self.assertEqual(self.send(0x204), 1)
                self.config(4, mouse_enabled=False)
            else:
                self.assertEqual(self.send(0x201), 0)
                self.assertEqual(self.send(0x202), 0)
                self.assertEqual(self.send(0x205), 1)

        self.win.u.MsgWaitForMultipleObjectsEx.side_effect = pump
        self.mouse.loop()
        self.win.u.UnhookWindowsHookEx.assert_called_once_with(88)
        self.assertEqual(self.win.u.MsgWaitForMultipleObjectsEx.call_count, 2)
        self.assertFalse(self.events())

    def test_lost_up_does_not_swallow_a_later_plain_left_click(self):
        self.config(5, 1)
        self.keys = {17}
        self.assertEqual(self.send(0x201), 1)
        self.keys.clear()
        self.assertEqual(self.send(0x201), 0)
        self.assertEqual(self.send(0x202), 0)
        self.clock += .6
        self.mouse.tick()
        self.assertFalse(self.events())

    def test_change_during_modifier_check_cannot_capture_plain_left(self):
        self.config(5, 1)
        def change(vk):
            self.config(3)
            return 0
        self.win.u.GetAsyncKeyState.side_effect = change
        self.assertEqual(self.send(0x201), 0)
        self.assertEqual(self.send(0x202), 0)
        self.assertFalse(self.events())

    def test_double_requires_same_window_and_exact_binding(self):
        self.config(4, 4, mouse_gesture='double', mouse_double_ms=215, mouse_release=True)
        self.keys = {18}
        for i in range(4):
            pressed = self.clock
            self.assertEqual(self.send(0x204), 1)
            self.clock += .05
            self.assertEqual(self.send(0x205), 1)
            self.clock += .22 if i == 1 else .18
            if i == 0:
                self.target = (78, 630)
        self.assertEqual(self.events(), [('mouse_show', (self.target, 0, pressed, None))])

    def test_cancellation_does_not_leak_context_click_or_execute(self):
        self.config(3, mouse_release=True)
        self.send(0x207)
        self.clock += .5
        self.mouse.tick()
        self.menu()
        self.assertEqual(self.send(0x204), 1)
        self.router.enabled.clear()
        self.assertEqual(self.send(0x205), 1)
        self.assertEqual(self.send(0x208), 1)
        self.assertEqual([name for name, _ in self.events()], ['mouse_show', 'mouse_cancel'])

    def test_wheel_direction_and_paging_priority(self):
        for button, msg, delta in ((6, mouse.WHEEL, 120), (7, mouse.WHEEL, -120),
                                   (8, mouse.HWHEEL, -120), (10, mouse.HWHEEL, 120)):
            self.config(button, 2, mouse_release=True, mouse_hold_click=True)
            self.keys.clear()
            self.assertEqual(self.send(msg, delta), 0)
            self.keys = {16}
            self.assertEqual(self.send(msg, -delta), 0)
            self.assertEqual(self.send(msg, delta), 1)
            self.assertEqual(self.send(msg, delta), 1)
            self.assertEqual(self.events(), [('mouse_show', (self.target, 0, self.clock, None))])
            self.router.q.get_nowait()
        self.config(6, 2)
        self.menu()
        self.assertEqual(self.send(mouse.WHEEL, 240), 1)
        self.assertEqual(self.send(mouse.HWHEEL, 120), 0)
        self.assertEqual(self.events(), [('mouse_wheel', (-2, 1))])

    def test_wheel_fragments_ignore_gaps_and_direction_change(self):
        self.config(7, 1)
        self.keys = {17}
        for delta in (-60, 60, -60):
            self.send(mouse.WHEEL, delta)
        self.clock += .27
        self.send(mouse.WHEEL, -60)
        self.assertFalse(self.events())
        self.send(mouse.WHEEL, -60)
        self.assertEqual(len(self.events()), 1)
        self.menu()
        for delta in (40, 40, 40):
            self.send(mouse.WHEEL, delta)
        self.assertEqual(self.events()[-1], ('mouse_wheel', (-1, 1)))

    def test_wheel_disabled_and_editor_wheel_bypass(self):
        self.keys = {17}
        self.config(6, 1)
        self.mouse.ignore_pid = self.target[1]
        self.assertEqual(self.send(mouse.WHEEL, 120), 0)
        self.mouse.ignore_pid = None
        for options in (dict(wheel_enabled=False), dict(mouse_wheel='off')):
            self.config(6, 1, **options)
            self.assertEqual(self.send(mouse.WHEEL, 120), 0)
        self.menu()
        self.assertEqual(self.send(mouse.WHEEL, 120), 0)
        self.assertFalse(self.events())


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'Qt editor is optional')
class RecorderInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication(['OrbitPad', '-platform', 'offscreen'])

    def setUp(self):
        self.result = Mock()
        self.button = mouse.make_recorder(None, self.result)
        self.addCleanup(self.button.deleteLater)
        self.button.click()

    def test_click_records_once_without_rearming(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt
        for key, button in enumerate((Qt.MouseButton.BackButton, Qt.MouseButton.ForwardButton,
                                      Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton,
                                      Qt.MouseButton.LeftButton), start=1):
            if key > 1:
                self.button.click()
            QTest.mouseClick(self.button, button, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
            self.result.assert_called_once_with(key, 5)
            self.assertFalse(self.button.recording)
            self.result.reset_mock()

    def test_unmodified_left_retry_and_esc(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt
        QTest.mouseClick(self.button, Qt.MouseButton.LeftButton)
        self.assertTrue(self.button.recording)
        QTest.keyClick(self.button, Qt.Key.Key_Escape)
        self.assertFalse(self.button.recording)
        self.result.assert_not_called()

    def test_wheel_input_and_modifier_filtering(self):
        from PySide6.QtCore import Qt, QPoint, QPointF
        from PySide6.QtGui import QWheelEvent

        def wheel(x, y, modifiers):
            event = QWheelEvent(QPointF(2, 2), QPointF(2, 2), QPoint(), QPoint(x, y), Qt.MouseButton.NoButton,
                                modifiers, Qt.ScrollPhase.NoScrollPhase, False)
            self.app.sendEvent(self.button, event)

        wheel(0, -120, Qt.KeyboardModifier.NoModifier)
        self.assertTrue(self.button.recording)
        self.result.assert_not_called()
        wheel(0, -120, Qt.KeyboardModifier.ControlModifier)
        self.result.assert_called_once_with(7, 1)
        self.button.click()
        wheel(120, 0, Qt.KeyboardModifier.AltModifier)
        self.result.assert_called_with(10, 4)

    def test_losing_focus_or_timeout_stops_capture(self):
        from PySide6.QtCore import QEvent
        from PySide6.QtGui import QFocusEvent
        self.app.sendEvent(self.button, QFocusEvent(QEvent.Type.FocusOut))
        self.assertFalse(self.button.recording)
        self.button.click()
        self.button.timer.timeout.emit()
        self.assertFalse(self.button.recording)
        self.result.assert_not_called()

    def test_english_recorder(self):
        button = mouse.make_recorder(None, self.result, language='en')
        self.addCleanup(button.deleteLater)
        self.assertEqual(button.text(), 'Record input')
        button.click()
        self.assertEqual(button.text(), 'Click or scroll')
        button.cancel()
        self.assertEqual(button.text(), 'Record input')


if __name__ == '__main__':
    unittest.main()
