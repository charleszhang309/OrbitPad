"""Simulated Windows input only. Never send a key or start a real process."""
from datetime import datetime
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
import pad_catalog as catalog
import pad_runner as runner
import pad_win as win


class Clock:
    def __init__(self):
        self.ms = 0
        self.pending = []

    def after(self, delay, callback):
        self.pending.append((self.ms + delay, callback))
        self.pending.sort(key=lambda event: event[0])

    def tick(self):
        self.ms, callback = self.pending.pop(0)
        callback()

    def drain(self):
        for _ in range(5000):
            if not self.pending:
                return
            self.tick()
        raise AssertionError('timer queue did not settle')


def item(kind, value):
    return {'type': kind, 'value': value}


def macro(*steps, app=''):
    return {'macros': {'x': {'name': '演示', 'steps': list(steps), 'app': app}}}


def single(kind, value):
    return {'custom_actions': {'x': {'name': '演示', **item(kind, value)}}}


class Runner(unittest.TestCase):
    def setUp(self):
        self.target = (222, 333)
        self.clock = Clock()
        self.center = SimpleNamespace(root=self.clock, cfg={}, busy=False, visible=False,
                                      router=SimpleNamespace(generation=7), notice=Mock())
        self.done = Mock()
        self.pressed = set()
        self.events = []
        self.user = self.enterContext(patch.object(win, 'u'))
        self.kernel = self.enterContext(patch.object(win, 'k'))
        self.kernel.GetDriveTypeW.return_value = 3
        self.user.GetWindowLongW.return_value = 0
        self.user.GetAsyncKeyState.side_effect = lambda key: 0x8000 if key in self.pressed else 0
        self.user.MapVirtualKeyW.return_value = 0
        self.user.SendInput.side_effect = self.record
        self.fg = self.enterContext(patch.object(win, 'foreground', return_value=self.target))
        self.exe = self.enterContext(patch.object(win, 'exe', return_value='ChatGPT'))
        self.os = self.enterContext(patch.object(runner, 'os'))
        self.os.getpid.return_value = 444
        self.shell = self.enterContext(patch.object(runner, 'subprocess'))
        self.enterContext(patch.object(runner, 'time', SimpleNamespace(monotonic=lambda: self.clock.ms / 1000)))
        self.enterContext(patch.object(runner, 'datetime')).now.return_value = datetime(2026, 5, 4, 3, 2, 1)

    def record(self, size, events, stride):
        self.events.append([(i.value.kb.vk, i.value.kb.scan, i.value.kb.flags) for i in events])
        return size

    def text(self):
        return b''.join(scan.to_bytes(2, 'little') for batch in self.events
                        for vk, scan, flags in batch if flags == 4).decode('utf-16-le')

    def start(self, cfg, token='OM:x', **kwargs):
        return runner.run(self.center, token, self.target, cfg=cfg, on_done=self.done, **kwargs)

    def test_macro_draft_cannot_disable_saved_exclusions(self):
        self.center.cfg={'excluded_apps':['chatgpt']}
        self.assertFalse(self.start(macro(item('key','Ctrl+A'))))
        self.assertFalse(self.events)

    def test_running_macro_rechecks_saved_and_draft_policies(self):
        for source in ('cfg','saved_profile'):
            with self.subTest(source=source):
                self.center.cfg={}
                self.center.saved_profile={}
                self.events.clear()
                self.assertTrue(self.start(macro(item('key','Ctrl+A'),item('key','Ctrl+B'))))
                getattr(self.center,source)['excluded_apps']=['chatgpt']
                self.clock.drain()
                self.assertEqual(len(self.events),1)
                self.assertFalse(self.center.busy)

    def test_preview_detaches_draft_and_never_touches_the_platform(self):
        cfg = macro(item('key', 'shift+ctrl+p'), item('delay', 300), item('text', ' 你好 '))
        plan = runner.preview(cfg, 'OM:x')
        self.assertEqual(plan[0]['value'], 'Ctrl+Shift+P')
        plan[2]['value'] = 'changed'
        self.assertEqual(cfg['macros']['x']['steps'][0]['value'], 'shift+ctrl+p')
        self.assertEqual(runner.preview(cfg, 'OM:x', 2), [item('text', ' 你好 ')])
        self.assertEqual(runner.preview(single('app', r'C:\Tools\UI.exe'), 'OX:x'),
                         [item('app', r'C:\Tools\UI.exe')])
        for bad in (-1, 3, True, '1'):
            with self.assertRaises(ValueError):
                runner.preview(cfg, 'OM:x', bad)
        for mock in (self.user, self.kernel, self.exe, self.fg, self.os, self.shell):
            self.assertFalse(mock.mock_calls)

    def test_every_catalog_action_or_delegation(self):
        for token, (_, shortcut, _, group) in catalog.BUILTINS.items():
            with self.subTest(token=token):
                self.events.clear()
                self.done.reset_mock()
                ok = self.start({}, token)
                self.assertEqual(ok, group != 'OrbitPad')
                self.done.assert_called_once()
                self.assertEqual(self.done.call_args.args[0], ok)
                if not shortcut.startswith('@'):
                    keys = catalog.builtin_keys(token)
                    self.assertEqual([v for v, _, _ in self.events[0]], keys + keys[::-1])
                    self.assertEqual([flag & 2 for _, _, flag in self.events[0]],
                                     [0] * len(keys) + [2] * len(keys))
                elif shortcut in ('@date', '@time', '@datetime'):
                    self.assertEqual(self.text(), {'@date': '2026-05-04', '@time': '03:02:01',
                                                   '@datetime': '2026-05-04 03:02:01'}[shortcut])
                else:
                    self.assertFalse(self.events)
                self.assertFalse(self.center.busy)
        self.user.ShowWindowAsync.assert_called_once()
        self.user.SetWindowPos.assert_called_once()
        self.assertEqual(self.user.SetWindowPos.call_args.args[0].value, self.target[0])
        first = self.user.SetWindowPos.call_args.args[1].value
        self.user.GetWindowLongW.return_value = 8
        self.assertTrue(self.start({}, 'OD:pin'))
        self.assertEqual(self.user.SetWindowPos.call_args.args[1].value, first - 1)

    def test_pin_reports_readback_to_local_overlay(self):
        self.center.pin_status=Mock()
        self.user.GetWindowLongW.side_effect=[0,8,8,0]
        for anchor in [(-300,144),None]:
            self.assertTrue(runner.run(self.center,'OD:pin',self.target,hint_anchor=anchor))
        self.assertEqual(self.center.pin_status.call_args_list,[call(True,(-300,144)),call(False,None)])
        self.center.notice.assert_not_called()

    def test_pin_hint_replaces_previous_timeout(self):
        from pad_meter import PinHint
        root=Mock()
        root.winfo_pointerxy.return_value=(-10,600)
        root.after.side_effect=['first','second']
        hint=PinHint(root)
        with patch.object(hint,'show') as show:
            hint.flash(True)
            hint.flash(False)
            root.after_cancel.assert_called_once_with('first')
            self.assertEqual(show.call_args.args[1],(-10,600))
            self.assertTrue(show.call_args.kwargs['near'])
            root.after.assert_called_with(2000,hint.hide)
            hint.close()
            root.after_cancel.assert_called_with('second')

    def test_invalid_or_changed_target_rejected(self):
        for target in (None, 1, (0, 1), (1, 0), (1, 444), (222, 334), (223, 333), (True, 2)):
            with self.subTest(target=target):
                self.assertFalse(runner.run(self.center, 'OD:copy', target))
                self.assertFalse(self.center.busy)
        self.center.visible = True
        self.assertFalse(self.start({}, 'OD:copy'))
        self.center.visible = False
        self.center.busy = True
        self.assertFalse(self.start({}, 'OD:copy'))
        self.assertTrue(self.center.busy)
        self.assertFalse(self.events)

    def test_invalid_steps_fail_before_first_effect(self):
        bad = [('key', s) for s in ('Enter', 'Ctrl+Enter', 'Ctrl+C>Ctrl+V', 'F14', 'Alt+F4',
                                    'Ctrl+Alt+Space', 'Ctrl+C@180', 'Ctrl+C@200')]
        bad += [('text', s) for s in ('', 'a\nb', 'hello\r', 'a\0b', 'x' * 2049)]
        bad += [('delay', s) for s in (9, 60001, 1.5, True)]
        bad += [('builtin', 'OD:picker'), ('builtin', 'OM:x'), ('key', 'OP:voice'),
                ('builtin', 'OD:rejected'), ('command', 'ignored'), ('macro', 'OM:x')]
        for kind, value in bad:
            with self.subTest(kind=kind, value=str(value)[:20]):
                self.assertFalse(self.start(macro(item('key', 'Ctrl+C'), item(kind, value))))
                self.assertFalse(self.center.busy)
        for cfg, token in (({}, 'OX:x'), ({}, 'OM:x'), ({}, 'OP:voice'),
                           (single('builtin', 'OD:copy'), 'OX:x'), ({'macros': []}, 'OM:x'),
                           (macro(), 'OM:x'), (macro(*[item('key', 'Ctrl+C')] * 51), 'OM:x')):
            self.assertFalse(self.start(cfg, token))
        self.assertFalse(self.events or self.clock.pending)

    def test_malformed_library_entries_raise_validation_errors(self):
        for cfg in (None, {'macros': {1: {}}}, {'macros': {'x': {}}},
                    {'custom_actions': {'x': {'name': '坏动作', 'type': []}}},
                    {'custom_actions': {'x': {'name': '坏动作', 'type': 'text'}}},
                    macro(item([], 'x')), macro(item('text', 'x'), app=[]),
                    macro(item('text', 'x'), app='bad/path')):
            with self.subTest(cfg=cfg), self.assertRaises(ValueError):
                catalog.validate(cfg)

    def test_text_unicode_never_posts_enter_or_uses_clipboard(self):
        value = '图' * 127 + '🍎🍏 引号"‘% & + \\ {Enter}'
        self.assertTrue(self.start(single('text', value), 'OX:x'))
        self.clock.drain()
        self.assertEqual(self.text(), value)
        self.assertEqual(len(self.events), 2)
        for batch in self.events:
            for i in range(0, len(batch), 2):
                vk, unit, flag = batch[i]
                self.assertEqual((vk, flag), (0, 4))
                self.assertEqual(batch[i + 1], (0, unit, 6))
        self.user.OpenClipboard.assert_not_called()
        self.user.SetClipboardData.assert_not_called()
        self.done.assert_called_once_with(True, '执行完成')

    def test_full_draft_and_single_step_follow_same_app_filter(self):
        cfg = macro(item('text', 'first'), item('builtin', 'OD:copy'), item('delay', 40),
                    item('key', 'ctrl+V'), app='chatgpt')
        self.exe.return_value = 'Other'
        self.assertFalse(self.start(cfg, step=1))
        self.assertFalse(self.start(cfg))
        self.assertFalse(self.events)
        self.exe.return_value = 'ChatGPT'
        self.assertTrue(self.start(cfg, step=1))
        self.assertEqual([v for v, _, _ in self.events.pop()], [17, 67, 67, 17])
        self.assertTrue(self.start(cfg))
        cfg['macros']['x']['steps'][3]['value'] = 'Ctrl+A'
        self.clock.drain()
        self.assertEqual(self.text(), 'first')
        self.assertEqual([v for v, _, _ in self.events[-1]], [17, 86, 86, 17])
        self.assertIn(self.clock.ms, (220, 221, 222))
        self.assertFalse(self.center.busy)

    def test_focus_epoch_menu_and_escape_cancel_even_while_waiting(self):
        for cause in ('focus', 'epoch', 'menu', 'escape'):
            with self.subTest(cause=cause):
                self.done.reset_mock()
                self.fg.return_value = self.target
                self.center.visible = False
                self.pressed.clear()
                self.assertTrue(self.start(macro(item('delay', 60000), item('text', 'cancel'))))
                if cause == 'focus':
                    self.fg.return_value = (555, 333)
                elif cause == 'epoch':
                    self.center.router.generation += 1
                elif cause == 'menu':
                    self.center.visible = True
                else:
                    self.pressed.add(27)
                self.clock.tick()
                self.assertFalse(self.center.busy or self.clock.pending)
                self.done.assert_called_once()
                self.assertFalse(self.done.call_args.args[0])
        self.assertFalse(self.events)

    def test_live_config_escape_tap_and_reentrant_completion(self):
        self.center.cfg = macro(item('delay', 1000), item('text', 'should not run'))
        esc = iter([1, 0, 1])  # stale tap on entry, then a new quick tap during the wait
        self.user.GetAsyncKeyState.side_effect = lambda key: next(esc, 0) if key == 27 else 0

        def complete(ok, message):
            self.assertFalse(ok)
            self.assertIn('Esc', message)
            self.assertFalse(self.center.busy)
            self.assertTrue(runner.run(self.center, 'OD:copy', self.target))

        self.assertTrue(runner.run(self.center, 'OM:x', self.target, on_done=complete))
        self.clock.drain()
        self.assertEqual(self.clock.ms, 16)
        self.assertEqual([v for v, _, _ in self.events.pop()], [17, 67, 67, 17])
        self.assertFalse(self.events)

    def test_change_of_target_during_path_resolution_prevents_launch(self):
        def resolve(kind, value):
            self.fg.return_value = (888, 333)
            return Path(value)
        with patch.object(runner, '_local_path', side_effect=resolve):
            self.assertFalse(self.start(single('app', r'C:\Tools\app.exe'), 'OX:x'))
        self.shell.Popen.assert_not_called()
        self.assertFalse(self.center.busy)

    def test_partial_failure_held_modifiers_and_mid_text_focus_loss(self):
        self.pressed.add(17)
        self.assertFalse(self.start(single('text', 'no'), 'OX:x'))
        self.assertFalse(self.start({}, 'OD:copy'))
        self.assertFalse(self.events)
        self.pressed.clear()
        self.assertTrue(self.start(single('text', 'a' * 200), 'OX:x'))
        self.fg.return_value = (777, 333)
        self.clock.drain()
        self.assertEqual(self.text(), 'a' * 128)
        self.fg.return_value = self.target
        self.user.SendInput.side_effect = lambda size, data, stride: size - 1
        self.assertFalse(self.start(macro(item('key', 'Ctrl+A'), item('text', 'no'))))
        self.assertFalse(self.start(single('text', 'no'), 'OX:x'))
        self.assertFalse(self.center.busy or self.clock.pending)

    def test_stop_reentry_and_old_timer_are_isolated(self):
        self.assertFalse(runner.stop(self.center))
        self.assertTrue(self.start(macro(item('delay', 100), item('text', 'old'))))
        self.assertFalse(runner.run(self.center, 'OD:copy', self.target))
        self.assertTrue(self.center.busy)
        self.assertTrue(runner.stop(self.center))
        self.done.assert_called_once_with(False, '已停止执行')
        self.assertFalse(runner.stop(self.center))
        self.assertTrue(self.start(macro(item('delay', 80), item('text', 'new'))))
        self.clock.tick()  # previous timer
        self.assertTrue(self.center.busy)
        self.clock.drain()
        self.assertEqual(self.text(), 'new')
        self.assertEqual(self.done.call_count, 2)
        self.assertFalse(self.center.busy)

    def test_launch_scope_and_error_handling(self):
        bad_urls = ['mailto:hello', 'file:///C:/stuff', 'https://user:abc@site.com',
                    'https://@site.com', 'https://a.com:99999', 'https://host/ a',
                    'https://site.com\\x', 'javascript:alert(1)', 'http:missing']
        bad_files = [r'\\host\share\a.pdf', 'https://site.com/a.txt', 'x.txt', r'C:\a.pdf:stream',
                     r'C:\user\..\x.txt', r'C:\x.exe.', r'C:\nul.txt', r'C:\a.pyw',
                     r'C:\x.ps1', r'C:\x.cmd', r'C:\x.lnk', r'C:\x.exe', r'C:\x.vbs']
        for kind, values in [('url', bad_urls), ('file', bad_files),
                             ('app', [r'C:\a.exe --unsafe', '"C:\\x.exe"', r'C:\x.bat', 'tool.exe'])]:
            for value in values:
                with self.subTest(kind=kind, value=value):
                    self.assertFalse(self.start(single(kind, value), 'OX:x'))
        self.kernel.GetDriveTypeW.assert_not_called()
        self.os.startfile.assert_not_called()
        self.shell.Popen.assert_not_called()
        url = 'https://example.com/s?q=a&x=b'
        self.assertTrue(self.start(single('url', url), 'OX:x'))
        self.os.startfile.assert_called_once_with(url, 'open')
        self.os.startfile.side_effect = OSError('private launch details')
        self.assertFalse(self.start(macro(item('url', url), item('text', 'no'))))
        self.assertNotIn('private', self.done.call_args.args[1])
        self.assertFalse(self.center.busy or self.clock.pending or self.events)

    def test_drive_and_resolved_file_guards_no_real_disk(self):
        name = r'C:\Local Files\demo.pdf'
        self.kernel.GetDriveTypeW.return_value = 4
        with patch.object(Path, 'resolve', side_effect=AssertionError) as resolve:
            self.assertFalse(self.start(single('file', name), 'OX:x'))
            resolve.assert_not_called()
        self.kernel.GetDriveTypeW.return_value = 3
        with patch.object(Path, 'resolve', return_value=Path(r'C:\changed\evil.cmd')):
            self.assertFalse(self.start(single('file', name), 'OX:x'))
        with patch.object(Path, 'resolve', return_value=Path(r'\\server\share\app.exe')):
            self.assertFalse(self.start(single('app', r'C:\demo.exe'), 'OX:x'))
        with (patch.object(Path, 'resolve', autospec=True, side_effect=lambda p, **kw: p),
              patch.object(Path, 'is_dir', return_value=False) as folder,
              patch.object(Path, 'is_file', return_value=True)):
            self.assertFalse(self.start(single('file', r'C:\unknown.unsafe'), 'OX:x'))
            self.os.startfile.assert_not_called()
            self.shell.Popen.assert_not_called()
            program = r'C:\Program Files\A & B\demo.exe'
            self.assertTrue(self.start(single('app', program), 'OX:x'))
            self.shell.Popen.assert_called_once_with([program], shell=False)
            self.assertTrue(self.start(single('file', name), 'OX:x'))
            folder.return_value = True
            self.assertTrue(self.start(single('file', r'C:\Folder'), 'OX:x'))
            self.assertEqual(self.os.startfile.call_args_list, [call(name, 'open'), call(r'C:\Folder', 'open')])


if __name__ == '__main__':
    unittest.main()
