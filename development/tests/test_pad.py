import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_center as pc,pad_profiles as p,pad_wheel as wheel,pad_win as win
import tempfile,math
class PadChecks(unittest.TestCase):
 def test_isolated_wheel(self):
  r=win.Router()
  def tap(key,path='abc'):
   r.pad(path,key,False);r.pad(path,key,True)
  with patch.object(win,'PINS',{'ba7816bf8f01cfea'}),patch.object(win,'foreground',return_value=(42,100)),patch.object(win,'volume') as vol,patch.object(win,'u') as ui:
   tap('F19','other');vol.assert_not_called()
   tap('F19');vol.assert_called_once_with(-1)
   r.open_menu(42)
   tap('F19','other');tap('F19');tap('F20')
   self.assertEqual(r.q.get_nowait(),('wheel',(1,-1)))
   self.assertEqual(r.q.get_nowait(),('wheel',(1,1)))
   self.assertTrue(r.q.empty())
   vol.assert_called_once_with(-1)
   r.close_menu()
   ui.RegisterHotKey.assert_not_called()
   tap('F20');vol.assert_called_with(1)
 def test_single_fn(self):
  r=win.Router()
  with patch.object(win,'PINS',{'ba7816bf8f01cfea'}),patch.object(win,'foreground',return_value=(15,16)),patch.object(win,'u') as ui:
   ui.GetAsyncKeyState.return_value=0
   for key in ['Home','F13']:
    r.pad('abc',key,False);r.pad('abc',key,True)
   self.assertEqual(r.q.get_nowait(),('show',(15,16)))
   r.open_menu(15)
   r.pad('abc','F13',False);r.pad('abc','F13',True)
   self.assertEqual(r.q.get_nowait(),('cancel',None))
   self.assertTrue(r.q.empty())
 def test_five_after_rotation(self):
  from unittest.mock import Mock
  c=pc.Center.__new__(pc.Center)
  c.root=Mock()
  c.visible=True
  c.drag=None
  c.layer=0
  c.choices=[0,1];c.app='codex';c.selected={};c.picking=False
  c.slot='8'
  c.rotated=False
  c.draw=Mock()
  c.choose=Mock()
  with patch.object(win,'foreground',return_value=(1,pc.os.getpid())):
   c.pad('5')
   c.choose.assert_called_once_with('5')
   c.pad('+')
   c.pad('5')
   c.choose.assert_called_with('9')
   c.pad('-')
   c.pad('-')
   c.pad('5')
   c.choose.assert_called_with('7')
   c.pad('Enter')
   c.choose.assert_called_with('7')
   c.pad('4')
   c.choose.assert_called_with('4')
   c.pad('.')
   c.pad('5')
   c.choose.assert_called_with('5')
  self.assertEqual(p.defaults()['layers'][0]['9'],['置顶 2','Alt+2'])
  self.assertEqual(p.defaults()['layers'][0]['7'],['置顶 1','Alt+1'])
  self.assertEqual(p.defaults()['layers'][0]['5'],['搜索 ChatGPT','Ctrl+Shift+P'])
 def test_profiles(self):
  cfg=p.validate(p.defaults())
  self.assertEqual(len(cfg['layers']),6)
  self.assertEqual(p.layer_for(cfg,'chatgpt'),0)
  self.assertEqual(p.layer_for(cfg,'msedge'),2)
  self.assertEqual(p.layer_for(cfg,'code'),3)
  for bad in ['Alt+F4','Ctrl+Alt+Space','Enter','A','x:y','Ctrl+Ctrl+N']:
   with self.assertRaises(ValueError):p.chord(bad)
  with tempfile.TemporaryDirectory() as h,patch.object(p,'CONFIG',Path(h)/'p.json'):
   cfg['layers'][5]['0']=['测试','Ctrl+Shift+9']
   p.save(cfg)
   self.assertEqual(cfg,p.load())
 def test_wheel(self):
  for i,key in enumerate(p.RING):
   x,y=math.cos(math.radians(i*45-90)),math.sin(math.radians(i*45-90))
   self.assertEqual(wheel.hit(290+145*x,306+145*y),('slot',key))
  for i in range(6):self.assertEqual(wheel.hit(38+i*90,69),('layer',i))
  self.assertEqual(wheel.hit(290,306),('slot','5'))
 def test_input(self):
  r=win.Router()
  with patch.object(win,'PINS',{'ba7816bf8f01cfea'}):
   r.pad('abc','8',False);r.pad('abc','8',True)
   self.assertTrue(r.q.empty())
   r.enabled.set()
   r.pad('def','8',False);r.pad('def','8',True)
   self.assertTrue(r.q.empty())
   r.pad('abc','8',False);r.pad('abc','8',False);r.pad('abc','8',True)
   self.assertEqual(r.q.get_nowait(),('pad','8'))
   self.assertTrue(r.q.empty())
 def test_target(self):
  self.assertFalse(win.send((0,0),'Ctrl+N'))
  self.assertEqual(win.C.sizeof(win.Input),40)
if __name__=='__main__':unittest.main(verbosity=2)


