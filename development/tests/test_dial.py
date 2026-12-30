from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_profiles as pf,pad_wheel as wheel
class Dial(unittest.TestCase):
 def test_states(self):
    cfg=pf.validate(pf.defaults())
    cfg['compact']=True
    for n in (4,6,8):
        cfg['theme']['count']=n
        first=wheel.paint(cfg,0,'8','chatgpt')
        pick=wheel.paint(cfg,0,'8','chatgpt',True,True)
        self.assertNotEqual(first.tobytes(),pick.tobytes())
        self.assertEqual(pick.size,(404,404))
        self.assertEqual(pick.getpixel((0,0))[3],0)
        self.assertEqual(wheel.hit(290,306,pf.ring_keys(cfg)),('slot','5'))
