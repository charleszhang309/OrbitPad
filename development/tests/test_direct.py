import sys,os,unittest,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from unittest.mock import patch,Mock
import pad_center as pc,pad_profiles as pf,pad_win as win
class Checks(unittest.TestCase):
 def test_route(self):
    r=win.Router()
    with patch.object(win,'PINS',{'ba7816bf8f01cfea'}),patch.object(win,'foreground',return_value=(1,2)) as fg:
        for key,d in pf.DIRECT.items():
            r.pad('other',key,False);r.pad('other',key,True)
            r.pad('abc',key,False);r.pad('abc',key,False);r.pad('abc',key,True)
            event,data=r.q.get_nowait()
            self.assertEqual((event,data[0]),('direct',d))
            self.assertTrue(r.q.empty())
        r.pad('abc','F14',False)
        fg.return_value=(2,3)
        r.pad('abc','F14',True)
        self.assertTrue(r.q.empty())
        r.open_menu(2)
        r.pad('abc','F24',False);r.pad('abc','F24',True)
        self.assertEqual(r.q.get_nowait(),('pad','9'))
 def test_lock(self):
    import inputs
    r=win.Router()
    r.open_menu(2)
    with patch.object(win,'PINS',{'ba7816bf8f01cfea'}),patch.object(win,'u') as ui:
        for lock in (1,0):
            ui.GetKeyState.return_value=lock
            for name in [inputs.pad_name(135,118),inputs.pad_name(105 if lock else 33,0x49),inputs.pad_name(105 if lock else 33,0)]:
                r.pad('abc',name,False);r.pad('abc',name,True)
                self.assertEqual(r.q.get_nowait(),('pad','9'))
                self.assertTrue(r.q.empty())
 def test_runtime(self):
    c=pc.Center.__new__(pc.Center)
    c.root=Mock();c.router=win.Router();c.visible=c.busy=False
    c.cfg=pf.validate(pf.defaults())
    c.cfg['direct'][0]['1']=['示例','Ctrl+A > Ctrl+C']
    data=('1',(1,2),0,time.monotonic())
    with patch.object(win,'foreground',return_value=(1,2)) as fg,patch.object(win,'exe',return_value='Codex'),patch.object(win,'digit') as digit,patch.object(win,'send') as send:
        c.direct(data);digit.assert_called_once_with('1')
        c.cfg['macro']=True
        c.direct(data);send.assert_called_once_with((1,2),'Ctrl+A')
        fg.return_value=(2,3);c.root.after.call_args.args[1]()
        self.assertFalse(c.busy);self.assertEqual(send.call_count,1)
        fg.return_value=(1,2);c.direct(data);c.root.after.call_args.args[1]()
        send.assert_called_with((1,2),'Ctrl+C')
        self.assertFalse(c.busy)
 def test_codes(self):
    with patch.object(win,'u') as u:
        for n,k in enumerate('123456789'):
            win.digit(k)
            items=u.SendInput.call_args.args[1]
            self.assertEqual(items[0].value.kb.scan,[79,80,81,75,76,77,71,72,73][n])
            self.assertEqual(items[1].value.kb.flags,10)
    for s in ('Ctrl+A >','F13','F24','Alt+F4','>'.join(['Ctrl+C']*7)):
        with self.assertRaises(ValueError):pf.sequence(s)
 def test_ui(self):
    import tkinter as tk
    root=tk.Tk();root.withdraw()
    self.addCleanup(root.destroy)
    with tempfile.TemporaryDirectory() as td,patch.object(pf,'CONFIG',Path(td)/'config.json'):
        c=pc.Center(root)
        c.edit();w=c.panel
        w.w.withdraw()
        w.select('1');w.name.set('测试');w.keys.set('Ctrl+A > Ctrl+C')
        w.select(tab='layers')
        self.assertNotEqual(w.name.get(),'测试')
        w.select(tab='direct');w.mode(True)
        self.assertEqual(w.keys.get(),'Ctrl+A > Ctrl+C')
        w.save()
        self.assertTrue(pf.load()['macro'])
        c.toggle()
        self.assertFalse(pf.load()['macro'])
        self.assertEqual(pf.load()['direct'][0]['1'][0],'测试')
if __name__=='__main__':unittest.main(verbosity=2)
