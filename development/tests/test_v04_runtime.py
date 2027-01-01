"""Host integration regressions. All platform calls are mocked."""
import json,math,os,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_center as pc
import pad_routes
import pad_profiles as pf
import pad_win as win
import studio_schema as m
import pad_studio as ipc

class Runtime(unittest.TestCase):
    def setUp(self):
        c=self.c=pc.Center.__new__(pc.Center)
        with patch.object(pad_routes,'routes',return_value={}):c.router=win.Router()
        c.cfg=pf.validate(m.migrate(pf.first_run(),True))
        c.cfg['keyboard_enabled']=True
        c.visible=True;c.busy=False;c.picking=False;c.drag=None
        c.editor=None;c.ready=False;c.dial=Mock(target=None);c.actions=Mock()
        c.app='codex';c.selected={};c.layer=0;c.slot='8';c.hover=None
        c.root=Mock();c.draw=Mock();c.view=Mock();c.notice=Mock()
        c.mouse=Mock(release=False,hold_click=False,ignore_pid=None)
        c.release_token=None;c.sub_parent=None;c.rotated=False;c.scroll_pointer=None
        c.choices=[0,1,6];c.xy=(0,0);c.pointer=c.release_origin=(202,202)
        c.root.winfo_pointerxy.return_value=(202,75)
        c.router.menu=111
        c.gestures=pad_routes.Gesture()
        c.target=(222,333)
        self.fg=self.enterContext(patch.object(win,'foreground',return_value=(111,os.getpid())))
        self.ui=self.enterContext(patch.object(win,'u'))
        self.ui.GetForegroundWindow.return_value=111
        self.ui.GetAsyncKeyState.return_value=0
    def test_quit_cancel_keeps_queue(self):
        c=self.c;c.studio=True
        c.editor=Mock()
        c.router.q.put(('quit',None))
        c.poll()
        c.editor.request_close.assert_called_once()
        c.root.after.assert_called_with(16,c.poll)
        c.root.destroy.assert_not_called()
    def test_real_editor_pid(self):
        c=self.c
        link=ipc.Link.__new__(ipc.Link)
        link.host=c;link.child=Mock();link.child.poll.return_value=None
        link.ready=False;link.pid=4;c.editor=link
        with tempfile.TemporaryDirectory() as d:
            link.dir=Path(d)
            (link.dir/'ready').write_text('2345')
            link.tick()
            self.assertEqual(c.mouse.ignore_pid,2345)
            self.assertTrue(c.is_own((34,2345)))
            self.assertTrue((link.dir/'attached').exists())
    def test_click_after_scroll_repaints(self):
        c=self.c
        c.cfg['mouse_wheel']='select';c.hover='8'
        c.mouse_cycle(1)
        self.assertEqual((c.slot,c.rotated),('9',True))
        c.draw.reset_mock()
        c.motion(SimpleNamespace(x=202,y=59,x_root=202,y_root=59))
        c.draw.assert_called_once()
        self.assertEqual((c.hover,c.rotated),('8',False))
    def test_encoder_repaint(self):
        c=self.c
        c.encoder_cycle(1)
        c.motion(SimpleNamespace(x=202,y=335,x_root=202,y_root=335))
        self.assertFalse(c.rotated);self.assertEqual(c.hover,'2')
    def test_no_click_direction(self):
        c=self.c;c.mouse.release=True
        for n in m.COUNTS:
            m.style(c.cfg,0,True)['count']=n
            for i,k in enumerate(m.wheel_keys(c.cfg,0)):
                angle=i*math.tau/n
                self.assertEqual(c.direction(202+750*math.sin(angle),202-750*math.cos(angle)),k)
        c.cancel=Mock();c.choose=Mock()
        c.release_token=10
        c.release_mouse(10,201,206,time.monotonic())
        c.choose.assert_not_called();c.cancel.assert_called_once()
        c.release_token=11
        c.release_mouse(11,202,-900,time.monotonic())
        c.release_mouse(11,202,-900,time.monotonic())
        c.choose.assert_called_once_with('8')
    def test_empty_extra_and_release(self):
        c=self.c;c.mouse.release=True
        m.style(c.cfg,0,True)['count']=12
        c.release_token=55;c.cancel=Mock();c.choose=Mock()
        c.release_mouse(55,502,-318,time.monotonic())
        c.choose.assert_not_called()
        c.cancel.assert_called_once()
    def test_hold_click_across_navigation(self):
        c=self.c;c.mouse.hold_click=True;c.release_token=12
        self.assertTrue(c.navigation('OD:next_ring'))
        self.assertEqual(c.layer,1);self.assertEqual(c.release_token,12)
        c.cancel=Mock()
        c.release_mouse(12,10,22,time.monotonic())
        c.cancel.assert_called_once()
    def test_children_and_return(self):
        c=self.c
        c.navigation('OR:编辑')
        self.assertEqual((c.layer,c.sub_parent),(1,0))
        c.choose('5')
        self.assertEqual((c.layer,c.sub_parent),(0,None))
        c.navigation('OW:浏览器')
        c.cycle(1)
        self.assertEqual(c.layer,1)
    def test_pin_captures_visible_center_before_focus_change(self):
        c=self.c
        c.cfg['compact']=True
        c.xy=(-1920,0)
        c.draw_scale=.75
        c.hide=Mock()
        c.cfg['layers'][0]['8']=['Pin','OD:pin']
        c.choose('8')
        c.xy=(0,0)
        self.fg.return_value=c.target
        with patch.object(pc.pad_runner,'run') as run:
            c.root.after.call_args.args[1]()
            run.assert_called_once_with(c,'OD:pin',c.target,hint_anchor=(-1768,152))

    def test_pin_full_wheel_respects_tabs(self):
        c=self.c
        c.cfg.update(compact=False,hide_tabs=False)
        self.assertEqual(c.disc_center(),(290,306))
        c.cfg['hide_tabs']=True
        self.assertEqual(c.disc_center(),(290,260))

    def test_modifier_guard(self):
        c=self.c
        c.hide=Mock()
        c.choose('8')
        commit=c.root.after.call_args.args[1]
        self.fg.return_value=c.target
        self.ui.GetAsyncKeyState.return_value=0x8000
        with patch.object(win,'send',return_value=True) as send:
            commit();send.assert_not_called()
            self.assertTrue(c.busy)
            self.ui.GetAsyncKeyState.return_value=0
            commit()
            send.assert_called_once_with(c.target,'Ctrl+N')
        self.assertFalse(c.busy)
    def test_never_commit_to_new_foreground_or_reloaded_profile(self):
        c=self.c;c.hide=Mock()
        with patch.object(win,'send') as send:
            c.choose('8');fn=c.root.after.call_args.args[1]
            self.fg.return_value=(444,555)
            fn();send.assert_not_called()
            self.fg.return_value=(111,os.getpid());c.choose('8')
            self.fg.return_value=c.target;c.router.generation+=1
            c.root.after.call_args.args[1]()
            send.assert_not_called()
    def test_passive_encoder(self):
        c=self.c;c.cfg['wheel_enabled']=False
        c.router.owner='test'
        with patch.object(win,'volume') as volume:
            pad_routes.dispatch(c,('test','顺时针',169,self.fg.return_value,0,time.monotonic()))
            volume.assert_called_once_with(-1)
        c.cfg.update(wheel_enabled=True,encoder_wheel='page',encoder_direction=-1)
        pad_routes.dispatch(c,('test','顺时针',169,self.fg.return_value,0,time.monotonic()))
        self.assertEqual(c.layer,6)
    def test_overlay(self):
        c=self.c
        for n in (4,6,8,10,12):
            m.style(c.cfg,0,True).update(count=n,colors={'8':'#f79b9b'})
            k=m.wheel_keys(c.cfg,0)[1]
            out=pc.paint(c.cfg,0,k,'app',rotated=True)
            self.assertEqual(out.size,(404,404))
            self.assertEqual(out.getpixel((0,0))[3],0)

    def test_context_selection_does_not_change_app_paging_or_keyboard_mode(self):
        import pad_context as ctx
        c=self.c
        c.visible=False;c.meter=Mock();c.refresh_mode=Mock();c.present=Mock();c.position=Mock()
        c.router.reserve_special=Mock();c.router.open_menu=Mock();c.place=Mock();c.width=404
        c.cfg.update(global_follow=True,site_matching=True,
                     context_rules=[ctx.rule('','domain','example.org','VS Code'),
                                    ctx.rule('chrome','title','Doc','工作区')])
        c.cfg['rules']['chrome']=[False,2]
        c.cfg['extras']['chrome']=[1]
        c.selected[('chrome','shared')]=1
        target=(44,77)
        self.fg.return_value=target
        binding=dict(ring='Codex',button=1,mods=0,app='chrome')
        c.mouse.extra=[binding]
        with (patch.object(win,'window_app',return_value='Chrome'),
              patch.object(win,'window_title',return_value='Doc') as title,
              patch('pad_sites.current_host',return_value='a.example.org') as host):
            c.open(target,mouse=True,binding=binding)
            self.assertEqual(c.layer,0)
            host.assert_not_called();title.assert_not_called()
            for mouse in [True,False]:
                c.visible=False
                c.open(target,mouse=mouse)
                self.assertEqual((c.app,c.layer,c.choices),('chrome',3,[3,2,1]))
                c.switch_layer(2)
                self.assertEqual(c.selected[('chrome','shared')],1)
                self.assertFalse(pf.is_macro(c.cfg,c.app))
            c.visible=False;host.return_value=''
            c.open(target)
            self.assertEqual(c.layer,4)
            c.visible=False;title.return_value='Other'
            c.open(target)
            self.assertEqual(c.layer,1)
            self.assertNotIn('example.org',str(c.selected))
            c.visible=False
            with patch.object(ctx,'observe',return_value=None):
                c.open(target)
            self.assertFalse(c.visible)
            c.router.excluded_apps={'chrome'}
            with patch.object(win,'exe',return_value='chrome'),patch.object(ctx,'observe') as lookup:
                c.open(target)
                self.assertFalse(c.visible)
                lookup.assert_not_called()

    def test_desktop_and_explorer_are_distinct(self):
        c=self.c
        m.add_app(c.cfg,'explorer',4)
        shell=(22,1111)
        self.ui.GetShellWindow.return_value=shell[0]
        for hwnd,kind,exe,expected in [(22,'Progman','Explorer',m.GLOBAL),(23,'WorkerW','explorer',m.GLOBAL),
                (24,'CabinetWClass','Explorer','explorer'),(25,'Chrome_WidgetWin_1','Douyin','douyin'),
                (26,'WorkerW','other','other'),(27,'Shell_TrayWnd','explorer',m.GLOBAL)]:
            with self.subTest(kind=kind,exe=exe),patch.object(win,'exe',return_value=exe):
                app=win.window_app((hwnd,shell[1]),kind).lower()
                self.assertEqual(app,expected)
                for device in ('mouse','keyboard'):
                    self.assertEqual(pf.rings(c.cfg,app,device)[0],4 if app=='explorer' else m.global_index(c.cfg))
        self.assertEqual(win.window_app((None,0)),m.GLOBAL)
        c.last_window=111,2;c.visible=False;c.refresh_mode=Mock()
        self.fg.return_value=(None,0)
        c.watch()
        self.assertEqual(c.app,m.GLOBAL)
    def test_shell_resolved_only_for_idle_foreground(self):
        c=self.c
        c.visible=False;c.meter=Mock();c.refresh_mode=Mock();c.present=Mock();c.position=Mock()
        c.router.reserve_special=Mock();c.router.open_menu=Mock()
        c.cfg['extras'][m.GLOBAL]=[1];c.selected[(m.GLOBAL,'shared')]=1
        idle=(None,0);shell=(551,552)
        with patch.object(win,'shell_target',return_value=shell):
            self.fg.side_effect=[idle,(901,902)]
            c.open(idle)
            self.assertFalse(c.visible)
            self.fg.side_effect=None
            self.fg.return_value=idle
            c.open(idle)
            self.assertTrue(c.visible)
            self.assertEqual((c.target,c.app,c.layer),(shell,m.GLOBAL,m.global_index(c.cfg)))
            c.hide=Mock()
            c.choose('8')
            commit=c.root.after.call_args.args[1]
            self.fg.return_value=(901,902)
            with patch.object(pc.pad_runner,'run') as run:commit();run.assert_not_called()
    def test_mouse_with_no_window_requires_live_shell(self):
        import pad_mouse
        mouse=pad_mouse.Mouse(self.c.router)
        with patch.object(win,'shell_target',return_value=(551,552)):
            self.assertTrue(mouse._allowed((None,0)))
        with patch.object(win,'shell_target',return_value=None):
            self.assertFalse(mouse._allowed((None,0)))

    def test_wheel_does_not_require_chinese_font_pack(self):
        import pad_wheel,studio_words
        pad_wheel.font.cache_clear()
        studio_words.language('en')
        self.addCleanup(studio_words.language,'zh')
        self.addCleanup(pad_wheel.font.cache_clear)
        exists=Path.is_file
        with patch.object(Path,'is_file',lambda p:exists(p) and not p.name.startswith('msyh')):
            self.assertGreater(pad_wheel.font(12,False).getlength('Copy'),0)
            self.assertEqual(pc.paint(self.c.cfg,0,'8','Codex').size,(404,404))
        pad_wheel.font.cache_clear()
        with patch.object(Path,'is_file',lambda p:False):
            self.assertGreater(pad_wheel.font(13,True).getlength('Save'),0)
