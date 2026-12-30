from pathlib import Path
import tempfile,sys,time
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_center as pc
import pad_win as w
from pad_wheel import paint
w.u.SetProcessDPIAware()
root=pc.tk.Tk()
c=pc.Center(root)
c.choose=Mock()
def tick():
 for i in range(8):
  root.update()
  time.sleep(.015)
def event(name,x,y):
 c.view.event_generate(name,x=x,y=y)
 tick()
try:
 with tempfile.TemporaryDirectory() as td:
  c.posfile=Path(td)/'position.json'
  c.visible=True;c.exe='ChatGPT';c.ready=True
  c.pointer=root.winfo_pointerxy()
  c.position(c.pointer,True);c.draw();root.deiconify();root.focus_force();tick()
  pos=lambda:(root.winfo_rootx(),root.winfo_rooty())
  a=pos()
  l,t,r,bottom=w.work_area(a[0]+370,a[1]+95)
  event('<ButtonPress-1>',280,30)
  event('<B1-Motion>',370,95)
  event('<ButtonRelease-1>',280,30)
  b=pos()
  print('initial',a,'drag',b)
  expected=(max(l,min(a[0]+90,r-c.width)),max(t,min(a[1]+65,bottom-c.height)))
  assert b==expected,(b,expected)
  c.position(c.pointer,True);tick()
  assert pos()==a
  c.position(c.pointer);tick()
  assert pos()==b
  print('reopened',pos())
  time.sleep(.6)
  for _ in range(2):
   event('<ButtonPress-1>',280,30)
   event('<ButtonRelease-1>',280,30)
  print('double-click',pos())
  assert pos()==a
  c.choose.assert_not_called()
  paint(c.cfg,0,'8','ChatGPT').save(str(Path(__file__).resolve().parents[2]/'simulation/pad-preview.png'))
finally:root.destroy()
