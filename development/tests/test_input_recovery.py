"""Simulated device changes, delayed input and foreground geometry. No native hooks."""
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
import pad_center as pc
import pad_mouse
import pad_profiles as pf
import pad_routes
import pad_win as win
import studio_schema as model


class Recovery(unittest.TestCase):
    def setUp(self):
        self.target = (123, os.getpid() + 123)
        self.menu = (456, os.getpid())
        self.fg = self.enterContext(patch.object(win, 'foreground', return_value=self.target))
        self.u = self.enterContext(patch.object(win, 'u'))
        self.u.GetAsyncKeyState.return_value = 0
        self.u.GetAncestor.return_value = self.menu[0]
        self.u.GetForegroundWindow.side_effect = lambda: self.fg.return_value[0]
        self.enterContext(patch.object(win, 'diag'))
        self.enterContext(patch.object(win, 'window_app', return_value='codex'))
        self.enterContext(patch.object(win, 'matches_pad', return_value=True))
        self.enterContext(patch.object(pad_routes, 'routes', return_value={}))
        self.enterContext(patch.object(pc.tk, 'Label'))
        self.send = self.enterContext(patch.object(win, 'send', return_value=True))
        cfg = pf.validate(model.migrate(pf.first_run(), True))
        cfg.update(keyboard_enabled=True, global_follow=True, animations=False, compact=True)
        cfg['layers'][0]['8'] = ['Test', 'Ctrl+A']
        self.enterContext(patch.object(pf, 'load', return_value=cfg))
        self.timers = {}
        self.sequence = 0
        root = Mock()
        root.winfo_ismapped.return_value = False
        root.winfo_pointerxy.return_value = (202, 202)
        root.after.side_effect = self.after
        root.after_cancel.side_effect = lambda token: self.timers.pop(token, None)
        self.c = pc.Center(root)
        self.c.present = Mock()
        self.r = self.c.router
        self.r.reserve_special = Mock()
        self.c.mouse.thread = Mock()  # configure must not install a mouse hook
        self.c.mouse.configure(dict(mouse_button=2, mouse_release=True))

    def after(self, delay, callback, *args):
        self.sequence += 1
        self.timers[self.sequence] = delay, callback, args
        return self.sequence

    def activate(self):
        self.fg.return_value = self.menu
        self.c.visible = True
        self.c.target = self.target
        self.c.layer = 0
        self.c.release_origin = self.c.pointer = (202, 202)
        self.c.xy = (0, 0)
        self.c.ready = False
        self.r.open_menu(self.menu[0])

    def test_explicit_mouse_wheel_does_not_replace_primary_or_keyboard(self):
        c=self.c
        row=dict(button=1,mods=0,app='codex',ring=pf.names(c.cfg)[3],mode='release')
        c.cfg['mouse_triggers']=[row]
        c.mouse.configure(c.cfg)
        c.selected[('codex','shared')]=0
        with patch.object(win,'work_area',return_value=(0,0,1920,1080)):
            self.r.q.put(('mouse_trigger',(self.target,self.r.generation,time.monotonic(),1,row)))
            c.poll()
            self.assertTrue(c.visible)
            self.assertEqual(c.layer,3)
            self.assertIn(3,c.choices)
            c.cycle(1)
            c.hide()
            c.open(self.target,mouse=True)
            self.assertEqual(c.layer,0)
            c.hide()
            c.open(self.target)
            self.assertEqual(c.layer,0)

    def test_tap_queue_cannot_cross_pause_epoch_or_stale_deadline(self):
        with patch.object(win,'replay_mouse_tap') as tap:
            for age,epoch in [(0,1),(.3,0),(0,0)]:
                self.r.q.put(('mouse_tap',(self.target,epoch,time.monotonic()-age,1,42,10,10)))
            self.c.poll()
            tap.assert_called_once_with(self.target,1,42,10,10)

    def test_native_mouse_replay_validates_control_and_emits_only_one_pair(self):
        self.u.GetCursorPos.return_value=True
        self.u.SendInput.return_value=2
        self.u.WindowFromPoint.return_value=99
        self.u.GetAncestor.return_value=self.target[0]
        for key,flags in [(1,[128,256]),(2,[128,256]),(3,[32,64])]:
            self.assertTrue(win.replay_mouse_tap(self.target,key,99,0,0))
            n,events,size=self.u.SendInput.call_args.args
            self.assertEqual(n,2)
            self.assertEqual([ev.value.mouse.flags for ev in events],flags)
            self.assertEqual([ev.value.mouse.data for ev in events],[key if key<3 else 0]*2)
        self.assertFalse(win.replay_mouse_tap(self.target,1,87,0,0))
        self.assertFalse(win.replay_mouse_tap(self.target,1,99,82,0))
        self.assertFalse(win.replay_mouse_tap(self.target,5,99,0,0))
        self.u.GetAsyncKeyState.return_value=-32768
        self.assertFalse(win.replay_mouse_tap(self.target,1,99,0,0))
        self.assertEqual(self.u.SendInput.call_count,3)

    def test_trigger_references_survive_rename_and_guard_deletion(self):
        cfg=self.c.cfg
        index=model.add_wheel(cfg,'codex','Secondary')
        cfg['mouse_triggers']=[dict(button=1,mods=0,app='codex',ring='Secondary',mode='hold')]
        model.rename(cfg,index,'Renamed')
        model.set_wheels(cfg,'codex',[0])
        pf.validate(cfg)
        with self.assertRaisesRegex(ValueError,'触发器'):model.remove_wheel(cfg,index)
        with self.assertRaisesRegex(ValueError,'触发器'):model.remove_app(cfg,'codex')
        for key in ('ring','app'):
            with patch.dict(cfg['mouse_triggers'][0],{key:'missing'}),self.assertRaises(ValueError):
                pf.validate(cfg)

    def test_reset_cancels_scheduled_action(self):
        self.activate()
        self.c.choose('8')
        self.assertTrue(self.c.busy)
        self.fg.return_value = self.target
        self.r.reset()
        self.c.poll()
        for delay, callback, args in list(self.timers.values()):
            if delay == 100:
                callback(*args)
        self.send.assert_not_called()
        self.assertFalse(self.c.busy)

    def test_reset_invalidates_held_mouse_button(self):
        m = self.c.mouse
        with patch.object(pad_mouse, 'time', SimpleNamespace(monotonic=lambda: 10)):
            self.assertTrue(m._press(2))
        self.r.reset()
        self.c.poll()
        with patch.object(pad_mouse, 'time', SimpleNamespace(monotonic=lambda: 120)):
            m.tick()
        self.assertFalse(m.armed)
        self.assertNotIn('mouse_show', [event for event, _ in self.r.q.queue])

    def test_reset_discards_queued_fn_but_accepts_new_input(self):
        self.c.open = Mock()
        for up in (False, True):
            self.r.pad('test', 'F13', up)
        self.r.reset()
        self.c.poll()
        self.c.open.assert_not_called()
        for up in (False, True):
            self.r.pad('test', 'F13', up)
        self.c.poll()
        self.c.open.assert_called_once_with(self.target)

    def test_reset_discards_queued_release(self):
        self.activate()
        self.c.release_token = 3
        self.c.choose = Mock()
        self.r.q.put(('mouse_release', (3, 202, 0, time.monotonic())))
        self.r.reset()
        self.c.poll()
        self.c.choose.assert_not_called()
        self.assertFalse(self.c.visible)

    def test_press_immediately_after_reset_survives_cleanup(self):
        self.r.reset()
        with patch.object(pf,'is_macro',return_value=False),patch.object(win,'digit') as digit:
            self.r.pad('test','F14',False)
            self.r.pad('test','F14',True)
            self.r.pad('test','F15',False)
            self.c.poll()
            self.r.pad('test','F15',True)
            self.c.poll()
            self.assertEqual([c.args[0] for c in digit.call_args_list],['1','2'])

    def test_reset_does_not_discard_new_mouse_hold(self):
        m=self.c.mouse
        self.r.reset()
        with patch.object(pad_mouse,'time',SimpleNamespace(monotonic=lambda:10)):
            self.assertTrue(m._press(2))
        self.c.poll()
        with patch.object(pad_mouse,'time',SimpleNamespace(monotonic=lambda:11)):
            m.tick()
        self.assertIsNotNone(m.armed)
        self.assertIn('mouse_show',[event for event,_ in self.r.q.queue])

    def test_late_reset_marker_cannot_permanently_block_input(self):
        self.r.reset()
        self.r.reset()
        self.r.q.put(('reset_routes',1))
        self.c.poll()
        self.c.open=Mock()
        self.r.pad('test','F13',False)
        self.r.pad('test','F13',True)
        self.c.poll()
        self.c.open.assert_called_once_with(self.target)

    def test_pause_discards_held_macro_but_keeps_basic_input(self):
        self.r.excluded_apps=frozenset({'blocked'})
        self.c.direct=Mock()
        with patch.object(win,'window_class',return_value='App'),patch.object(self.r,'excluded',return_value=False) as excluded,patch.object(win,'digit') as digit:
            self.r.pad('test','F14',False)
            self.c.poll()
            self.fg.return_value=(15,55)
            excluded.return_value=True
            self.r.pad('test','F15',False)
            self.c.watch()
            self.r.pad('test','F15',True)
            self.c.poll()
            digit.assert_called_once_with('2')
            self.fg.return_value=self.target
            excluded.return_value=False
            self.c.watch()
            self.r.pad('test','F14',True)
            self.c.poll()
            self.c.direct.assert_not_called()

    def test_repeats_across_fullscreen_do_not_start_a_second_press(self):
        self.r.pause_fullscreen=True
        self.c.direct=Mock()
        with patch.object(self.r,'excluded',return_value=False) as excluded,patch.object(win,'digit') as digit,patch.object(win,'window_class',return_value='App'):
            self.r.pad('test','F14',False)
            self.c.poll()
            excluded.return_value=True
            self.c.watch()
            for _ in range(10):self.r.pad('test','F14',False)
            self.r.pad('test','F14',True)
            self.c.poll()
            digit.assert_not_called()
            self.r.pad('test','F14',False)
            excluded.return_value=False
            self.c.watch()
            for _ in range(10):self.r.pad('test','F14',False)
            self.r.pad('test','F14',True)
            self.c.poll()
            self.c.direct.assert_not_called()
            self.r.pad('test','F14',False)
            self.r.pad('test','F14',True)
            self.c.poll()
            self.c.direct.assert_called_once()

    def test_reconnect_discards_a_press_without_key_up(self):
        self.c.direct=Mock()
        self.r.pad('test','F14',False)
        self.r.reset()
        self.r.pad('test','F14',False)
        self.r.pad('test','F14',True)
        self.c.poll()
        self.c.direct.assert_called_once()

    def test_excluded_release_cancels_kine_layer_even_before_watch(self):
        self.r.pause_fullscreen=True
        with patch.object(self.r,'excluded',return_value=False) as excluded:
            self.r.pad('test','F15',False)
            self.c.poll()
            self.c.actions.holds['kine']=['2',1,1.,False]
            self.c.actions.holds['other']=['2',1,1.,False]
            excluded.return_value=True
            self.r.pad('test','F15',True)
            excluded.return_value=False
            self.c.poll()
            self.assertNotIn('kine',self.c.actions.holds)
            self.assertIn('other',self.c.actions.holds)

    def test_no_dial_tick_before_reset_is_handled(self):
        self.c.dial=Mock(target=self.target)
        self.r.reset()
        self.c.poll()
        self.c.dial.tick.assert_not_called()
        self.c.dial.stop.assert_called()

    def test_queued_press_and_via_hold_cannot_bypass_exclusion(self):
        self.r.excluded_apps=frozenset({'blocked'})
        self.c.actions.press=Mock()
        with patch.object(self.r,'excluded',return_value=False):
            self.r.pad('test','F14',False)
        with patch.object(self.r,'excluded',return_value=True):
            self.c.poll()
        self.c.actions.press.assert_not_called()
        self.r.routes={'path':('via',dict(bindings={'F17':['启动',4]},native={},gesture=2))}
        with patch.object(win,'matches_pad',return_value=False),patch('pad_devices.fingerprint',return_value='path'),patch.object(self.r,'excluded',return_value=False) as excluded:
            self.r.pad('via','F17',False)
            self.c.poll()
            self.assertIn(('via','F17'),self.c.gestures.down)
            excluded.return_value=True
            self.fg.return_value=(15,55)
            self.r.pad('via','F17',True)
            excluded.return_value=False
            self.fg.return_value=self.target
            self.c.poll()
            self.assertEqual(self.c.gestures.tick(time.monotonic()+1),[])

    def test_editor_practice_routes_numbers_locally_and_swallows_encoder(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from pad_studio import Link
        folder=Path(self.enterContext(TemporaryDirectory()))
        (folder/'practice').touch()
        link=Link.__new__(Link)
        self.c.studio=True
        self.c.editor=self.c.panel=link
        link.dir=folder
        link.pid=self.target[1]
        link.child=Mock()
        link.child.poll.return_value=None
        self.c.cfg['wheels']={'codex':['Ctrl+A','Ctrl+B']}
        with patch.object(win,'digit') as digit,patch.object(win,'volume') as volume:
            self.c.direct(('2',self.target,self.r.generation,time.monotonic()))
            self.c.encoder((self.target,1,self.r.generation,time.monotonic()))
            self.c.basic_key(self.target,self.r.generation,'volume',1)
            digit.assert_not_called()
            volume.assert_not_called()
            self.send.assert_not_called()
            self.assertEqual((folder/'key').read_text('ascii'),'2')

    def start_sequence(self):
        self.c.direct(('1',self.target,self.r.generation,time.monotonic()),layer=0,
                      backup=('sequence','Ctrl+A@1000 > Ctrl+B'))
        return next(callback for delay,callback,args in reversed(list(self.timers.values())) if delay==1000)

    def test_delayed_shortcut_stays_stopped_when_switching_back(self):
        with patch.object(pf,'is_macro',return_value=True),patch.object(win,'window_class',return_value='App'):
            old=self.start_sequence()
            self.fg.return_value=(15,55)
            with patch.object(self.r,'excluded',return_value=True):
                self.c.watch()
            self.fg.return_value=self.target
            self.c.watch()
            old()
            self.send.assert_called_once_with(self.target,'Ctrl+A')
            self.assertFalse(self.c.busy)

    def test_stale_shortcut_or_wheel_cannot_unlock_a_new_run(self):
        with patch.object(pf,'is_macro',return_value=True):
            self.activate()
            self.c.choose('8')
            commit=next(fn for delay,fn,args in self.timers.values() if delay==100)
            self.fg.return_value=self.target
            self.r.reset()
            self.c.poll()
            advance=self.start_sequence()
            self.r.reset()
            self.c.poll()
            current=self.start_sequence()
            commit()
            self.assertTrue(self.c.busy)
            advance()
            self.assertTrue(self.c.busy)
            current()
            self.assertFalse(self.c.busy)
            self.assertEqual([x.args[1] for x in self.send.call_args_list],['Ctrl+A','Ctrl+A','Ctrl+B'])

    def test_unknown_foreground_does_not_leave_tray_paused_on_return(self):
        with patch.object(win,'window_class',return_value='App'),patch.object(win,'window_app',return_value='codex') as app:
            self.c.watch()
            self.fg.return_value=(15,55)
            with patch.object(self.r,'excluded',return_value=True):
                app.return_value=''
                self.c.watch()
                self.assertTrue(self.c.auto_paused)
            self.fg.return_value=self.target
            app.return_value='codex'
            self.c.watch()
            self.assertFalse(self.c.auto_paused)

    def test_picker_to_smaller_monitor_fits_after_selection(self):
        self.activate()
        self.c.cfg['compact']=False
        self.c.cfg['theme']['scale']=125
        self.c.picking=True
        self.c.draw_scale=1.25
        self.c.exe='test'
        self.c.choices=[0,1]
        with patch.object(win,'work_area',return_value=(0,0,900,680)):
            self.c.pick(0)
        self.assertLessEqual(self.c.height,680)

    def test_non_poll_callback_exception_clears_input_once(self):
        self.activate()
        c = self.c
        c.release_token = 3
        c.busy = True
        c.pending = c.root.after(25000, c.cancel)
        self.r.down.add('F14')
        self.r.origins['F14'] = (self.target, 0, 1)
        c.actions.voice = ('kine', '1')
        c.root.report_callback_exception(ValueError, ValueError('draw'), None)
        self.assertFalse(c.visible or c.busy or c.release_token or c.pending)
        self.assertFalse(self.r.down or self.r.origins)
        self.assertTrue(c.actions.cancel.is_set())
        self.assertEqual(sum(cb == c.poll for _, cb, _ in self.timers.values()), 1)

    def test_large_wheel_fits_negative_monitor_and_preserves_hit_geometry(self):
        c = self.c
        c.cfg.update(compact=False, hide_tabs=False)
        c.cfg['theme']['scale'] = 125
        c.root.winfo_pointerxy.return_value = (-2, 437)
        bounds = (-1280, -240, 0, 440)
        with patch.object(win, 'work_area', return_value=bounds):
            c.open(self.target, mouse=True, token=1)
        x, y = c.xy
        self.assertTrue(c.visible)
        self.assertGreaterEqual(len(c.choices), 2)
        self.assertEqual(c.frame.size, (c.width, c.height))
        self.assertGreaterEqual(x, bounds[0])
        self.assertGreaterEqual(y, bounds[1])
        self.assertLessEqual(x + c.width, bounds[2])
        self.assertLessEqual(y + c.height, bounds[3])
        self.assertEqual(c.cfg['theme']['scale'], 125)
        for px, py, key in [(290, 306, '5'), (290, 162, '8'), (434, 306, '6')]:
            point = SimpleNamespace(x=round(px * c.width / pc.W), y=round(py * c.height / pc.H))
            self.assertEqual(c.locate(point), ('slot', key))
            self.assertEqual(c.direction(x + point.x, y + point.y), None if key == '5' else key)
