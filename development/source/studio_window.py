"""OrbitPad's wheel-first desktop editor, isolated from the input host."""
from __future__ import annotations
import copy
import sys
import time
import json
import queue
import threading
import traceback
from pathlib import Path
from studio_ui import *
import studio_schema as model
import studio_session as session
import studio_words
import studio_apps as apps
import pad_catalog as cat

PAGES={'design':('圆盘设计','disc'),'apps':('应用管理','panels-top-left'),
       'actions':('动作库','shapes'),'macros':('自定义宏','zap'),'plugins':('插件商店','puzzle'),
       'settings':('设置','settings'),'about':('关于与更新','info')}
TABS={'global':('全局设置','sliders'),'appearance':('圆盘外观','palette'),
      'mouse':('鼠标设置','mouse'),'keyboard':('键盘设置','keyboard'),
      'wheel':('滚轮设置','rotate-cw'),'via':('VIA 设备','usb')}
ICON=Path(__file__).with_name('kine.ico')
ERRORS=(ValueError,TypeError,AttributeError,KeyError,IndexError,OSError,OverflowError,RecursionError)

class Studio(QMainWindow):
    def __init__(self,cfg=None,*,ipc=None,foreground='',scan=True):
        super().__init__()
        self.draft=session.Draft(session.load() if cfg is None else cfg,write=cfg is None)
        self.ipc=ipc
        self.trial_paint=False
        self.page='design';self.tab='global'
        self.app_tab='list'
        self.setWindowIcon(QIcon(str(ICON)))
        self.setWindowTitle('OrbitPad')
        self.recent=[];self.saved_state={}
        self.paths=apps.collect_paths(True) if scan else {}
        self.app=foreground if foreground in self.cfg['rules'] else model.GLOBAL
        self.load_state()
        self.active={}
        self.idx=model.app_wheels(self.cfg,self.app)[0]
        self.key='8';self.direct=False;self.layout_open=False
        self.category='全部';self.filter_text=''
        self.clipboard=None
        self.macro=None
        self.macro_step=0
        self.via_busy=False
        self.net_busy=False
        self.store_remote=[]
        self.gallery_remote=[]
        self.setAcceptDrops(True)
        self.update_info=None
        self.progress=''
        self.runner=None
        self.guard=False
        self.guide=None
        self.notes=queue.Queue()
        self.last_position=None
        self._current_theme=None
        self.first=True
        self.notice=QLabel(self)
        self.notice.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.notice.setTextFormat(Qt.PlainText);self.notice.setWordWrap(True);self.notice.hide()
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.notice.hide)
        screen=self.screen().availableGeometry()
        self.setMinimumSize(min(1000,screen.width()-26),min(650,screen.height()-64))
        size=self.saved_state.get('size',[1230,805])
        self.resize(min(size[0],screen.width()-55),min(size[1],screen.height()-75))
        self.move(screen.center()-self.rect().center())
        self.init_keys()
        self.rebuild()
        self.check=QTimer(self);self.check.timeout.connect(self.poll);self.check.start(90)
        QApplication.instance().styleHints().colorSchemeChanged.connect(self.system_theme)
    @property
    def cfg(self):return self.draft.cfg
    @property
    def dirty(self):return self.cfg!=self.draft.base
    def load_state(self):
        if self.ipc is None:return
        try:
            data=json.loads((pf.ROOT/'data'/'studio-window.json').read_text('utf8'))
            if isinstance(data.get('recent'),list):
                self.recent=[k for k in data['recent'][:6] if isinstance(k,str) and k in self.cfg['rules']]
            a,b=data.get('size',[])
            if type(a) is type(b) is int:self.saved_state['size']=[a,b]
        except (OSError,ValueError,TypeError,AttributeError):pass
    def init_keys(self):
        for seq,fn in [('Ctrl+S',self.save),('Ctrl+K',self.quick),
                       ('Ctrl+Z',self.undo),('Ctrl+Y',lambda:self.undo(True)),
                       ('Ctrl+Shift+Z',lambda:self.undo(True)),('Ctrl+,',lambda:self.go('settings'))]:
            q=QShortcut(QKeySequence(seq),self);q.activated.connect(fn)
    def system_theme(self,*_):
        if self.cfg['palette']=='system' and not self.via_busy:
            self._current_theme=None
            QTimer.singleShot(0,self,self.rebuild)
    def shown_ids(self):
        ids=model.app_wheels(self.cfg,self.app,'keyboard' if self.layout_open else 'mouse')
        if not self.layout_open and self.app in ('chrome','msedge'):
            for rule in self.cfg.get('context_rules',()):
                if rule['mode'] in ('host','domain') and rule['app'] in ('',self.app):
                    i=pf.names(self.cfg).index(rule['ring'])
                    if i not in ids:ids.append(i)
        return ids
    def normalize(self):
        if self.app not in self.cfg['rules']:self.app=model.GLOBAL
        if not self.cfg['keyboard_enabled']:self.layout_open=self.direct=False
        if self.idx not in self.shown_ids():self.idx=self.shown_ids()[0]
        if self.direct and self.key not in pf.DIGITS:self.key='8'
        if not self.layout_open and self.key not in model.wheel_keys(self.cfg,self.idx)+'5':self.key='8'
        if self.macro not in self.cfg['macros']:self.macro=next(iter(self.cfg['macros']),None)
        if self.macro:self.macro_step=min(max(self.macro_step,0),len(self.cfg['macros'][self.macro]['steps'])-1)
        else:self.macro_step=0
    def go(self,page,tab=None):
        if self.via_busy:self.toast('设备操作进行中，请稍候');return
        if page!=self.page:
            self.filter_text=''
            self.category='全部'
            if page=='apps':self.app_tab='list'
        self.page=page
        if tab:self.tab=tab
        self.rebuild(navigation=True)
    def select_app(self,app):
        self.active[self.app]=(self.idx,self.key)
        self.app=app;self.direct=self.layout_open=False
        self.idx,self.key=self.active.get(app,(model.app_wheels(self.cfg,app)[0],'8'))
        if app!=model.GLOBAL:self.recent=list(dict.fromkeys([app]+self.recent))[:6]
        self.go('design')
    def select_ring(self,i):
        self.idx=i;self.key='8'
        if self.layout_open and i not in self.shown_ids():self.layout_open=self.direct=False
        if self.page!='design':self.direct=self.layout_open=False
        self.go('design')
    def set_slot(self,key):
        self.key=key
        if self.page=='design':
            self.canvas.key=key;self.canvas.update()
            import studio_design as design
            design.rebuild_inspector(self)
    def change(self,call,refresh=True):
        before=copy.deepcopy(self.cfg)
        pos=(self.app,self.idx,self.key,self.macro,self.macro_step)
        try:
            call()
            pf.validate(self.cfg)
        except ERRORS as e:
            self.draft.cfg=before
            self.app,self.idx,self.key,self.macro,self.macro_step=pos
            self.toast(str(e),True)
            self.rebuild()
            return False
        self.draft.record(before)
        if refresh:self.rebuild()
        else:self.status()
        return True
    def undo(self,redo=False):
        if self.via_busy:return
        focused=self.focusWidget()
        if isinstance(focused,(QLineEdit,QPlainTextEdit)) and not focused.isReadOnly():
            if redo:focused.redo()
            else:focused.undo()
        elif self.draft.step(redo):self.rebuild()
    def discard(self):
        if self.via_busy:return
        if self.dirty and not confirm(self,'放弃修改','将恢复到上次保存的版本。设备总开关保持当前状态。','放弃修改'):return
        self.draft.discard();self.rebuild()
    def master(self,key,value):
        if self.via_busy:self.toast('设备操作进行中，请稍候');self.status();return
        try:
            self.draft.master(key,value)
            self.signal('reload')
            self.toast(tr('鼠标' if key=='mouse_enabled' else '键盘')+' · '+tr('已启用' if value else '已关闭'))
        except ERRORS as e:self.toast(str(e),True)
        self.rebuild()
    def save(self):
        if self.via_busy:self.toast('设备操作进行中，请稍候');return False
        if not self.dirty:return True
        try:
            self.draft.apply()
            self.signal('reload')
        except ERRORS as e:self.toast(str(e),True);return False
        self.rebuild()
        self.toast('配置已保存并应用' if self.draft.write else '预览已更新')
        return True
    def signal(self,name):
        if self.ipc is not None:(self.ipc/name).touch()
    def signal_routes(self):self.signal('routes')
    def poll(self):
        while not self.notes.empty():
            callback,ok,result=self.notes.get()
            self.net_busy=False
            if ok:callback(result)
            else:
                self.progress=''
                self.toast(str(result),True)
                if not self.via_busy:self.rebuild()
        if self.ipc is None:return
        if self.guide is not None:
            path=self.ipc/'key'
            if path.is_file():
                try:k=path.read_text('ascii');path.unlink(missing_ok=True)
                except (OSError,UnicodeError):return
                if (self.guide.step==2 and self.guide.isVisible() and
                        len(k)==1 and k in pf.DIGITS):
                    self.guide.wheel.choose(k)
            return
        if self.guard:return
        if (self.ipc/'focus').exists():
            (self.ipc/'focus').unlink(missing_ok=True)
            if self.isMinimized():self.showNormal()
            self.raise_();self.activateWindow()
        if (self.ipc/'close').exists():
            (self.ipc/'close').unlink(missing_ok=True)
            self.close()
        p=self.ipc/'key'
        if p.exists():
            try:k=p.read_text('ascii');p.unlink(missing_ok=True)
            except OSError:return
            if len(k)==1 and k in pf.DIGITS and self.page=='design' and self.layout_open and not QApplication.activeModalWidget():
                self.set_slot(k)
    def background(self,worker,callback):
        if self.net_busy:self.toast('正在处理，请稍候');return
        self.net_busy=True
        def work():
            try:self.notes.put((callback,True,worker()))
            except Exception as e:self.notes.put((callback,False,str(e)))
        threading.Thread(target=work,daemon=True).start()
    def toast(self,text,error=False):
        self.notice.setStyleSheet(f'background:{C["raised"]};border:1px solid {C["line"]};color:{C["danger"] if error else C["accent"]};border-radius:10px;padding:11px 18px;font-size:14px;')
        self.notice.setText(tr(text)[:350]);self.notice.setMaximumWidth(min(620,self.width()-40))
        self.notice.adjustSize()
        self.notice.move((self.width()-self.notice.width())//2,self.height()-self.notice.height()-22)
        self.notice.show();self.notice.raise_();self.timer.start(5700 if error else 2300)

    def quick(self):
        entries=[]
        for k,(name,sym) in PAGES.items():entries.append((('page',k),tr(name),sym,name))
        for k,(name,sym) in TABS.items():entries.append((('tab',k),tr('设置')+'   /   '+tr(name),sym,name))
        for a in apps.sorted_apps(self):
            entries.append((('app',a),apps.display(self,a),apps.app_icon(self,a),a))
            for i in model.app_wheels(self.cfg,a):
                entries.append((('ring',a,i),apps.display(self,a)+'   /   '+tr(model.title(self.cfg,i)),'disc'))
        for token,label in cat.tokens(self.cfg).items():
            if token.startswith(('OR:','OW:')):continue
            entries.append((('action',token),tr('动作库')+'   /   '+tr(label),cat.icon_for(label,token),label,cat.describe(self.cfg,token)))
        def chose(data):
            action,item=data[:2]
            if action=='page':self.go(item)
            elif action=='tab':self.go('settings',item)
            elif action=='app':self.select_app(item)
            elif action=='ring':self.select_app(item);self.select_ring(data[2])
            elif action=='action':
                self.go('actions')
                self.filter_text=tr(cat.tokens(self.cfg)[item])
                self.rebuild()
        self.popup=Popup(self.search,entries,chose,placeholder='搜索应用、圆盘、动作或设置',width=430)
    def welcome(self, fresh=False):
        if self.guard or self.via_busy or self.net_busy or self.runner or self.dirty:
            self.toast('请先保存或放弃草稿，并等待当前操作结束。' if self.cfg['language']=='zh'
                       else 'Save or discard your draft and finish any running operation first.')
            return
        from studio_welcome import Welcome
        self.guard=True
        try:
            if self.ipc is not None:
                self.signal('practice')
                (self.ipc/'key').unlink(missing_ok=True)
            guide=self.guide=Welcome(self,fresh)
            if guide.exec():
                self.rebuild()
                try:self.signal('reload')
                except OSError as e:self.toast(str(e),True)
        except OSError as exc:self.toast(str(exc),True)
        finally:
            if self.guide is not None:self.guide.deleteLater()
            self.guide=None
            self.guard=False
            if self.ipc is not None:
                try:
                    (self.ipc/'practice').unlink(missing_ok=True)
                    (self.ipc/'key').unlink(missing_ok=True)
                except OSError as exc:self.toast(str(exc),True)
    def sidebar(self):
        self.switches={}
        nav=col((14,16,14,16),5,'side')
        nav.setFixedWidth(198 if self.cfg['language']=='en' else 182)
        brand=add(row((10,0,0,18),9),IconBox(QIcon(str(ICON)),31,bg='',glyph=31),lab('OrbitPad',21,'text',True),1)
        add(nav,brand)
        for k,(name,symbol) in PAGES.items():
            if k=='settings':add(nav,add(col((8,11,8,11)),line()))
            item=btn('   '+tr(name),lambda k=k:self.go(k),symbol,'nav',height=43)
            item.setCheckable(True);item.setChecked(k==self.page)
            if k==self.page:item.setIcon(icon(symbol,'accent'))
            add(nav,item)
        add(nav,1,btn('   '+('新手引导' if self.cfg['language']=='zh' else 'Quick start'),
                      self.welcome,'disc','nav',height=36),line())
        for mode,label,symbol in [('mouse_enabled','鼠标','mouse'),('keyboard_enabled','键盘','keyboard')]:
            sw=Switch(self.cfg[mode],lambda checked,k=mode:self.master(k,checked))
            sw.setAccessibleName(tr(label));sw.setToolTip(tr('立即生效，不会保存其他草稿'))
            self.switches[mode]=sw
            add(nav,add(row((7,9,7,1),9),IconBox(symbol,20,'muted','',17),lab(label,13,'muted'),1,sw))
        return nav
    def header(self):
        self.search=btn('  '+tr('搜索')+'      Ctrl K',self.quick,'search','field',height=36)
        self.search.setStyleSheet(f'color:{C["muted"]};font-size:13px;')
        self.back=btn('',self.undo,'undo','ghost','撤销 · Ctrl+Z')
        self.forward=btn('',lambda:self.undo(True),'redo','ghost','重做 · Ctrl+Y')
        self.save_btn=btn('保存并应用',self.save,'check','primary',height=37)
        self.save_btn.setToolTip('Ctrl + S')
        self.reset_btn=btn('放弃修改',self.discard,kind='ghost')
        self.dirty_dot=lab('●',12,'accent')
        self.dirty_dot.setToolTip(tr('有未保存的修改'))
        split=add(col((2,7,2,7)),line(False));split.setFixedWidth(5)
        p=add(row(gap=6),lab(PAGES[self.page][0],23,'text',True),self.dirty_dot,1,self.search,
              self.back,self.forward,split,self.reset_btn,self.save_btn)
        return p
    def status(self):
        self.save_btn.setEnabled(self.dirty and not self.via_busy)
        self.save_btn.setIcon(icon('check','ink' if self.dirty else 'muted'))
        self.reset_btn.setVisible(self.dirty)
        self.dirty_dot.setVisible(self.dirty)
        self.back.setEnabled(bool(self.draft.undo));self.forward.setEnabled(bool(self.draft.redo))
        for name,sw in self.switches.items():
            sw.blockSignals(True);sw.setChecked(self.cfg[name]);sw.blockSignals(False)
        self.setWindowTitle(('• ' if self.dirty else '')+'OrbitPad  ·  '+tr('控制中心'))
    def build_page(self):
        if self.page=='design':
            import studio_design
            return studio_design.design(self)
        if self.page=='apps':return apps.applications(self)
        if self.page=='actions':
            import studio_library
            return studio_library.library(self)
        if self.page=='macros':
            import studio_macros
            return studio_macros.macros(self)
        import studio_settings
        if self.page=='settings':return studio_settings.settings(self)
        if self.page=='plugins':return studio_settings.plugins(self)
        return studio_settings.about(self)
    def rebuild(self,navigation=False):
        self.normalize()
        studio_words.language(self.cfg['language'])
        if self._current_theme!=self.cfg['palette']:
            self._current_theme=self.cfg['palette'];set_theme(QApplication.instance(),self._current_theme)
        old=self.centralWidget()
        offsets=[]
        if old and not navigation:
            offsets=[area.verticalScrollBar().value() for area in old.findChildren(QScrollArea)]
        side=self.sidebar()
        header=self.header()
        body=self.build_page()
        main=add(col((23,19,23,20),17,'page'),header,line(),(body,1))
        parent=add(row(gap=0),side,(main,1))
        if old:
            self.takeCentralWidget()
            old.hide();old.deleteLater()
        self.setCentralWidget(parent)
        self.status()
        if self.ipc is not None:
            try:
                if self.page=='design' and self.layout_open:(self.ipc/'layout').touch()
                else:(self.ipc/'layout').unlink(missing_ok=True)
            except OSError:pass
        if self.notice.isVisible():self.notice.raise_()
        if offsets:
            def restore():
                if self.centralWidget()!=parent:return
                for area,offset in zip(parent.findChildren(QScrollArea),offsets):
                    area.verticalScrollBar().setValue(offset)
            QTimer.singleShot(0,parent,restore)
        if navigation and model.motion_enabled(self.cfg) and self.isVisible():
            effect=QGraphicsOpacityEffect(body)
            body.setGraphicsEffect(effect)
            anim=QPropertyAnimation(effect,b'opacity',effect);anim.setDuration(140)
            anim.setStartValue(.63);anim.setEndValue(1.)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.finished.connect(lambda:body.setGraphicsEffect(None))
            anim.start()
        self.first=False
    def paintEvent(self,event):
        super().paintEvent(event)
        if self.trial_paint and self.isVisible():
            self.trial_paint=False
            # A constructed window is insufficient. Let the first paint and
            # its child widgets complete before notifying the host.
            QTimer.singleShot(0,self,lambda:self.signal('shown'))
    def dragEnterEvent(self,event):
        if not self.via_busy and apps.dropped_wheel(event.mimeData()):
            event.setDropAction(Qt.CopyAction)
            event.accept()

    def dropEvent(self,event):
        path=apps.dropped_wheel(event.mimeData())
        if not path or self.via_busy:return
        event.setDropAction(Qt.CopyAction)
        event.accept()
        apps.import_ring(self,path)

    def closeEvent(self,event):
        if self.via_busy or self.guard:
            self.signal('keep')
            self.toast('设备操作进行中，请稍候');event.ignore();return
        if self.dirty:
            self.guard=True
            d=Form(self,'保存修改？')
            add(d.body,muted('还有未保存的修改。关闭后将丢失本次草稿。'))
            d.ok.setText(tr('保存并关闭').replace('&','&&'))
            d.footer.layout().insertWidget(0,btn('不保存',lambda:d.done(2),kind='danger'))
            response=d.exec()
            self.guard=False
            if not response or (response==1 and not self.save()):
                self.signal('keep');event.ignore();return
        if self.ipc is not None:
            try:
                state=dict(size=[self.width(),self.height()],recent=list(dict.fromkeys([self.app]+self.recent))[:6])
                (pf.ROOT/'data'/'studio-window.json').write_text(json.dumps(state),'utf8')
            except OSError:pass
        if self.runner:self.runner.cancel()
        self.check.stop()
        event.accept()

def main():
    import ctypes
    if os.name=='nt':ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('OrbitPad.Desktop')
    app=QApplication([sys.argv[0]])
    app.setStyle('Fusion')
    app.setApplicationName('OrbitPad')
    i=sys.argv.index('--studio')
    path=Path(sys.argv[i+1]).resolve()
    if not path.is_dir() or path.parent!=(pf.ROOT/'data').resolve() or not path.name.startswith('editor-'):return 1
    if len(sys.argv)<i+3:return 1
    testing='--trial-editor' in sys.argv
    def error(exc_type,err,tb):
        try:
            with (pf.ROOT/'data'/'editor-errors.log').open('a',encoding='utf-8') as log:
                traceback.print_exception(exc_type,err,tb,file=log)
        except OSError:pass
        if testing:
            app.exit(1)
        elif app.activeWindow():QMessageBox.warning(app.activeWindow(),'OrbitPad',tr(str(err)))
    sys.excepthook=error
    editor=Studio(ipc=path,foreground=sys.argv[i+2])
    if testing:
        editor.setEnabled(False)
        editor.trial_paint=True
    temp=path/'ready.tmp'
    temp.write_text(str(os.getpid()),'ascii')
    temp.replace(path/'ready')
    deadline=time.monotonic()+3
    def activate():
        nonlocal testing
        if testing:
            import pad_updates
            try:live=(path.parent/'active-version').read_text('ascii').strip()
            except FileNotFoundError:live=None
            if live!=pad_updates.VERSION:
                if not path.is_dir() or time.monotonic()>deadline+30:
                    app.exit(1)
                    return
                QTimer.singleShot(60,activate)
                return
            testing=False
            editor.setEnabled(True)
        if editor.draft.stamp is None:
            QTimer.singleShot(0,lambda:editor.welcome(fresh=True))
    def show_when_attached():
        if not (path/'attached').exists() and time.monotonic()<deadline:
            QTimer.singleShot(30,show_when_attached)
            return
        editor.show()
        editor.raise_();editor.activateWindow()
        QTimer.singleShot(0,activate)
    show_when_attached()
    return app.exec()
