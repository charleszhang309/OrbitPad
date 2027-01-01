"""Synthetic local actions only. No system clipboard, UIA targets or input."""
import sys
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_smart as smart
import pad_content as content
import pad_system as system
import pad_profiles as pf
import pad_catalog as cat
import pad_actions as actions
import studio_schema as model
import pad_gallery as gallery


class Smart(unittest.TestCase):
    def test_single_pass(self):
        read = Mock(return_value='{clipboard}')
        result = smart.render('{date} {time} {selection} {selection} {other}',read,datetime(2026,1,2,3,4,5))
        self.assertEqual(result,'2026-01-02 03:04:05 {clipboard} {clipboard} {other}')
        read.assert_called_once_with('selection')

    def test_size_controls(self):
        for value in ['','  ','a\0b','a'*(smart.LIMIT+1),None]:
            with self.assertRaises(ValueError):
                smart.bounded(value)
        with self.assertRaises(ValueError):
            smart.render('{selection}'*8,lambda _: 'X'*5000)

    def test_transformations(self):
        for operation, expected in {
            'trim':'a \n\nb\na', 'join':'a b a','blank':' a \nb\na',
            'unique':' a \n\nb\na','sort':'\n a \na\nb','upper':' A \n\nB\nA'
        }.items():
            self.assertEqual(smart.transform(operation,' a \n\nb\na'),expected)
        self.assertEqual(smart.transform('spaces','a  \tb\nc'),'a b\nc')
        self.assertEqual(smart.transform('unique','a\nb\na'),'a\nb')
        self.assertEqual(smart.transform('stats','a\nb',True),'Characters 3   Lines 2   Words 2')
        self.assertEqual(smart.transform('decode',smart.transform('encode','中文 + /?')),'中文 + /?')
        for bad in ('%a','%ff','%XY'):
            with self.assertRaises(ValueError):
                smart.transform('decode',bad)

    def test_json_lossless(self):
        raw = r'{"a":1.234567890123456789,"a":[1e999,"a\\\"b",{},[]]}'
        formatted = smart.transform('json', raw)
        self.assertIn('\n  "a": ',formatted)
        self.assertEqual(smart.transform('compact',formatted),raw)
        for bad in ('[NaN]','[Infinity]','{','['*200+']'*200):
            with self.assertRaises(ValueError):
                smart.transform('json',bad)

    def test_suggestions_are_local(self):
        for text, key in [('[]','json'),('https://example.com','domain'),(r'C:\Example\data.txt','basename'),
                          ('def example():','review'),('hello','translate'),('中文','summary'),('a\nb','unique')]:
            self.assertIn(key,smart.recommend(text))
        self.assertEqual(smart.transform('domain','https://example.com/private'),'example.com')
        for key in smart.PROMPTS:
            for lang in (True,False):
                self.assertTrue(smart.transform(key,'Test',lang).endswith('\n\nTest'))

    def test_no_repeated_file_access(self):
        with patch.object(content,'explorer',return_value=r'C:\demo\a.txt') as read:
            self.assertEqual(content.collect((1,2),'prompt','{filename} {filepath}',None,lambda:True),
                             r'a.txt C:\demo\a.txt')
            read.assert_called_once()

    def test_legacy_prompt_is_literal(self):
        cfg = {'prompts':{'1':['test','{clipboard}']}}
        actions.setup(cfg)
        self.assertNotIn('dynamic_prompts',cfg)
        with self.assertRaises(ValueError):
            actions.setup(dict(cfg,dynamic_prompts=['99']))
        c = SimpleNamespace(cfg=cfg,router=Mock())
        engine = actions.Engine(c)
        with patch.object(content.win,'foreground',return_value=(1,2)),patch.object(content.win,'codex_app',return_value=False),patch.object(content,'start') as start:
            engine.execute('OP:P1',(1,2))
            start.assert_not_called()
            cfg['dynamic_prompts']=['1']
            engine.execute('OP:P1',(1,2))
            start.assert_called_once_with(c,(1,2),'prompt','{clipboard}')

    def test_all_templates_and_no_macro_execution(self):
        cfg = pf.validate(model.migrate(pf.first_run(),True))
        rows = [r for r in gallery.bundled() if r['group']=='上下文操作']
        self.assertEqual(len(rows),5)
        for entry in rows:
            draft,idx = gallery.install(cfg,'chrome',entry)
            self.assertTrue(model.style(draft,idx)['gallery'])
            self.assertNotIn('template',model.public_wheel(draft,idx)['style'])
            self.assertEqual(len(draft['layers']),len(cfg['layers'])+1)
        for prefix, choices in [('smart_',smart.ACTIONS),('sys_',smart.SYSTEM)]:
            for name in choices:
                token = 'OD:'+prefix+name
                self.assertIn(token,cat.BUILTINS)
                with self.assertRaises(ValueError):
                    cat.validate_payload('builtin',token)
        self.assertEqual(cat.BUILTINS['OD:path'][1],'Ctrl+Shift+C')
        self.assertEqual(cat.BUILTINS['OD:folder'][1],'Ctrl+Shift+N')

    def test_system_actions_mocked(self):
        with patch.object(system.win,'send_keys') as send,patch.object(system.os,'startfile') as launch:
            system.system(None,(1,2),'next')
            send.assert_called_once_with((1,2),[91,16,39])
            system.system(None,(1,2),'sound')
            launch.assert_called_once_with('ms-settings:sound')
        with patch.object(system.messagebox,'askokcancel',return_value=False),patch.object(system.win,'u') as api:
            system.system(Mock(),(1,2),'lock')
            api.LockWorkStation.assert_not_called()

    def test_dropped_result_and_no_clipboard_fallback(self):
        target=(33,44)
        c=SimpleNamespace(router=Mock(generation=1),busy=False,visible=False,paused=False,root=Mock(),notice=Mock())
        c.router.excluded.return_value=False
        c.root.clipboard_get.return_value='from clipboard'
        with patch.object(content.win,'foreground',return_value=target),patch.object(content.win,'u') as api, \
             patch.object(content,'selection',return_value='from selection') as read, \
             patch.object(content,'preview') as show,patch.object(content.threading,'Thread') as thread:
            thread.side_effect=lambda **kw:SimpleNamespace(start=kw['target'])
            api.GetAsyncKeyState.return_value=0
            c.paused=True
            content.start(c,target,'smart_clip')
            c.paused=False
            content.start(c,target,'smart_select')
            c.router.generation+=1
            c.root.after.call_args.args[1]()
            show.assert_not_called()
            read.assert_called_once()
            read.side_effect=ValueError('private')
            content.start(c,target,'smart_translate')
            c.root.after.call_args.args[1]()
            show.assert_not_called()
            c.notice.assert_called_once_with(content.FAILED)
            c.root.clipboard_get.assert_not_called()
            content.start(c,target,'smart_trim')
            c.root.after.call_args.args[1]()
            show.assert_called_once_with(c,'from clipboard','trim')
            c.root.clipboard_clear.assert_not_called()
            c.root.clipboard_append.assert_not_called()
