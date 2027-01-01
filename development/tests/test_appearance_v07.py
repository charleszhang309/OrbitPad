"""Isolated appearance regression tests. No real device or input hooks."""
import sys, unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_profiles as pf
import studio_schema as model
import pad_wheel as wheel
from pad_center import Center

class Appearance(unittest.TestCase):
    def setUp(self):
        self.cfg=model.migrate(pf.first_run(),True)
        self.theme=self.cfg['theme']
        self.c=Center.__new__(Center)
        self.c.cfg=self.cfg
        self.c.picking=False
        self.c.layer=0
        self.c.choices=[0,1]

    def test_legacy_and_validation(self):
        self.assertEqual(model.transparency(self.cfg),5)
        self.cfg['compact']=False
        self.assertEqual(model.transparency(self.cfg),0)
        for field,bad in [('finish','none'),('transparency',-1),('transparency',101),
                          ('transparency',True),('transparency',1.5),('reduce_motion',1)]:
            self.theme[field]=bad
            with self.assertRaises(ValueError):model.validate(self.cfg)
            del self.theme[field]
        self.theme.update(transparency=100,opacity=65,finish='plum',reduce_motion=True)
        model.validate(self.cfg)
        self.assertEqual(pf.validate(self.cfg)['theme'],self.theme)

    def test_surface_alpha(self):
        for compact in (True,False):
            self.cfg['compact']=compact
            for level in (0,50,100):
                self.theme['transparency']=level
                image=wheel.paint(self.cfg,0,'8','codex')
                x,y=image.width//2,202 if compact else image.height-326
                alpha=image.getchannel('A')
                self.assertAlmostEqual(alpha.getpixel((x+128,y-37)),255*(1-level/100),delta=3)
                self.assertEqual(alpha.crop((x-60,y-40,x+60,y+40)).getextrema()[1],255)
                self.assertGreater(alpha.crop((x-125,y-125,x+125,y+125)).getextrema()[0],0)
                self.assertEqual(alpha.getpixel((0,0)),0 if compact else 255)

    def test_glyph_contrast_on_light_desktop(self):
        from PIL import Image
        self.cfg['_mouse']=True
        self.theme['transparency']=100
        im=wheel.paint(self.cfg,0,'8','codex')
        white=Image.new('RGB',im.size,'white')
        white.paste(im,mask=im.getchannel('A'))
        # West glyph only, excluding the command label below it.
        self.assertLess(white.crop((50,177,74,201)).convert('L').getextrema()[0],145)

    def test_palette_does_not_change_bindings(self):
        keys=pf.ring_keys(self.cfg,0)
        samples=set()
        for finish in model.FINISHES:
            self.theme.update(finish=finish,transparency=0)
            samples.add(wheel.paint(self.cfg,0,'8','codex').getpixel((330,165)))
            self.assertEqual(pf.ring_keys(self.cfg,0),keys)
        self.assertEqual(len(samples),4)

    def test_corner_and_secondary_screen(self):
        c=self.c
        bounds=(-1920,-180,0,900)
        c.xy=c.release_origin=bounds[:2]
        for scale in (75,100,125):
            self.theme['scale']=scale
            self.assertEqual(c.pointer_scale((-900,300),bounds),scale/100)
            c.draw_scale=c.pointer_scale(c.xy,bounds)
            self.assertEqual(c.draw_scale,.75)
            c.entered_disc=False
            self.assertIsNone(c.direction(-1888,-180))
            self.assertIsNone(c.direction(-1769,-29))
            self.assertEqual(c.direction(-1400,-29),'6')
            self.assertEqual(c.direction(-1769,300),'2')
        self.assertLessEqual(c.pointer_scale((0,0),(0,0,240,300))*404,240)

    def test_motion_and_stale_frames(self):
        self.cfg['animations']=True
        self.assertTrue(model.motion_enabled(self.cfg))
        self.theme['reduce_motion']=True
        self.assertFalse(model.motion_enabled(self.cfg))
        self.theme['reduce_motion']=False
        self.cfg['animations']=False
        self.assertFalse(model.motion_enabled(self.cfg))
        c=self.c
        c.root=Mock()
        c.present=Mock()
        c.visible=True
        c.frame=object()
        c.fade_in(7,c.frame)
        c.frame=object()
        c.root.after.call_args.args[1]()
        c.present.assert_not_called()
        with patch('pad_center.time.monotonic',side_effect=[1,1.2]):
            c.fade_in(8,c.frame)
            c.root.after.call_args.args[1]()
        c.present.assert_called_once_with(8,1)
