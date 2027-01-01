"""Qt interaction tests. No OS shortcuts, device hooks or persistent configuration."""
from pathlib import Path
from unittest.mock import patch
import json,os,re,sys,unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from PySide6.QtCore import QEvent,QTimer,Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QLabel,QWidget,QLineEdit,QPushButton
import pad_profiles as pf
import studio_window as studio
import studio_schema as m
import studio_design as design
import studio_words as words
import studio_library as library
import studio_devices as via
import studio_macros as macros
from studio_ui import Combo,Choice,Form,KeyField
from studio_canvas import point,png_icon,from_png

class Interaction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.app.setStyle('Fusion')
    def setUp(self):
        cfg=m.migrate(pf.first_run(),True)
        cfg['animations']=False
        self.w=w=studio.Studio(cfg,foreground='codex',scan=False)
        w.setAttribute(Qt.WA_DontShowOnScreen)
        w.show()
        self.app.processEvents()
        self.addCleanup(self.shutdown)
    def shutdown(self):
        self.w.draft.discard()
        self.w.close();self.w.deleteLater()
        self.app.sendPostedEvents(None,QEvent.DeferredDelete)
        words.language('zh')
    def button(self,text):
        self.app.processEvents()
        return next(b for b in self.w.centralWidget().findChildren(QPushButton) if b.text().strip()==text and b.isVisible())
    def test_surface_drag_is_one_undo_step(self):
        from PySide6.QtWidgets import QSlider
        w=self.w
        w.go('settings','appearance')
        slider=w.centralWidget().findChild(QSlider,'surface_transparency')
        initial=slider.value()
        slider.setSliderDown(True)
        for n in (12,48,100):slider.setValue(n)
        slider.setSliderDown(False)
        self.assertEqual(w.cfg['theme']['transparency'],100)
        self.assertEqual(len(w.draft.undo),1)
        w.undo()
        self.assertEqual(m.transparency(w.cfg),initial)
        w.undo(True)
        self.assertEqual(m.transparency(w.cfg),100)

    def test_reset_wheel_finish_preserves_other_settings(self):
        import copy
        w=self.w
        w.cfg['theme'].update(scale=125,opacity=85,color='#c1eae4',count=8,
                              finish='graphite',transparency=30,reduce_motion=True)
        w.go('settings','appearance')
        before=copy.deepcopy(w.cfg)
        expected=copy.deepcopy(before)
        for key in ('finish','transparency','reduce_motion'):
            del expected['theme'][key]
        self.button('恢复主题默认值').click()
        self.assertEqual(w.cfg,expected)
        w.undo()
        self.assertEqual(w.cfg,before)
        w.undo(True)
        self.assertEqual(w.cfg,expected)

    def test_gallery_preview_install_and_detach(self):
        import studio_apps as apps
        w=self.w
        before=json.dumps(w.cfg)
        def choose(dialog):
            picker=dialog.listing
            self.assertEqual(picker.count(),14)
            for i in range(picker.count()):
                picker.setCurrentRow(i)
                self.assertEqual(m.style(dialog.preview_cfg,dialog.result_index)['template'],dialog.rows[i][0]['name'])
            return 1
        with patch.object(Form,'exec',return_value=0):
            apps.review_wheel(w,m.public_wheel(w.cfg,w.idx))
        self.assertEqual(json.dumps(w.cfg),before)
        with patch.object(Form,'exec',choose):
            apps.review_wheel(w)
        idx=w.idx
        self.assertIn(idx,w.shown_ids())
        m.assign(w.cfg,idx,'9',['Keep','OD:copy'])
        with patch.object(apps,'confirm',return_value=True):
            apps.detach_template(w)
        self.assertNotIn(idx,w.shown_ids())
        self.assertEqual(m.slot(w.cfg,idx,'9'),['Keep','OD:copy'])

    def test_dynamic_prompt_editor_is_opt_in(self):
        w=self.w
        def create(dialog):
            name,body=dialog.findChildren(QLineEdit)
            name.setText('Test')
            body.setText('Explain ')
            modes,variables=dialog.findChildren(Combo)
            self.assertEqual(modes.currentData(),'literal')
            variables.setCurrentIndex(variables.findData('selection'))
            next(b for b in dialog.findChildren(QPushButton) if b.text().strip()=='插入变量').click()
            self.assertEqual(body.text(),'Explain {selection}')
            self.assertEqual(modes.currentData(),'dynamic')
            dialog.validate()
            return 1
        with patch.object(Form,'exec',create):
            code=library.new_action(w,'prompt')
        self.assertEqual(w.cfg['dynamic_prompts'],[code[4:]])
        pf.validate(json.loads(json.dumps(w.cfg)))
        with patch.object(library,'confirm',return_value=True):
            library.remove(w,code)
        self.assertEqual(w.cfg['dynamic_prompts'],[])
        self.assertNotIn(code[4:],w.cfg['prompts'])

    def test_combo_popup_transparency_and_selection(self):
        for n in (5,30):
            picker=Combo([(i,str(i)) for i in range(n)],0)
            popup=picker.view().window()
            self.assertIsNot(popup,picker)
            self.assertTrue(popup.testAttribute(Qt.WA_TranslucentBackground))
            self.assertTrue(popup.windowFlags() & Qt.FramelessWindowHint)
            picker.setAttribute(Qt.WA_DontShowOnScreen)
            popup.setAttribute(Qt.WA_DontShowOnScreen)
            picker.show()
            picker.showPopup()
            self.app.processEvents()
            image=popup.grab().toImage()
            self.assertEqual(image.pixelColor(0,0).alpha(),0)
            self.assertEqual(image.pixelColor(image.width()//2,image.height()//2).alpha(),255)
            picker.hidePopup()
            picker.close()
            picker.deleteLater()

    def test_gallery_preserves_search_during_refresh(self):
        import studio_gallery as sg
        w=self.w
        d=sg.Gallery(w)
        d.setAttribute(Qt.WA_DontShowOnScreen)
        d.show()
        self.addCleanup(d.reject)
        entry=dict(name='Excel',group='Office',version=1,doc=m.template_doc('办公编辑'))
        with patch.object(w,'background') as bg:
            d.load_online()
            d.filter.setCurrentIndex(d.filter.findData('Office'))
            d.query.setText('excel')
            self.assertFalse(d.ok.isEnabled())
            bg.call_args.args[1]([entry])
        self.assertEqual(d.query.text(),'excel')
        self.assertEqual(d.filter.currentData(),'Office')
        self.assertIn('Excel',d.ok.text())
        self.assertEqual(m.style(d.preview_cfg,d.result_index)['gallery']['name'],'Excel')
        self.assertFalse(w.dirty)

    def test_gallery_filters_and_network_failure(self):
        import studio_gallery as sg
        w=self.w
        d=sg.Gallery(w)
        d.setAttribute(Qt.WA_DontShowOnScreen)
        d.show()
        self.addCleanup(d.reject)
        d.query.setText('跨平台')
        self.assertEqual(d.listing.count(),2)
        d.query.clear()
        d.filter.setCurrentIndex(d.filter.findData('已安装'))
        self.assertFalse(d.ok.isEnabled())
        d.filter.setCurrentIndex(0)
        with patch.object(w,'background',side_effect=lambda fetch,done:done(fetch())),patch.object(
                sg.gallery,'online',side_effect=FileNotFoundError("private path")):
            d.load_online()
            self.assertEqual(d.listing.count(),14)
            self.assertTrue(d.refresh.isEnabled())
            self.assertIn("HTTPS",d.info.text())
            self.assertNotIn("private path",d.info.text())
        self.assertFalse(w.dirty)

    def test_drop_one_local_wheel(self):
        from PySide6.QtCore import QMimeData,QUrl,QPointF
        from PySide6.QtGui import QDropEvent
        from tempfile import TemporaryDirectory
        import studio_apps as apps
        w=self.w
        mime=QMimeData()
        for urls in (['https://example.org/x.json'],['file:///C:/data.txt'],
                     ['file:///C:/a.json','file:///C:/b.json'],['file://server/share/a.json']):
            mime.setUrls([QUrl(s) for s in urls])
            self.assertIsNone(apps.dropped_wheel(mime))
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'示例.json'
            m.export_doc(path,m.template_doc('跨平台编辑'))
            mime.setUrls([QUrl.fromLocalFile(str(path))])
            event=QDropEvent(QPointF(44,65),Qt.CopyAction,mime,Qt.LeftButton,Qt.NoModifier)
            with patch.object(Form,'exec',return_value=0):w.dropEvent(event)
            self.assertFalse(w.dirty)
            with patch.object(Form,'exec',return_value=1):w.dropEvent(event)
            self.assertTrue(event.isAccepted())
            self.assertTrue(w.dirty)
            self.assertEqual(m.title(w.cfg,w.idx),'跨平台编辑')
            w.undo()
            self.assertFalse(w.dirty)

    def test_default_and_two_switches(self):
        w=self.w
        self.assertEqual((w.idx,w.direct,w.layout_open),(0,False,False))
        with self.assertRaises(StopIteration):self.button('键盘布局')
        w.change(lambda:w.cfg['theme'].update(color='#102030'))
        w.master('keyboard_enabled',True)
        self.button('键盘布局').click()
        self.assertTrue(w.layout_open)
        w.master('keyboard_enabled',False)
        self.assertFalse(w.layout_open)
        self.assertTrue(w.dirty)
        self.assertEqual(w.draft.base['theme']['color'],'自动')
        w.master('mouse_enabled',False)
        self.assertTrue(w.save())
        self.assertFalse(w.dirty)
        self.assertFalse(w.draft.base['mouse_enabled'])
        self.assertEqual(w.draft.base['theme']['color'],'#102030')
    def test_all_pages_english_and_chinese(self):
        w=self.w
        for lang,theme in [('en','light'),('zh','dark')]:
            w.cfg.update(language=lang,palette=theme)
            w.resize(1000,650)
            for route in [*(p for p in studio.PAGES if p!='settings'),*studio.TABS]:
                with self.subTest(lang=lang,route=route):
                    if route in studio.TABS:w.go('settings',route)
                    else:w.go(route)
                    self.app.processEvents()
                    self.assertEqual(w.width(),1000)
                    self.assertFalse(w.grab().isNull())
                    if lang!='en':continue
                    for obj in w.centralWidget().findChildren(QWidget):
                        if not obj.isVisible():continue
                        vals=[obj.toolTip(),obj.accessibleName()]
                        if isinstance(obj,(QLabel,QPushButton,QLineEdit)):vals.append(obj.text())
                        if isinstance(obj,QLineEdit):vals.append(obj.placeholderText())
                        if isinstance(obj,Combo):vals.extend(obj.itemText(i) for i in range(obj.count()))
                        if isinstance(obj,Choice):vals.append(obj.title)
                        for value in vals:self.assertNotRegex(value,r'[\u4e00-\u9fff]')
    def test_icon_masks(self):
        for slug in ('command','x','file','record','next','down','launch'):
            self.assertFalse(from_png(png_icon(slug)).isNull())
    def test_hit_all_sizes_and_extra_slices(self):
        w=self.w
        w.master('keyboard_enabled',True)
        for count in m.COUNTS:
            w.change(lambda count=count:m.style(w.cfg,w.idx,True).update(count=count))
            self.app.processEvents()
            center,r=w.canvas.geometry_info()
            self.assertEqual(w.canvas.hit(center),'5')
            for i,key in enumerate(m.wheel_keys(w.cfg,w.idx)):
                pos=point(center,i*360/count,r*.65)
                self.assertEqual(w.canvas.hit(pos),key)
        w.layout_open=w.direct=True
        w.rebuild()
        w.canvas.picked.emit('a')
        self.assertFalse(w.direct)
        self.assertEqual(w.key,'a')
        design.assign(w,'a','OD:copy')
        self.assertEqual(m.slot(w.cfg,w.idx,'a')[1],'OD:copy')
        w.canvas.swapped.emit('a','8')
        self.assertEqual(m.slot(w.cfg,w.idx,'8')[1],'OD:copy')
        w.undo()
        self.assertEqual(m.slot(w.cfg,w.idx,'a')[1],'OD:copy')
    def test_menu_target_and_search(self):
        w=self.w
        w.quick()
        w.popup.filter('浏览器')
        self.assertGreater(w.popup.list.count(),0)
        w.popup.close()
        w.select_app('chrome')
        self.assertEqual(w.idx,2)
        w.select_ring(1)
        w.select_app('codex')
        w.select_app('chrome')
        self.assertEqual(w.idx,1)
    def test_bad_import_then_rename(self):
        w=self.w
        self.assertFalse(w.change(lambda:m.import_wheel(w.cfg,w.app,{}),False))
        self.assertFalse(w.dirty)
        edit=next(f for f in w.inspector.findChildren(QLineEdit) if f.placeholderText()=='动作名称')
        edit.setText('Test')
        edit.textEdited.emit('Test')
        self.assertEqual(w.cfg['layers'][0]['8'][0],'Test')
        self.assertTrue(w.dirty)
        w.save()
        self.assertEqual(w.draft.base['layers'][0]['8'][0],'Test')
    def test_macro_bind_and_payload_language(self):
        w=self.w
        w.master('keyboard_enabled',True)
        w.direct=w.layout_open=True
        w.cfg['macros']['abc']=dict(name='Copy raw',steps=[dict(type='text',value='复制')])
        w.go('macros')
        self.button('分配到圆盘').click()
        self.assertEqual(w.cfg['layers'][0]['8'][1],'OM:abc')
        self.assertNotEqual(w.cfg['direct'][0]['8'][1],'OM:abc')
        words.language('en')
        labels=[]
        def read(d):
            labels.extend(obj.text() for obj in d.findChildren(QLabel))
            return 0
        with patch.object(Form,'exec',read):
            macros.review(w,w.cfg['macros']['abc'],'预览')
        self.assertIn('复制',labels)
    def test_capture_key(self):
        f=KeyField()
        QTest.keyClick(f,Qt.Key_S,Qt.ControlModifier|Qt.ShiftModifier)
        self.assertEqual(f.text(),'Ctrl+Shift+S')
        QTest.keyClick(f,Qt.Key_Tab,Qt.ControlModifier)
        self.assertEqual(f.text(),'Ctrl+Tab')
    def test_via_encoder_dirty_and_undo(self):
        w=self.w
        w.go('settings','via')
        def page():return w.centralWidget().findChild(via._Devices)
        p=page()
        p.demo();p.store();self.assertTrue(w.save())
        p=page();self.assertEqual(p.encoder.currentData(),'')
        p.encoder.setCurrentIndex(1)
        p.change_encoder('e0')
        self.assertTrue(w.dirty)
        self.assertEqual(w.cfg['via'][p.key]['selected_encoder'],'e0')
        w.undo()
        self.assertEqual(page().encoder.currentData(),'')
        w.undo(True);w.save()
        w.go('design');w.go('settings','via')
        self.assertEqual(page().encoder.currentData(),'e0')
    def test_select_all_custom_action_types(self):
        w=self.w
        w.cfg['custom_actions']['abc']=dict(name='local',type='text',value='hello')
        choices=list(library.entries(w.cfg,False,True))
        tokens={v[0] for v in choices}
        self.assertTrue({'OX:abc','OD:next_ring','OR:编辑','OW:Codex'}<=tokens)
        self.assertNotIn('OP:voice',tokens)
        self.assertNotIn('OP:LCodex',tokens)
        self.assertIn('OP:voice',[v[0] for v in library.entries(w.cfg,True,True)])
        design.assign(w,'4','OX:abc')
        self.assertEqual(list(m.references(w.cfg,'OX:abc'))[0][1:3],(0,'4'))
        library.remove(w,'OX:abc')
        self.assertIn('abc',w.cfg['custom_actions'])

    def test_recent_app_does_not_override_desktop_or_douyin(self):
        w=self.w
        with patch.object(Path,'read_text',return_value=json.dumps({'recent':['codex'],'size':[1200,800]})):
            w.ipc=Path('unused')
            try:
                w.app=m.GLOBAL
                w.load_state()
                self.assertEqual(w.app,m.GLOBAL)
                self.assertEqual(w.recent,['codex'])
            finally:w.ipc=None
    def test_menu_fits_and_keeps_right_edge(self):
        import studio_ui as ui
        from PySide6.QtCore import QRect,QPoint,QSize
        bounds=QRect(-1920,0,1920,1060)
        anchor=QRect(-810,103,40,40)
        size=QSize(198,226)
        origin=ui.menu_origin(anchor,size,bounds)
        self.assertEqual(origin,QPoint(anchor.right()-size.width()+1,149))
        for pos in (QPoint(-1919,1),QPoint(-40,1010),QPoint(-132,900)):
            r=QRect(pos,QSize(40,40))
            for location in (None,pos):
                pt=ui.menu_origin(r,size,bounds,location)
                self.assertTrue(bounds.contains(QRect(pt,size)))
        for lang in ('en','zh'):
            self.w.cfg['language']=lang
            self.w.rebuild()
            self.app.processEvents()
            def check(parent,entries):
                menu=ui.ActionMenu(parent,entries)
                menu.setAttribute(Qt.WA_DontShowOnScreen)
                menu.show()
                self.app.processEvents()
                self.assertGreaterEqual(menu.actionGeometry(menu.actions()[0]).left(),5)
                for action,(name,icon,fn) in menu.entries.items():
                    self.assertGreaterEqual(menu.width()-62,ui.QFontMetrics(ui.font(14)).horizontalAdvance(name))
                self.assertTrue(menu.windowFlags() & Qt.FramelessWindowHint)
                self.assertTrue(menu.testAttribute(Qt.WA_TranslucentBackground))
                image=menu.grab().toImage()
                for x in (0,image.width()-1):
                    for y in (0,image.height()-1):
                        self.assertEqual(image.pixelColor(x,y).alpha(),0)
                menu.close();menu.deleteLater()
            with patch.object(studio.apps,'menu_at',check):
                b=next(x for x in self.w.centralWidget().findChildren(QPushButton) if x.toolTip() in ['更多','More'])
                studio.apps.ring_menu(self.w,b)

    def test_hex_color_can_be_saved_without_pressing_enter(self):
        w=self.w
        w.go('settings','appearance')
        edit=w.centralWidget().findChild(QLineEdit,'accent_hex')
        edit.selectAll()
        QTest.keyClicks(edit,'#12CD34')
        self.assertEqual(w.cfg['theme']['color'],'#12CD34')
        self.assertTrue(w.dirty)
        self.assertTrue(w.save())
        self.assertEqual(w.draft.base['theme']['color'],'#12CD34')
        edit=w.centralWidget().findChild(QLineEdit,'accent_hex')
        edit.selectAll();QTest.keyClicks(edit,'FOO')
        self.assertFalse(w.dirty)
