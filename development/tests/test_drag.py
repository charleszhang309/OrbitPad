"""Drive Tk's real drag and double-click bindings with deterministic event times."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_center as pc
import pad_profiles as pf
import pad_routes
import pad_win as win

class DragTest(unittest.TestCase):
    def test_drag_reopen_and_double_click_recenter(self):
        tmp=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(pf,'CONFIG',tmp/'pad.json'))
        self.enterContext(patch.object(pad_routes,'routes',return_value={}))
        win.u.SetProcessDPIAware()
        root=pc.tk.Tk()
        self.addCleanup(root.destroy)
        c=pc.Center(root)
        c.choose=Mock()
        c.posfile=tmp/'position.json'
        c.visible=True;c.exe='ChatGPT';c.ready=True
        c.pointer=(300,300)
        # Exercise the same geometry on single- and multi-monitor desktops. Keep
        # the test window invisible and do not use physical input or take focus.
        self.enterContext(patch.object(win,'work_area',return_value=(0,0,1152,800)))
        root.attributes('-topmost',False)
        c.draw()
        c.position(c.pointer,True)
        root.attributes('-alpha',0.0)
        root.deiconify()
        root.update()
        def pos():return root.winfo_rootx(),root.winfo_rooty()
        def event(name,x,y,stamp):
            c.view.event_generate(name,x=x,y=y,time=stamp)
            root.update()
        origin=pos()
        self.assertEqual(origin,((1152-c.width)//2,(800-c.height)//2))
        event('<ButtonPress-1>',280,30,1000)
        event('<B1-Motion>',370,95,1090)
        event('<ButtonRelease-1>',280,30,1170)
        moved=pos()
        self.assertEqual(moved,(origin[0]+90,origin[1]+65))
        self.assertEqual(tuple(json.loads(c.posfile.read_text())),moved)
        c.position(c.pointer,True);root.update()
        self.assertEqual(pos(),origin)
        c.position(c.pointer);root.update()
        self.assertEqual(pos(),moved)
        for stamp in (3000,3160):
            event('<ButtonPress-1>',280,30,stamp)
            event('<ButtonRelease-1>',280,30,stamp+40)
        self.assertEqual(pos(),origin)
        self.assertEqual(tuple(json.loads(c.posfile.read_text())),origin)
        c.choose.assert_not_called()

if __name__=='__main__':unittest.main()
