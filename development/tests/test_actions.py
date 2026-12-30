import sys,time,tempfile,unittest,threading
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_actions as a,pad_profiles as pf,pad_win as win,pad_composer as pc

class Actions(unittest.TestCase):
    def setUp(self):
        self.t=(103,104)
        self.c=Mock(visible=False,busy=False)
        self.c.router.generation=7
        self.c.cfg=cfg=pf.validate(dict(pf.defaults(),rules=pf.preset(),follow=True))
        self.i=a.assistant(cfg)
        cfg['direct'][0]['2']=['组合键','OP:LAI 助手']
        self.e=a.Engine(self.c)
        self.fg=patch.object(win,'foreground',return_value=self.t).start()
        patch.object(win,'exe',return_value='ChatGPT').start()
        self.addCleanup(patch.stopall)
    def press(self,key,t=0,uid='a'):
        self.e.press(uid,key,self.t,7,t)
    def release(self,key,t=.08,uid='a'):
        self.e.release(uid,(key,self.t,7,0),t)
    def test_hold_order(self):
        self.press('2');self.press('4');self.release('2');self.release('4')
        self.assertEqual(self.c.direct.call_args.args[1],self.i)
        self.assertFalse(self.e.holds)
        self.assertFalse(self.e.taps)
    def test_lock(self):
        for t in [0,.2]:
            self.press('2',t);self.release('2',t+.05)
        self.assertEqual(self.e.locked['a'],self.i)
        self.press('9',uid='b');self.release('9',uid='b')
        self.assertEqual(self.c.direct.call_args.args[1],0)
        self.press('2',1);self.release('2',1.1)
        self.assertFalse(self.e.locked)
    def test_focus(self):
        self.press('2')
        self.fg.return_value=(104,105)
        self.e.check()
        self.assertFalse(self.e.holds or self.e.pressed)
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(pf,'CONFIG',Path(temp)/'pad.json'):
            pf.save(self.c.cfg)
            cfg=pf.load()
            self.assertEqual(cfg['direct'][self.i]['5'][1],'OP:voice')
            self.assertIn(self.i,pf.rings(cfg,'chatgpt'))
            self.assertIn(self.i,pf.rings(cfg,'codex'))
            self.assertEqual(cfg['layers'][self.i]['5'][1],'OP:paste')
            self.assertRaises(ValueError,a.assistant,cfg)
    def test_invalid(self):
        self.c.cfg['prompts']['1'][1]='one\ntwo'
        self.assertRaises(ValueError,pf.validate,self.c.cfg)
        self.c.cfg['prompts']['1'][1]='ok'
        self.c.cfg['layers'][0]['5'][1]='OP:voice'
        self.assertRaises(ValueError,pf.validate,self.c.cfg)
    def test_held_voice(self):
        started=threading.Event()
        def fake(t,text,cancel,notify):
            started.set()
            cancel.wait(1)
        with patch.object(win,'codex_app',return_value=True),patch.object(a,'perform',side_effect=fake) as call:
            self.press('2',uid='kine');self.press('5',uid='kine')
            self.assertTrue(started.wait(.5))
            self.press('5',uid='kine')
            self.release('2',uid='kine')
            self.assertFalse(self.e.cancel.is_set())
            self.release('5',uid='kine')
            self.assertTrue(self.e.cancel.is_set())
            self.e.worker.join(1)
            call.assert_called_once()
            self.c.direct.assert_not_called()
    def test_foreign(self):
        with patch.object(win,'codex_app',return_value=False),patch.object(a,'perform') as call:
            self.e.execute('OP:P1',self.t)
            call.assert_not_called()
    def test_match(self):
        for path,expected in [(r'C:\OpenAI.Codex_1\app\ChatGPT.exe',True),(r'C:\Other\ChatGPT.exe',False)]:
            with patch.object(win,'image_path',return_value=path):self.assertEqual(win.codex_app(104),expected)
    def test_drafts(self):
        editor=object.__new__(pc.Composer)
        editor.ready=Mock(return_value=True)
        editor.api=Mock()
        editor.editor=Mock()
        with patch.object(win.u,'SendInput',return_value=4) as send:
            for values in [['old'],['','changed']]:
                editor.value=Mock(side_effect=values)
                editor.fill('测试')
                send.assert_not_called()
            editor.value=Mock(side_effect=['','','测试'])
            self.assertIn('手动发送',editor.fill('测试'))
            send.assert_called_once()
            self.assertEqual([k.value.kb.flags for k in send.call_args.args[1]],[4,6,4,6])
    def test_voice_cleanup(self):
        cancel=threading.Event()
        with patch.object(pc,'Composer') as cls:
            cls.return_value.start.return_value=True
            pc.perform(self.t,None,cancel,lambda m:cancel.set())
            cls.return_value.stop.assert_called_once()
    def test_ui(self):
        import pad_center as center,tkinter as tk
        def children(w):
            for child in w.winfo_children():
                yield child
                yield from children(child)
        def button(title):
            next(x for x in children(e.other) if isinstance(x,tk.Button) and x['text']==title).invoke()
        root=tk.Tk()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as temp,patch.object(pf,'CONFIG',Path(temp)/'pad.json'):
            c=center.Center(root);c.app='codex';c.edit();e=c.panel;e.page(8)
            button('添加 Codex AI 助手')
            button('新建')
            next(x for x in children(e.other) if type(x) is tk.Entry).insert(0,'测试')
            next(x for x in children(e.other) if isinstance(x,tk.Text)).insert('1.0','本地测试')
            button('更新提示词草稿');button('分配动作')
            self.assertNotIn('4',c.cfg['prompts'])
            e.save()
            saved=pf.load()
            self.assertEqual(saved['prompts']['4'][1],'本地测试')
            self.assertEqual(saved['direct'][-1]['5'][1],'OP:P4')

    def test_preserve_tap(self):
        cfg=self.c.cfg
        cfg['direct'][0]['2']=['选择模型','Alt+M']
        a.assign(cfg,'direct',0,'2','切层','OP:LAI 助手')
        pf.validate(cfg)
        self.press('2');self.release('2')
        self.c.direct.assert_not_called()
        self.e.check()
        self.assertEqual(self.c.direct.call_args.args[2],['选择模型','Alt+M'])
        self.c.direct.reset_mock()
        self.press('2',1);self.release('2',1.05);self.press('2',1.2);self.release('2',1.25)
        self.e.check()
        self.c.direct.assert_not_called()
    def test_no_foreground_leak(self):
        self.press('2');self.release('2')
        self.fg.return_value=(123,456)
        self.e.check()
        self.assertFalse(self.e.taps)

    def test_mode_key(self):
        r=win.Router();r.mode_key='Pause'
        with patch.object(win,'matches_pad',side_effect=lambda p:p=='KINE'),patch.object(win.u,'GetAsyncKeyState',return_value=0):
            r.pad('other','Pause',False)
            r.pad('KINE','Print',False)
            self.assertTrue(r.q.empty())
            for i in range(10):r.pad('KINE','Pause',False)
            r.pad('KINE','Pause',True)
            self.assertEqual(r.q.get_nowait()[0],'mode_key')
            self.assertTrue(r.q.empty())
            r.open_menu(103)
            r.pad('KINE','Pause',False)
            self.assertEqual(r.q.get_nowait(),('ring',(1,1)))
            r.close_menu();r.mode_key='Off'
            r.pad('KINE','Pause',False)
            self.assertTrue(r.q.empty())
    def test_mode_app(self):
        import pad_center as pc
        c=pc.Center.__new__(pc.Center)
        c.visible=c.busy=False;c.editor=None;c.app='chrome';c.icon=None
        c.actions=self.e;c.router=win.Router();c.router.mode_key='Pause'
        c.cfg=self.c.cfg
        with tempfile.TemporaryDirectory() as tmp,patch.object(pf,'CONFIG',Path(tmp)/'pad.json'):
            c.quick_mode(self.t,0,'Pause',time.monotonic())
            self.assertFalse(pf.is_macro(pf.load(),'chatgpt'))
            self.assertTrue(pf.is_macro(pf.load(),'chrome'))
            c.quick_mode((22,45),0,'Pause',time.monotonic())
            self.assertFalse(pf.is_macro(pf.load(),'chatgpt'))
