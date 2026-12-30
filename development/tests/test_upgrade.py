import sys,tempfile,unittest,time
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_profiles as p,pad_center as pc,pad_tools as ui,pad_icons, pad_wheel as wh,pad_win as win
class Upgrade(unittest.TestCase):
 def test_icons(self):
    c=p.validate(p.defaults())
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'icon.png'
        wh.Image.new('RGB',(120,80),'#ffeeff').save(path)
        icon=pad_icons.encode(path)
        path.unlink()
        self.assertEqual(pad_icons.thumb(icon,24).size,(24,16))
        c['icons']={'Codex':{'7':icon}}
        self.assertNotEqual(wh.paint(c,0,'7','demo').tobytes(),wh.paint(dict(c,icons={}),0,'7','demo').tobytes())
 def test_timeline(self):
    root=pc.tk.Tk();root.withdraw();self.addCleanup(root.destroy)
    var=pc.tk.StringVar(root,'Ctrl+A@320 > Ctrl+C')
    w=ui.timeline(root,var)
    buttons={b.cget('text'):b for b in w.winfo_children() if isinstance(b,pc.tk.Button)}
    buttons['完成'].invoke()
    self.assertEqual(var.get(),'Ctrl+A@320 > Ctrl+C')
    self.assertRaises(ValueError,p.sequence,'Ctrl+A@20000')
    self.assertRaises(ValueError,p.sequence,'F13@200')
 def test_delay(self):
    c=pc.Center.__new__(pc.Center)
    c.cfg=p.validate(p.defaults());c.cfg['macro']=True
    c.cfg['direct'][0]['1']=['复制','Ctrl+A@410 > Ctrl+C']
    c.router=win.Router();c.busy=c.visible=False;c.root=Mock()
    with patch.object(win,'exe',return_value='codex'),patch.object(win,'foreground',return_value=(1,2)),patch.object(win,'send',return_value=True):
        c.direct(('1',(1,2),0,time.monotonic()))
        self.assertEqual(c.root.after.call_args.args[0],410)

 def test_encoder(self):
    c=pc.Center.__new__(pc.Center)
    c.cfg=p.validate(dict(p.defaults(),wheels={'photoshop':[']','[']}))
    c.router=win.Router();c.busy=c.visible=False
    with patch.object(win,'foreground',return_value=(1,2)),patch.object(win,'exe',side_effect=['Photoshop','Photoshop','other']),patch.object(win,'send') as send,patch.object(win,'volume') as vol:
        for step in [-1,1,1]:c.encoder(((1,2),step,0,time.monotonic()))
        self.assertEqual([v.args[1] for v in send.call_args_list],[']','['])
        vol.assert_called_once_with(1)
        c.visible=True;c.encoder(((1,2),-1,0,time.monotonic()))
        self.assertEqual(send.call_count,2)

 def test_theme(self):
    import math
    for count in [4,6,8]:
        c=p.validate(dict(p.defaults(),compact=True,theme={'scale':75,'count':count,'color':p.ACCENTS[2]}))
        self.assertEqual(wh.paint(c,0,'8','demo').size,(303,303))
        keys=p.ring_keys(c)
        for j,key in enumerate(keys):
            a=math.radians(j*360/count-90)
            self.assertEqual(wh.hit(290+145*math.cos(a),306+145*math.sin(a),keys),('slot',key))

 def test_via(self):
    import pad_via as v,json
    data=Path(v.__file__).with_name('via-demo.json').read_bytes()
    profile=v.parse(data)
    self.assertEqual(profile['encoders'],['e0'])
    self.assertEqual(len(profile['keys']),10)
    profile['bindings']['0']='9'
    self.assertIn('Alt+2',v.simulate(profile,0,p.validate(p.defaults()),0))
    for changed in [data.replace(b'0,0',b'5,1'),data.replace(b'0,0',b'1,1'),data.replace(b'"w":2',b'"r":30')]:
        self.assertRaises(ValueError,v.parse,changed)
 def test_online(self):
    import pad_store as st,json,copy
    d=Path(__file__).resolve().parents[1]/'publish'
    with patch.object(st,'fetch',side_effect=lambda file:(d/file).read_bytes()):
        row=st.index()[0];pack=st.download(row)
        self.assertRaises(ValueError,st.download,dict(row,sha256='0'*64))
        c=st.merge(p.validate(p.defaults()),pack)
        c['layers'][6]['9']=['测试','Ctrl+9']
        changed=copy.deepcopy(pack);changed['version']=2
        changed['profiles'][0]['keys']['7']=['新版','Ctrl+7']
        updated=st.merge(c,changed)
        self.assertEqual(updated['layers'][6]['9'],['测试','Ctrl+9'])
        self.assertEqual(updated['layers'][6]['7'],['新版','Ctrl+7'])
