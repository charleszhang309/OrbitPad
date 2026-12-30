import sys,time,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_profiles as p,pad_center as pc,pad_win as win,pad_wheel as wheel

class Auto(unittest.TestCase):
 def setUp(self):
    self.cfg=p.validate(dict(p.defaults(),rules=p.preset(),follow=True))
 def test_rules(self):
    c=self.cfg
    for app,i in [('chatgpt',0),('codex',0),('chrome',2),('msedge',2),('code',3),('firefox',2)]:
        self.assertTrue(p.is_macro(c,app))
        self.assertEqual(p.macro_layer(c,app),i)
    for app in ('','explorer','notepad','unknown','chrome2'):self.assertFalse(p.is_macro(c,app))
    p.set_mode(c,'Chrome.EXE',False)
    self.assertFalse(p.is_macro(c,'chrome'))
    self.assertTrue(p.is_macro(c,'code'))
    self.assertEqual(p.layer_for(c,'chrome'),2)
    self.assertRaises(ValueError,p.app_id,'foo/bar')
    c['follow']=False
    self.assertFalse(p.is_macro(c,'code'))
 def test_hold(self):
    r=win.Router()
    r.open_menu(10)
    with patch.object(win,'PINS',{'ba7816bf8f01cfea'}),patch.object(win.time,'monotonic',side_effect=[5,5.2,6,6.9]):
        for event in [('pad','5'),('mode_hold',1)]:
            for up in [False,False,True]:r.pad('abc','F18',up)
            self.assertEqual(r.q.get_nowait(),event)
            self.assertTrue(r.q.empty())
    self.assertEqual(wheel.hit(380,26),('mode',None))
 def test_rules_editor(self):
    root=pc.tk.Tk()
    self.addCleanup(root.destroy)
    with tempfile.TemporaryDirectory() as d,patch.object(p,'CONFIG',Path(d)/'pad.json'):
        c=pc.Center(root)
        c.cfg=self.cfg;c.app='chrome'
        c.edit();e=c.panel;e.page(2)
        self.assertIsNone(e.w.grab_current())
        self.assertIs(e.other.master,e.main)
        e.page(0)
        e.mode(False);e.save()
        self.assertFalse(p.is_macro(p.load(),'chrome'))
        self.assertTrue(p.is_macro(p.load(),'msedge'))
 def test_route(self):
    c=pc.Center.__new__(pc.Center)
    c.cfg=self.cfg;c.router=win.Router();c.visible=c.busy=False
    with patch.object(win,'foreground',return_value=(1,2)),patch.object(win,'exe',side_effect=['ChatGPT','Notepad','Chrome','Code']),patch.object(win,'digit') as digit,patch.object(win,'send') as send:
        for i in range(4):c.direct(('9',(1,2),0,time.monotonic()))
        digit.assert_called_once_with('9')
        self.assertEqual([x.args[1] for x in send.call_args_list],['Alt+2','Ctrl+Tab','Ctrl+Tab'])

 def test_inline_drafts(self):
    import tkinter as tk
    from tkinter import ttk
    def widgets(w):
        for child in w.winfo_children():
            yield child
            yield from widgets(child)
    def button(name):
        next(w for w in widgets(e.other) if isinstance(w,tk.Button) and w['text']==name).invoke()
    root=tk.Tk()
    self.addCleanup(root.destroy)
    with tempfile.TemporaryDirectory() as d,patch.object(p,'CONFIG',Path(d)/'pad.json'):
        c=pc.Center(root)
        c.cfg=self.cfg;c.app='chrome'
        c.edit();e=c.panel
        for n in (2,5,6,4):
            e.page(n)
            self.assertIsNone(e.w.grab_current())
            self.assertEqual(e.other.winfo_toplevel(),e.w)
            if n==2:
                next(w for w in widgets(e.other) if isinstance(w,tk.Checkbutton)).invoke()
            if n==5:
                preset=[w for w in widgets(e.other) if isinstance(w,ttk.Combobox)][1]
                preset.current(4)
                preset.event_generate('<<ComboboxSelected>>')
                button('更新规则')
            if n==6:button('演示布局')
            if n==4:
                with patch('tkinter.colorchooser.askcolor',return_value=(None,'#153e85')):
                    button('取色器')
                self.assertEqual(e.d['theme']['color'],'#153e85')
                button('跟随圆盘')
                self.assertEqual(e.d['theme']['color'],'自动')
                with patch('tkinter.colorchooser.askcolor',return_value=(None,'#123456')):
                    button('取色器')
        self.assertNotIn('via',c.cfg)
        self.assertFalse(p.CONFIG.exists())
        e.page(0);e.save()
        saved=p.load()
        self.assertFalse(saved['follow'])
        self.assertEqual(saved['wheels']['chrome'],['Up','Down'])
        self.assertEqual(saved['theme']['color'],'#123456')
        self.assertEqual(len(saved['via']),1)
        c.edit();e=c.panel;e.page(4);button('跟随圆盘');e.close()
        self.assertEqual(p.load(),saved)

 def test_color_validation(self):
    for value in ['#abc','zzzzzz','#fff000ff','#12345X',None]:
        self.cfg['theme']['color']=value
        self.assertRaises(ValueError,p.validate,self.cfg)
    for value in ['#000000','#ffffff','#1aB2C3']:
        self.cfg['theme']['color']=value
        wheel.paint(p.validate(self.cfg),0,'8','chrome',rotated=True)
