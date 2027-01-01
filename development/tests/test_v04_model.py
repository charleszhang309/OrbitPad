"""Migration, version integrity and stable menu identities. No device or OS input."""
import json
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_actions
import pad_profiles as pf
import pad_catalog as cat
import pad_store
import studio_schema as m
import studio_session as s
import studio_words as words

def sample(fresh=False):
    return pf.validate(m.migrate(pf.first_run(),fresh=fresh))

class Migrate(unittest.TestCase):
    def test_initial(self):
        c=sample(True)
        self.assertTrue(c['mouse_enabled'])
        self.assertFalse(c['keyboard_enabled'])
        self.assertEqual((c['mouse_button'],c['mouse_gesture']),(2,'hold'))
        self.assertEqual(pf.rings(c,'unknown'),[m.global_index(c)])
        self.assertEqual(pf.rings(c,'codex'),[0,1,6])
    def test_preserve(self):
        c=pf.first_run()
        c.update(mouse_enabled=True,mouse_button=2,mouse_release=True,keyboard_enabled=False)
        c['theme'].update(color='#5ADCB0',scale=125)
        i=pad_actions.assistant(c)
        pad_actions.assign(c,'direct',0,'2','AI','OP:L'+pf.names(c)[i])
        c['direct'][i]['3']=['启动','OP:sky']
        old=deepcopy(c)
        c=pf.validate(m.migrate(c))
        for k in ('layers','direct'):
            self.assertEqual(old[k],c[k][:-1])
        for k in ('mouse_enabled','mouse_button','keyboard_enabled','mouse_release','theme','layer_taps'):
            self.assertEqual(old[k],c[k])
        self.assertEqual(old['layer_taps']['Codex|2'][1],'Alt+M')
        self.assertEqual(c,pf.validate(m.migrate(deepcopy(c))))
        self.assertEqual(pf.rings(c,'codex'),[0,1,6,i])
    def test_manual_selection(self):
        c=pf.validate(dict(pf.defaults(),layer=3,auto=False,follow=False))
        before=pf.rings(c,'test')
        self.assertEqual(pf.rings(m.migrate(c),'test'),before)
    def test_extras_without_explicit_application(self):
        c=pf.validate(pf.defaults())
        i=pf.add_ring(c,'app','Shared',0)
        initial=pf.rings(c,'app')
        self.assertNotIn('app',c['rules'])
        self.assertEqual(pf.rings(m.migrate(c),'app'),initial)
        self.assertIn('app',m.users(c,i))
    def test_stable_name(self):
        c=sample()
        m.rename(c,0,'Shell')
        self.assertEqual(m.title(c,0),'Shell')
        with self.assertRaises(ValueError):m.rename(c,0,'Word')
        m.rename(c,0,'Codex')
        self.assertEqual(m.title(c,0),'Codex')
    def test_mouse_and_keyboard_lists(self):
        c=sample()
        m.set_wheels(c,'codex',[1,0],'keyboard')
        self.assertEqual(pf.macro_layer(c,'codex'),1)
        self.assertEqual(pf.rings(c,'codex'),[0,1,6])
        self.assertEqual(pf.rings(c,'codex','keyboard'),[1,0])
        self.assertEqual(pf.macro_layer(c,'other'),m.global_index(c))
        c['global_follow']=False
        self.assertEqual(pf.rings(c,'codex'),[m.global_index(c)])
        self.assertEqual(m.app_wheels(c,'codex'),[0,1,6])
        c.update(follow=False,auto=False,layer=3)
        self.assertEqual(pf.macro_layer(c,'codex'),3)
    def test_restore_template(self):
        c=sample()
        for name in m.TEMPLATES:
            i=m.add_wheel(c,'codex',m.new_name(c,name),preset=name)
            self.assertEqual(pf.original(c,i),c['layers'][i])
            for key in pf.DIGITS:self.assertEqual(pf.original(c,i,True)[key],m.DEFAULT_SLOT)
            m.set_wheels(c,'codex',[0,1,6])
            m.remove_wheel(c,i)
        g=m.global_index(c)
        self.assertEqual(pf.original(c,g)['8'],['复制','OD:copy'])
        self.assertEqual(pf.original(c,g,True)['8'],m.DEFAULT_SLOT)
    def test_plugin_preservation(self):
        c=sample()
        office=next(k for k in pf.catalog() if k['id']=='office')
        self.assertIn('winword',c['implicit_apps'])
        for _ in range(2):
            pf.install(c,office)
            for k in office['profiles']:
                self.assertIn(pf.names(c).index(k['title']),m.app_wheels(c,k['apps'][0]))
            pf.remove_pack(c,office)
        pf.install(c,office)
        i=m.add_wheel(c,'excel','New wheel')
        m.set_wheels(c,'excel',[i],'keyboard')
        pf.remove_pack(c,office)
        self.assertIn(pf.names(c).index('New wheel'),m.app_wheels(c,'excel'))
        self.assertEqual(pf.names(c)[pf.macro_layer(c,'excel')],'New wheel')
    def test_custom_rule_and_plugin_update(self):
        c=sample()
        m.set_wheels(c,'winword',[4])
        p=next(k for k in pf.catalog() if k['id']=='office')
        c=pad_store.merge(c,p)
        self.assertEqual(pf.rings(c,'winword')[0],4)
        i=pf.names(c).index('Word')
        m.assign(c,i,'d',['Sample','Ctrl+Q'])
        c=pad_store.merge(c,dict(p,version=p['version']+1))
        self.assertEqual(m.slot(c,i,'d'),['Sample','Ctrl+Q'])
    def test_all_counts_and_safe_extra_slots(self):
        c=sample()
        for n in [4,6,8,10,12]:
            m.style(c,1,True)['count']=n
            keys=pf.ring_keys(c,1)
            self.assertEqual((len(keys),len(set(keys))),(n,n))
            self.assertEqual(len(pf.ring_keys(c,0)),8)
            self.assertTrue(all(len(m.slot(c,1,k))==2 for k in keys))
        m.style(c,1,True)['colors']={'8':'#84dfce'}
        a=m.get_piece(c,1,'8')
        m.swap(c,1,'8','a')
        self.assertEqual(m.get_piece(c,1,'a'),a)
        self.assertEqual(m.slot(c,1,'8'),m.DEFAULT_SLOT)
        pf.validate(c)
    def test_children(self):
        c=sample()
        m.assign(c,0,'8',['Child','OR:编辑'])
        with self.assertRaises(ValueError):m.assign(c,1,'2',['Loop','OR:Codex'])
        with self.assertRaises(ValueError):m.assign(c,1,'2',['Nested','OR:自定义'])
        m.assign(c,1,'2',['Switch','OW:Codex'])
        pf.validate(c)
    def test_portable_wheel(self):
        c=sample()
        doc=m.public_wheel(c,0)
        self.assertFalse({'macros','custom_actions','direct','prompts'}&doc.keys())
        i=m.import_wheel(c,'chrome',doc)
        self.assertEqual(c['layers'][i],c['layers'][0])
        for token in ('OP:P1','OX:hidden','OM:secret','OR:Codex'):
            doc['slots']['9'][1]=token
            with self.assertRaises(ValueError):m.import_wheel(c,'chrome',doc)
        m.assign(c,0,'9',['Prompt','OP:P1'])
        self.assertRaises(ValueError,m.public_wheel,c,0)
    def test_portable_name_boundary_preserves_style_and_duplicate(self):
        c=sample()
        doc=m.public_wheel(c,0)
        doc['name']='跨平台长名称示例 Long Wheel Name 12'
        doc['style']={'count':12,'accent':'#176578','colors':{'8':'#FFB355'}}
        a=m.import_wheel(c,'chrome',doc)
        b=m.import_wheel(c,'chrome',doc)
        self.assertEqual(m.title(c,a),doc['name'])
        self.assertEqual(m.title(c,b),doc['name']+' 2')
        self.assertNotEqual(m.title(c,a),m.title(c,b))
        for idx in (a,b):
            self.assertEqual(m.public_wheel(c,idx)['style'],doc['style'])
    def test_invalid_shapes(self):
        c=sample()
        for k,v in [('icons',[]),('icons',{'Codex':[]}),('icons',{'Codex':{'1':[]}}),
            ('via',None),('via',{'id':[]}),('keyboard_rings',{'codex':['fake']}),
            ('layers',None),('packs',[{}]),('theme',[]),('schema_version',5)]:
            d=s.Draft(c,write=False)
            with self.subTest(k=k,v=v):
                with self.assertRaises(ValueError):d.replace(dict(c,**{k:v}))
                self.assertEqual(c,d.cfg)
    def test_save_reload_conflict_and_undo(self):
        with tempfile.TemporaryDirectory() as t,patch.object(pf,'CONFIG',Path(t)/'pad.json'):
            legacy=pf.save(pf.first_run())
            d=s.Draft(s.load())
            prev=deepcopy(d.cfg)
            d.cfg['theme']['color']='#123456'
            d.record(prev)
            d.master('keyboard_enabled',False)
            self.assertEqual(s.load()['theme'],legacy['theme'])
            self.assertFalse(s.load()['keyboard_enabled'])
            d.step()
            self.assertFalse(d.cfg['keyboard_enabled'])
            d.step(True)
            self.assertEqual(d.cfg['theme']['color'],'#123456')
            d.apply()
            self.assertEqual(s.load(),d.base)
            b=list((Path(t)/'backups').glob('*.json'))
            self.assertEqual(len(b),1)
            self.assertEqual(json.loads(b[0].read_text('utf8')),legacy)
            pf.CONFIG.write_bytes(b'{}')
            with self.assertRaises(ValueError):d.apply()
            self.assertEqual(pf.CONFIG.read_bytes(),b'{}')
    def test_english_first_run(self):
        with tempfile.TemporaryDirectory() as t,patch.object(pf,'CONFIG',Path(t)/'pad.json'),patch.object(s,'system_language',return_value='en'):
            c=s.load()
            self.assertEqual(c['language'],'en')
            self.assertTrue(c['prompts']['1'][1].isascii())
            self.assertFalse(pf.CONFIG.exists())
            pf.save(pf.first_run())
            self.assertEqual(s.load()['language'],'zh')
    def test_every_action_in_english(self):
        choices={item[0] for item in cat.BUILTINS.values()}
        rows=pf.first_run()['layers']+[r['keys'] for pack in pf.catalog() for r in pack['profiles']]
        choices.update(pair[0] for row in rows for pair in row.values())
        words.language('en')
        self.addCleanup(words.language,'zh')
        for name in choices:
            self.assertNotRegex(words.tr(name),'[\u4e00-\u9fff]')

    def test_codex_assistant_is_shared_and_preserves_tap(self):
        cfg=sample(True)
        old=deepcopy(cfg['direct'][0]['2'])
        idx=pad_actions.assistant(cfg)
        for app in ('codex','chatgpt'):
            self.assertIn(idx,pf.rings(cfg,app))
        self.assertEqual(cfg['direct'][idx]['3'][1],'OP:sky')
        self.assertEqual(cfg['direct'][idx]['5'][1],'OP:voice')
        self.assertEqual(cfg['layers'][idx]['3'][1],'OP:skill')
        m.assign(cfg,0,'2',['助手','OP:LAI 助手'],True)
        pf.validate(cfg)
        self.assertEqual(cfg['layer_taps']['Codex|2'],old)
        m.assign(cfg,0,'2',old,True)
        self.assertNotIn('Codex|2',cfg['layer_taps'])
        with self.assertRaises(ValueError):pad_actions.assistant(cfg)
    def test_desktop_has_no_phantom_app_rule(self):
        cfg=sample(True);cfg['keyboard_enabled']=True
        pf.set_mode(cfg,m.GLOBAL,True)
        self.assertTrue(pf.is_macro(cfg,m.GLOBAL))
        self.assertFalse(pf.is_macro(cfg,'explorer'))
        self.assertNotIn(m.GLOBAL,cfg['rules'])
        self.assertEqual(pf.macro_layer(cfg,m.GLOBAL),m.global_index(cfg))
        pf.set_mode(cfg,'douyin',True)
        self.assertEqual(pf.rings(cfg,'douyin')[0],m.global_index(cfg))
        pf.validate(cfg)
