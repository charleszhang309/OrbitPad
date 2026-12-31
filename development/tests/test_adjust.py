"""Isolated input, overlay and configuration tests. Never touch system volume."""
import os
import sys
import time
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch, call

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_adjust as adj
import pad_catalog as cat
import pad_center as pc
import pad_mouse as mouse
import pad_profiles as pf
import pad_win as win
import studio_schema as model
import studio_session as session


class AdjustTests(TestCase):
    def setUp(self):
        self.target=(101,os.getpid()+1000)
        self.fg=self.enterContext(patch.object(win,'foreground',return_value=self.target))
        self.app=self.enterContext(patch.object(win,'window_app',return_value='chrome'))
        self.u=self.enterContext(patch.object(win,'u'))
        self.u.GetAsyncKeyState.return_value=0
        self.send=self.enterContext(patch.object(win,'send',return_value=True))
        self.volume=self.enterContext(patch.object(win,'volume',return_value=True))
        self.meter=self.enterContext(patch.object(adj,'Meter')).return_value
        self.enterContext(patch.object(win,'diag'))
        self.enterContext(patch.object(pc.tk,'Label'))
        cfg=pf.validate(model.migrate(pf.first_run(), True))
        cfg.update(keyboard_enabled=True,mouse_enabled=True,mouse_button=2,mouse_release=True)
        cat.set_adjuster(cfg,'example','Scroll','Up','Down')
        self.enterContext(patch.object(pf,'load',return_value=cfg))
        self.c=c=pc.Center(Mock())
        c.root.winfo_pointerxy.return_value=(-200,400)
        c.mouse.thread=Mock()
        c.mouse.configure(cfg)
        c.notice=Mock()
        c.icon=None
        self.r=c.router

    def start(self,token=cat.DIAL_ZOOM):
        self.c.start_adjuster(self.target,token)
        return self.r.adjuster

    def test_real_menu_selection_delays_until_foreground_return(self):
        self.c.cfg['layers'][0]['2']=['Zoom',cat.DIAL_ZOOM]
        self.c.visible=True
        self.c.layer=0
        self.c.target=self.target
        self.fg.return_value=(222,os.getpid())
        self.c.choose('2')
        self.assertIsNone(self.r.adjuster)
        commit=self.c.root.after.call_args.args[1]
        self.fg.return_value=self.target
        commit()
        self.assertEqual(self.r.adjuster.token,cat.DIAL_ZOOM)
        self.assertFalse(self.c.visible or self.c.busy)
        self.send.assert_not_called()

    def test_direct_binding_and_kine_override_after_selection_only(self):
        c=self.c
        path='VID_36B0&PID_3124&MI_00#test'
        with patch.object(pf,'is_macro',return_value=True):
            c.direct(('4',self.target,self.r.generation,time.monotonic()),backup=['Scroll',cat.DIAL_USER+'example'])
        for key in ('F19','F20'):
            self.r.pad(path,key,False)
            self.r.pad(path,key,True)
        c.poll()
        self.assertEqual(self.send.call_args_list,[call(self.target,'Up'),call(self.target,'Down')])
        self.volume.assert_not_called()
        c.finish_dial()
        self.r.pad(path,'F19',False)
        self.r.pad(path,'F19',True)
        self.volume.assert_called_once_with(-1)

    def test_mouse_partial_reversals_and_multi_step(self):
        control=self.start()
        for delta in (30,-40,-80,240):
            self.assertTrue(self.c.mouse._wheel(mouse.WHEEL,delta))
        self.assertFalse(self.c.mouse._wheel(mouse.HWHEEL,120))
        self.c.poll()
        self.assertEqual(self.send.call_args_list,[call(self.target,'Ctrl+-')]+[call(self.target,'Ctrl+=')]*2)
        self.assertEqual(control.direction,-1)
        self.assertFalse(control.show_value)
        self.assertGreater(control.deadline,time.monotonic()+2.8)
        control.deadline=0
        self.assertFalse(self.c.mouse._wheel(mouse.WHEEL,120))
        self.c.poll()
        self.assertIsNone(self.r.adjuster)

    def test_reversed_mouse_does_not_reverse_keyboard(self):
        self.c.cfg['wheel_direction']=-1
        s=self.start(cat.DIAL_USER+'example')
        s.apply('mouse',-1,time.monotonic(),self.r)
        s.apply('encoder',-1,time.monotonic(),self.r)
        self.assertEqual(self.send.call_args_list,[call(self.target,'Down'),call(self.target,'Up')])

    def test_exit_prevents_queued_actions(self):
        for cause in ('escape','click','window','epoch','timeout','excluded','pause','replacement'):
            with self.subTest(cause=cause):
                self.c.paused=False
                self.fg.return_value=self.target
                self.u.GetAsyncKeyState.return_value=0
                self.r.excluded=Mock(return_value=False)
                s=self.start()
                self.assertTrue(self.c.mouse._wheel(mouse.WHEEL,120))
                if cause=='escape':self.u.GetAsyncKeyState.return_value=0x8000
                elif cause=='click':self.c.mouse._press(5)
                elif cause=='window':self.fg.return_value=(102,self.target[1])
                elif cause=='epoch':self.r.generation+=1
                elif cause=='timeout':s.deadline=0
                elif cause=='excluded':self.r.excluded.return_value=True
                elif cause=='pause':self.c.paused=True
                elif cause=='replacement':self.start()
                self.c.poll()
                self.assertTrue(s.cancelled)
                self.send.assert_not_called()
        self.volume.assert_not_called()

    def test_stale_and_disabled_directions_do_not_send(self):
        self.c.cfg['adjusters']['example']['up']='禁用'
        s=self.start(cat.DIAL_USER+'example')
        s.apply('mouse',-1,time.monotonic(),self.r)
        s.apply('mouse',1,time.monotonic()-1,self.r)
        self.send.assert_not_called()
        self.c.finish_dial()
        self.c.cfg['wheel_enabled']=False
        self.assertIsNone(self.start())
        self.c.notice.assert_called_once()

    def test_office_uses_pointer_guard_and_ctrl_wheel_pair(self):
        self.app.return_value='EXCEL'
        s=self.start()
        self.u.GetCursorPos.return_value=True
        self.u.SendInput.return_value=3
        with patch.object(win,'click_window',return_value=22):
            s.apply('mouse',1,time.monotonic(),self.r)
            _,arr,_=self.u.SendInput.call_args.args
            self.assertEqual([x.type for x in arr],[1,0,1])
            self.assertEqual((arr[0].value.kb.vk,arr[1].value.mouse.data,arr[2].value.kb.flags),(17,2**32-120,2))
        with patch.object(win,'click_window',return_value=None),self.assertRaises(ValueError):
            s.apply('mouse',-1,time.monotonic(),self.r)
        self.u.SendInput.assert_called_once()
        self.send.assert_not_called()
        self.app.return_value='unknown'
        self.assertIsNone(self.start())

    def test_volume_uses_readback_and_falls_back_to_direction(self):
        with patch('pycaw.pycaw.AudioUtilities.GetSpeakers') as speakers,patch.object(adj,'gauge') as gauge:
            ep=speakers.return_value.EndpointVolume
            ep.GetMasterVolumeLevelScalar.return_value=.634
            ep.GetMute.return_value=0
            s=self.start(cat.DIAL_VOLUME)
            self.assertEqual(gauge.call_args.args[4],'63%')
            self.volume.assert_not_called()
            s.apply('mouse',-1,time.monotonic(),self.r)
            self.volume.assert_called_once_with(-1)
            ep.GetMasterVolumeLevelScalar.side_effect=OSError()
            s.next_read=0
            with patch.object(adj,'direction_gauge') as render:
                s.draw()
                self.assertEqual(render.call_args.args[1],-1)
            gauge.assert_called_once()

    def test_local_bindings_roundtrip_but_do_not_leak_into_portable_wheels(self):
        token=cat.DIAL_USER+'example'
        cfg=self.c.cfg
        for action in (cat.DIAL_VOLUME,cat.DIAL_ZOOM,token):
            model.assign(cfg,0,'2',['Adjust',action])
            with self.assertRaises(ValueError):model.public_wheel(cfg,0)
            with self.assertRaises(ValueError):cat.validate_payload('builtin',action)
        with tempfile.TemporaryDirectory() as path,patch.object(pf,'CONFIG',Path(path)/'pad.json'):
            d=session.Draft(cfg)
            d.apply()
            reloaded=session.load()
            self.assertEqual(reloaded['adjusters'],cfg['adjusters'])
            self.assertEqual(reloaded['layers'][0]['2'][1],token)

    def test_invalid_and_unbound_custom_actions(self):
        for key in ('','Ctrl+W','Ctrl+Alt+Shift+Space','OD:copy','Ctrl+C > Ctrl+V','F19','F13','@min',None):
            with self.subTest(key=key),self.assertRaises(ValueError):
                cat.set_adjuster(self.c.cfg,'invalid','Test',key,'Down')
        self.assertNotIn('invalid',self.c.cfg['adjusters'])
        self.assertIsNone(self.start(cat.DIAL_USER+'deleted'))
        self.send.assert_not_called()
        self.volume.assert_not_called()
