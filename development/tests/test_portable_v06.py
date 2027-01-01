"""Portable data and Studio previews. No system input, devices or network."""
import os
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_profiles as pf
import studio_schema as model


class Portable(unittest.TestCase):
    def setUp(self):
        self.cfg=pf.validate(model.migrate(pf.first_run(),True))
        self.doc=model.template_doc('办公编辑')
        self.doc['macSymbols']={'8':'star.fill','9':'pencil'}
        self.doc['extensions']={'org.example':{'note':'local only'}}

    def test_persist_and_private_default(self):
        c=self.cfg
        idx=model.import_wheel(c,'chrome',self.doc)
        with tempfile.TemporaryDirectory() as tmp, patch.object(pf,'CONFIG',Path(tmp)/'pad.json'):
            pf.save(c)
            c=pf.load()
        self.assertEqual(model.public_wheel(c,idx,include_extensions=True),self.doc)
        self.assertNotIn('extensions',model.public_wheel(c,idx))
        other=model.add_wheel(c,'chrome','Other',source=idx)
        model.swap(c,other,'8','9')
        self.assertEqual(model.public_wheel(c,other)['macSymbols']['9'],'star.fill')
        model.put_piece(c,other,'9',(model.DEFAULT_SLOT,None,None))
        self.assertNotIn('9',model.public_wheel(c,other)['macSymbols'])
        self.assertEqual(model.public_wheel(c,idx)['macSymbols'],self.doc['macSymbols'])

    def test_invalid_input_never_mutates_draft(self):
        before=deepcopy(self.cfg)
        for extra in [{'style':{'count':5}}, {'style':{'colors':{'x':'#010203'}}},
                      {'macSymbols':{'8':'../file'}}, {'extensions':{'org.example':'X'*17000}},
                      {'icons':{'8':[]}}, {'style':{'accent':'#GGGGGG'}}]:
            with self.subTest(field=next(iter(extra))),self.assertRaises(ValueError):
                model.import_wheel(self.cfg,'chrome',self.doc|extra)
            self.assertEqual(self.cfg,before)
        for token in ['OP:secret','OS:test','OD:dial_user_1','OM:private','Ctrl+F13',None]:
            self.doc['slots']['*']=['Hidden',token]
            with self.assertRaises(ValueError):model.import_wheel(self.cfg,'chrome',self.doc)
            self.assertEqual(self.cfg,before)

    def test_disabled_unknown_and_distinct_refresh(self):
        self.doc['slots']['/']=['Future','OD:future']
        self.doc['slots']['9']=['Hard reload','OD:reload']
        c,i,disabled=model.prepare_wheel(self.cfg,'chrome',self.doc)
        self.assertEqual(disabled,['/'])
        self.assertEqual(model.slot(c,i,'/'),['Future',''])
        self.assertEqual(model.slot(c,i,'9')[1],'OD:reload')
        self.assertNotIn('OD:reload',model.SHARED)
        self.assertEqual(len(model.SHARED),35)
        self.assertTrue(model.SHARED<=model.cat.BUILTINS.keys())
        self.assertEqual(self.doc['slots']['/'][1],'OD:future')

    def test_long_names(self):
        self.doc['name']='好'*48
        for suffix in ('',' 2',' 3'):
            i=model.import_wheel(self.cfg,'chrome',self.doc)
            self.assertEqual(model.title(self.cfg,i),'好'*(48-len(suffix))+suffix)

    def test_anonymous_copy_excludes_private_and_hidden_data(self):
        self.doc['name']='Private'
        self.doc['slots']['8']=['Private','OD:copy']
        self.doc['slots']['/']=['Private','OD:save']
        i=model.import_wheel(self.cfg,'chrome',self.doc)
        model.assign(self.cfg,i,'9',['Private','OD:dial_volume'])
        pf.validate(self.cfg)
        before=deepcopy(self.cfg)
        doc,omitted=model.share_copy(self.cfg,i)
        self.assertTrue({'9','/'}<=set(omitted))
        self.assertNotIn('Private',str(doc))
        self.assertNotIn('extensions',doc)
        self.assertNotIn('macSymbols',doc)
        self.assertEqual(self.cfg,before)
        receiver=pf.validate(model.migrate(pf.first_run(),True))
        self.assertEqual(model.prepare_wheel(receiver,'chrome',doc)[2],[])

    def test_all_templates_are_declarative(self):
        for name in model.TEMPLATES:
            doc=model.template_doc(name)
            c,i,disabled=model.prepare_wheel(self.cfg,'chrome',doc)
            self.assertFalse(disabled)
            self.assertEqual(model.wheel_keys(c,i),pf.RING)
            self.assertTrue(all(not token or token in model.cat.BUILTINS for _,token in c['layers'][i].values()))

    def test_online_catalog_and_update_at_capacity(self):
        import pad_gallery as g
        import pad_store
        folder=Path(__file__).resolve().parents[1]/'publish'
        def fixture(name):
            return (folder/name).read_bytes().replace(b'\r\n',b'\n')
        with patch.object(pad_store,'fetch',side_effect=fixture):
            entries=g.online()
        self.assertEqual(len(entries),12)
        self.assertEqual(set(r['group'] for r in entries),{'Office','Adobe'})
        for entry in entries:
            self.assertNotIn('apps',entry['doc'])
            g.install(self.cfg,'chrome',entry)
        entry=entries[0]
        c,i=g.install(self.cfg,'chrome',entry)
        model.assign(c,i,'8',['Personal','OD:save'])
        model.set_wheels(c,'notepad',[i])
        while len(model.app_wheels(c,'chrome'))<6:
            model.add_wheel(c,'chrome',model.new_name(c,'Sample'))
        before=deepcopy(c)
        with self.assertRaises(ValueError):g.install(c,'chrome',entry,i)
        with self.assertRaises(ValueError):g.install(c,'chrome',entries[1])
        self.assertEqual(c,before)
        updated=entry|dict(version=entry['version']+1)
        old=next(r for r in g.installed(c,'chrome') if r['index']==i)
        self.assertEqual(g.update_for(old,[updated]),updated)
        result,j=g.install(c,'chrome',updated,i)
        self.assertEqual(len(model.app_wheels(result,'chrome')),6)
        self.assertNotIn(i,model.app_wheels(result,'chrome'))
        self.assertIn(j,model.app_wheels(result,'chrome'))
        self.assertEqual(model.app_wheels(result,'notepad'),[i])
        self.assertEqual(model.slot(result,i,'8'),['Personal','OD:save'])
        self.assertNotEqual(model.slot(result,j,'8'),model.slot(result,i,'8'))
        self.assertNotIn('gallery',model.public_wheel(result,j)['style'])
        self.assertEqual(c,before)

    def test_bad_digest_rejected(self):
        import pad_gallery as g
        import pad_store
        item=dict(id='adobe',name='Test',version=1,sha256='0'*64)
        with patch.object(pad_store,'index',return_value=[item]),patch.object(pad_store,'fetch',return_value=b'{}'):
            with self.assertRaises(ValueError):g.online()
