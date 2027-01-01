import copy
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_context as ctx
import pad_profiles as pf
import pad_sites
import pad_web as web
import pad_win as win
import studio_schema as model
import studio_words


class WebTests(TestCase):
    def setUp(self):
        self.cfg=model.migrate(pf.first_run(),True)

    def test_install_and_matching(self):
        old=copy.deepcopy(self.cfg)
        for host in web.PRESETS:
            name=web.install(self.cfg,host)
            i=pf.names(self.cfg).index(name)
            self.assertEqual(pf.original(self.cfg,i),self.cfg['layers'][i])
            self.assertIsNone(ctx.match(self.cfg,ctx.Window('chrome',host=host)))
            cfg=dict(self.cfg,site_matching=True)
            for app in ctx.BROWSERS:
                hit=ctx.match(cfg,ctx.Window(app,host=host))
                self.assertEqual(hit['ring'],name)
                self.assertIsNone(ctx.match(cfg,ctx.Window(app,host=host+'.example.org')))
                self.assertEqual(ctx.start_wheel(cfg,app,'mouse',hit)[1],i)
            with self.assertRaises(ValueError):model.public_wheel(self.cfg,i)
            before=copy.deepcopy(self.cfg)
            with self.assertRaises(ValueError):web.install(self.cfg,host)
            self.assertEqual(before,self.cfg)
        pf.validate(self.cfg)
        for k in ('rules','extras','keyboard_rings','global_ring'):
            self.assertEqual(self.cfg[k],old[k])

    def test_site_checks_and_keys(self):
        target=(100,200)
        self.cfg['site_matching']=True
        with patch.object(win,'foreground',return_value=target), patch.object(win,'window_app',return_value='Chrome'), patch.object(win,'send_keys',return_value=True) as send, patch.object(pad_sites,'current_host') as read:
            for code,(host,name,shortcut,_) in web.ACTIONS.items():
                read.return_value='other.test'
                self.assertFalse(web.execute(self.cfg,target,code))
                send.assert_not_called()
                read.return_value=host
                self.assertTrue(web.execute(self.cfg,target,code))
                self.assertEqual(read.call_args.kwargs['page_only'], host!='chatgpt.com')
                self.assertNotIn(13,send.call_args.args[1])
                self.assertNotRegex(studio_words.EN.get(name,name),'[一-鿿]')
                send.reset_mock()
            self.cfg['site_matching']=False
            self.assertFalse(web.execute(self.cfg,target,code))
            send.assert_not_called()

    def test_short_bilibili_address(self):
        cfg=self.cfg
        cfg['site_matching']=True
        host='www.bilibili.com'
        name=web.install(cfg,host)
        cfg['context_rules'].append(ctx.rule('chrome','contains','Video','编辑'))
        for app in ctx.BROWSERS:
            for url in ('https://www.bilibili.com/video/test','bilibili.com/video/test'):
                sample=ctx.Window(app,'Video',host=ctx.address_host(url))
                self.assertEqual(ctx.match(cfg,sample)['ring'],name)
            for bad in ('','live.bilibili.com','bilibili.com.test','notbilibili.com'):
                self.assertIsNone(ctx.match(cfg,ctx.Window(app,host=bad)))
        cfg['context_rules'].append(ctx.rule('chrome','host','bilibili.com','工作区'))
        self.assertEqual(ctx.match(cfg,ctx.Window('chrome',host='bilibili.com'))['ring'],'工作区')
        target=(123,456)
        with patch.object(win,'foreground',return_value=target), patch.object(win,'window_app',return_value='msedge'), patch.object(win,'send_keys',return_value=True) as send, patch.object(pad_sites,'current_host',side_effect=['bilibili.com','live.bilibili.com','']) as read:
            code=web.token(host,'9')
            self.assertTrue(web.execute(cfg,target,code))
            self.assertFalse(web.execute(cfg,target,code))
            self.assertFalse(web.execute(cfg,target,code))
            send.assert_called_once_with(target,[32])
            self.assertEqual(web.ACTIONS[code][2],web.ACTIONS[web.token(host,'5')][2])
            read.assert_called_with(target,.16,page_only=True)

    def test_editable_focus(self):
        api=Mock()
        ui=SimpleNamespace(UIA_EditControlTypeId=1,UIA_ComboBoxControlTypeId=2,UIA_DocumentControlTypeId=3)
        def node(kind,role=''):
            return SimpleNamespace(CurrentProcessId=8,CurrentControlType=kind,CurrentAriaRole=role,CurrentIsPassword=False)
        for kind,role,expected in [(3,'',True),(1,'',False),(2,'',False),(4,'textbox',False),(4,'button',True)]:
            api.GetFocusedElement.return_value=node(kind,role)
            api.ControlViewWalker.GetParentElement.return_value=node(3)
            self.assertEqual(pad_sites._page_focus(api,ui,8),expected)
            self.assertFalse(pad_sites._page_focus(api,ui,9))
