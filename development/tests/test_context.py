"""Context rules with synthetic windows only. Never read a live browser or profile."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'source'))
import pad_context as ctx
import pad_profiles as pf
import pad_sites
import pad_win as win
import studio_schema as schema
import studio_session as session


def profile():
    return pf.validate(schema.migrate(pf.first_run(), True))


class Rules(unittest.TestCase):
    def setUp(self):
        self.cfg = profile()
        self.window = ctx.Window('chrome','Schedule — OrbitPad','Chrome_WidgetWin_1','www.example.org')
        self.rules = [
            ctx.rule('CHROME.EXE','contains','orbitpad','编辑'),
            ctx.rule('chrome','class','Chrome_WidgetWin_1','工作区'),
            ctx.rule('','domain','Example.ORG.','VS Code'),
            ctx.rule('chrome','host','www.example.org','Codex'),
        ]
        self.cfg.update(site_matching=True,context_rules=self.rules)

    def test_website_first_then_order_and_enabled(self):
        self.assertIs(ctx.match(self.cfg,self.window),self.rules[2])
        self.rules[2]['enabled'] = False
        self.assertIs(ctx.match(self.cfg,self.window),self.rules[3])
        self.cfg['site_matching'] = False
        self.assertIs(ctx.match(self.cfg,self.window),self.rules[0])
        self.rules[0],self.rules[1] = self.rules[1],self.rules[0]
        self.assertIs(ctx.match(self.cfg,self.window),self.rules[0])
        self.cfg['global_follow'] = False
        self.assertIsNone(ctx.match(self.cfg,self.window))

    def test_scopes_and_apex(self):
        for app in ctx.BROWSERS:
            for host in ['example.org','a.example.org','a.b.example.org']:
                self.assertIs(ctx.match(self.cfg,ctx.Window(app,host=host)),self.rules[2])
        for host in ['', 'example.org.evil.test','notexample.org']:
            self.assertIsNone(ctx.match(self.cfg,ctx.Window('chrome',title='example.org',host=host)))
        for app in ['other','firefox',ctx.GLOBAL,'']:
            self.assertIsNone(ctx.match(self.cfg,ctx.Window(app,host='example.org')))
        self.rules[2]['enabled'] = False
        self.assertIsNone(ctx.match(self.cfg,ctx.Window('chrome',host='x.www.example.org')))
        self.assertIsNone(ctx.match(self.cfg,ctx.Window('msedge',host='www.example.org')))

    def test_subwindows_and_literal_only(self):
        edge_title='Example — Microsoft\u200b Edge'
        row=ctx.rule('msedge','title',edge_title,'编辑')
        self.assertEqual(row['value'],'Example — Microsoft Edge')
        self.assertIs(ctx.match({'context_rules':[row]},ctx.Window('msedge',edge_title)),row)
        self.cfg['context_rules'] = [
            ctx.rule('code','title','a.*[0]','Codex'),
            ctx.rule('code','contains','[Release]','编辑'),
            ctx.rule('code','class','#32770','工作区')]
        for title,kind,ring in [
            ('A.*[0]','','Codex'),('A test0','',''),('X[release]','','编辑'),
            ('Save as','#32770','工作区'),('Save as','#327701','')]:
            hit=ctx.match(self.cfg,ctx.Window('code',title,kind))
            self.assertEqual(hit['ring'] if hit else '',ring)
            self.assertIsNone(ctx.match(self.cfg,ctx.Window('notepad',title,kind)))

    def test_no_implicit_opt_in_or_migration_edits(self):
        old = profile()
        before = copy.deepcopy(old)
        self.assertEqual(pf.validate(schema.migrate(old)),before)
        self.assertFalse(ctx.candidates(old,'chrome'))
        draft = session.Draft(old,write=False)
        draft.replace(self.cfg)
        self.assertFalse(draft.cfg.get('site_matching'))
        self.assertEqual(draft.cfg['context_rules'],self.rules)
        self.assertNotIn('context_rules',schema.public_wheel(self.cfg,1))
        self.assertNotIn('site_matching',schema.public_wheel(self.cfg,1))

    def test_profile_persists_rules_not_sample_or_other_metadata(self):
        with tempfile.TemporaryDirectory() as d, patch.object(pf,'CONFIG',Path(d)/'pad.json'):
            schema.rename(self.cfg,3,'New name')
            hit=ctx.match(self.cfg,self.window)
            self.assertEqual(ctx.start_wheel(self.cfg,'chrome','mouse',hit)[1],3)
            pf.save(self.cfg)
            data=pf.CONFIG.read_text('utf8')
            self.assertNotIn(self.window.title,data)
            self.assertNotIn(self.window.title,repr(self.window))
            self.assertEqual(json.loads(data)['context_rules'],self.rules)
            self.assertEqual(session.load()['context_rules'],self.rules)
            self.assertEqual(schema.title(session.load(),3),'New name')

    def test_rejects_duplicates_and_untrusted_data(self):
        for extra in [
            ctx.rule('chrome','contains','ORBITPAD','Codex'),
            dict(self.rules[0], value=''),
            dict(self.rules[0], value='x'*257),
            dict(self.rules[0], enabled=1),
            dict(self.rules[0], ring='nonexistent'),
            dict(self.rules[0], mode='regex'),
            dict(self.rules[0], mode=[]),
            dict(self.rules[0], app=''),
            dict(self.rules[0], app=ctx.GLOBAL),
            dict(self.rules[0], payload='test'),
            dict(self.rules[2], app='firefox'),
            None, [], {}, 'example.org',
        ]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                pf.validate(dict(self.cfg,context_rules=self.rules+[extra]))
        for params in [dict(site_matching='on'),dict(context_rules={}),dict(context_rules=[{}]*129)]:
            with self.assertRaises(ValueError):
                ctx.validate({**self.cfg,**params})

    def test_addresses(self):
        import urllib.parse
        before=urllib.parse.urlsplit.cache_info()
        self.assertEqual(ctx.address_host('https://local.example/private?q=temporary#fragment'),'local.example')
        self.assertEqual(urllib.parse.urlsplit.cache_info(),before)
        self.assertEqual(ctx.address_host('https://faß.de/path'),'')
        self.assertEqual(ctx.address_host('https://xn--fa-hia.de/path'),'xn--fa-hia.de')
        for bad in ('',None,'example.org:81','https://example.org','example.org/','example.org?test',
                    'a+b.test','co..uk','*.example.org','127.0.0.1#x','test@example.org','foo','a'*64+'.test'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ctx.domain(bad)
        self.assertEqual(ctx.address_host('EXAMPLE.ORG:443/a?code=42#b'),'example.org')
        self.assertEqual(ctx.address_host('https://example.org/path?q=https://other.test'),'example.org')
        self.assertEqual(ctx.address_host('http://例子.测试/文本'),ctx.domain('例子.测试'))
        for bad in ('https://example.org@other.test','ftp://example.org','user:pass@example.org',
                    'chrome://settings','file:///example.org','https://bad.test\\@host.test',
                    'about:blank','google search','example.org:bad','example.org:99999','a\nb.test',
                    'https:///example.org','http://[a.test',' https://example.org',None):
            self.assertEqual(ctx.address_host(bad),'',bad)

    def test_fixed_binding_device_order_and_six_wheel_limit(self):
        schema.set_wheels(self.cfg,'chrome',[2,0,4,5,1,6])
        schema.set_wheels(self.cfg,'chrome',[4,3,2],'keyboard')
        saved=copy.deepcopy(self.cfg)
        self.assertEqual(ctx.start_wheel(self.cfg,'chrome','mouse',self.rules[2]),([3,2,0,4,5,1],3))
        self.assertEqual(ctx.start_wheel(self.cfg,'chrome','keyboard',self.rules[2]),([4,3,2],3))
        self.assertEqual(ctx.start_wheel(self.cfg,'chrome','mouse',self.rules[2],'编辑'),([2,0,4,5,1,6],1))
        self.assertEqual(ctx.start_wheel(self.cfg,'chrome','mouse'),([2,0,4,5,1,6],None))
        self.assertEqual(self.cfg,saved)

    def test_referenced_wheel_and_pack_are_protected(self):
        with self.assertRaises(ValueError):
            schema.remove_app(self.cfg,'chrome')
        i = schema.add_wheel(self.cfg,'chrome','Local Test')
        schema.set_wheels(self.cfg,'chrome',[2])
        self.rules.append(ctx.rule('chrome','title','X','Local Test'))
        with self.assertRaises(ValueError):
            schema.remove_wheel(self.cfg,i)
        pack = pf.catalog()[0]
        pf.install(self.cfg,pack)
        self.rules.append(ctx.rule('new','contains','Doc',pack['profiles'][0]['title']))
        before=copy.deepcopy(self.cfg)
        with self.assertRaises(ValueError):
            pf.remove_pack(self.cfg,pack)
        self.assertEqual(before,self.cfg)


class Observation(unittest.TestCase):
    def setUp(self):
        self.target=(123,345)
        self.fg=self.enterContext(patch.object(win,'foreground',return_value=self.target))
        self.read=self.enterContext(patch.object(pad_sites,'current_host',return_value='example.org'))
        self.title=self.enterContext(patch.object(win,'window_title',return_value='Note'))
        self.kind=self.enterContext(patch.object(win,'window_class',return_value='Class'))
        self.block=self.enterContext(patch.object(win,'excluded',return_value=False))
        self.site=ctx.rule('','host','example.org','编辑')
        self.window=ctx.rule('chrome','title','Note','Codex')
        self.cfg=dict(site_matching=True,context_rules=[self.window,self.site])

    def test_no_unnecessary_observation(self):
        for override in [dict(context_rules=[]),dict(global_follow=False),dict(excluded_apps=['chrome']),
                         dict(context_rules=[dict(self.site,enabled=False)]),
                         dict(context_rules=[self.site],site_matching=False)]:
            ctx.observe({**self.cfg,**override},self.target,'chrome')
        for app in [ctx.GLOBAL,'other','']:
            ctx.observe(self.cfg,self.target,app)
        self.block.return_value=True
        ctx.observe(self.cfg,self.target,'chrome',preview=True)
        for call in (self.read,self.title,self.kind):
            call.assert_not_called()

    def test_reads_only_fields_needed(self):
        self.cfg['context_rules']=[self.site]
        sample=ctx.observe(self.cfg,self.target,'chrome')
        self.assertIs(ctx.match(self.cfg,sample),self.site)
        self.title.assert_not_called()
        self.kind.assert_not_called()
        self.cfg['context_rules']=[dict(self.window,mode='class',value='Class')]
        sample=ctx.observe(self.cfg,self.target,'chrome')
        self.assertEqual(ctx.match(self.cfg,sample)['mode'],'class')
        self.title.assert_not_called()
        self.read.assert_called_once()

    def test_same_window_rechecked_and_unavailable_site_falls_back(self):
        self.read.side_effect=['example.org','other.org','']
        for expected in (self.site,self.window,self.window):
            self.assertIs(ctx.match(self.cfg,ctx.observe(self.cfg,self.target,'chrome')),expected)
        self.assertEqual(self.read.call_count,3)

    def test_changed_focus_or_title_drops_invocation(self):
        self.fg.side_effect=[self.target,(123,234)]
        self.assertIsNone(ctx.observe(self.cfg,self.target,'chrome'))
        self.fg.side_effect=None
        self.title.side_effect=['Note','Other tab']
        self.assertIsNone(ctx.observe(self.cfg,self.target,'chrome'))

    def test_manual_preview_one_window_only(self):
        self.cfg.update(context_rules=[],site_matching=False)
        sample=ctx.observe(self.cfg,self.target,'chrome',preview=True)
        self.assertEqual((sample.title,sample.kind,sample.host),('Note','Class',''))
        self.read.assert_not_called()


class AddressBar(unittest.TestCase):
    def setUp(self):
        self.target = (451,452)
        self.enterContext(patch.object(win,'foreground',return_value=self.target))
        self.enterContext(patch.object(win,'window_class',return_value='Chrome_WidgetWin_1'))
        self.api=Mock()
        self.ui=SimpleNamespace(UIA_ClassNamePropertyId=1,UIA_EditControlTypeId=2,
                                UIA_ValuePatternId=3,IUIAutomationValuePattern=4,TreeScope_Descendants=5)
        root=self.api.ElementFromHandle.return_value
        root.CurrentProcessId=452
        self.bar=root.FindFirst.return_value
        self.bar.configure_mock(CurrentProcessId=452,CurrentControlType=2,CurrentIsOffscreen=False,
                                CurrentIsPassword=False,CurrentIsEnabled=True,CurrentHasKeyboardFocus=False)
        self.location=SimpleNamespace(CurrentClassName='LocationBarView')
        self.toolbar=SimpleNamespace(CurrentClassName='ToolbarView',CurrentProcessId=452)
        self.bar.GetCurrentPattern.return_value.QueryInterface.return_value.CurrentValue='https://example.org/test'

    def run_read(self):
        self.api.ControlViewWalker.GetParentElement.side_effect=[self.location,self.toolbar]
        return pad_sites._read_host(self.target,self.ui,self.api,time.monotonic()+1)

    def test_valid_bar_and_fail_closed(self):
        self.assertEqual(self.run_read(),'example.org')
        self.toolbar.CurrentClassName='EdgeToolbarView'
        self.assertEqual(self.run_read(),'example.org')
        for obj,k,bad in [(self.bar,'CurrentProcessId',999),(self.bar,'CurrentIsOffscreen',True),
                          (self.bar,'CurrentIsPassword',True),(self.bar,'CurrentHasKeyboardFocus',True),
                          (self.bar,'CurrentControlType',999),(self.toolbar,'CurrentClassName','Page'),
                          (self.location,'CurrentClassName','Page')]:
            with self.subTest(k=k),patch.object(obj,k,bad):
                self.assertEqual(self.run_read(),'')

    def test_single_worker_and_late_result_discarded(self):
        wake=threading.Event()
        def slow(*args):
            wake.wait(2)
            return 'example.org'
        with patch.object(pad_sites,'_lookup',side_effect=slow) as provider:
            try:
                self.assertEqual(pad_sites.current_host(self.target,.01),'')
                self.assertEqual(pad_sites.current_host(self.target,.01),'')
            finally:
                wake.set()
                self.assertTrue(pad_sites._busy.acquire(timeout=3))
                pad_sites._busy.release()
            self.assertEqual(provider.call_count,1)
        with patch.object(pad_sites,'_lookup',side_effect=OSError):
            self.assertEqual(pad_sites.current_host(self.target,1),'')
