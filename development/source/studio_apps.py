"""Application selector, associations, sharing and ordering of wheels."""
import copy
import ctypes
import os
from studio_ui import *
import studio_schema as model
import pad_catalog as catalog

GLOBAL=model.GLOBAL
KNOWN={GLOBAL:('全局默认','globe'),'chatgpt':('ChatGPT','message-circle'),'codex':('Codex','terminal'),
    'code':('Visual Studio Code','code-xml'),'code - insiders':('VS Code Insiders','code'),
    'chrome':('Google Chrome','globe'),'firefox':('Firefox','globe'),'msedge':('Microsoft Edge','globe'),
    'notepad':('记事本','notepad-text'),'winword':('Word','file-text'),'powerpnt':('PowerPoint','panels-top-left'),
    'excel':('Excel','grid-3x3'),'explorer':('文件资源管理器','folder'),'lightroom':('Lightroom Classic','camera'),
    'opera_gx':('Opera GX','globe'),'360se':('360 安全浏览器','globe'),'qqbrowser':('QQ 浏览器','globe')}
BROWSERS=set(k for k,v in pf.preset().items() if v[1]==2)

def collect_paths(installed=False):
    """Read executable identities. Never collect window titles or retain paths on disk."""
    paths={}
    if os.name!='nt':return paths
    import pad_win as win
    from ctypes import wintypes as w
    @ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    def visible(hwnd,param):
        if win.u.IsWindowVisible(hwnd):
            pid=w.DWORD()
            win.u.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
            path=win.image_path(pid.value)
            if path and pid.value!=os.getpid() and not path.startswith('\\\\'):
                paths[Path(path).stem.lower()]=path
        return True
    win.u.EnumWindows(visible,0)
    if installed:
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive,r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths') as base:
                    for n in range(min(1500,winreg.QueryInfoKey(base)[0])):
                        try:
                            key=winreg.EnumKey(base,n)
                            file=os.path.expandvars(winreg.QueryValue(base,key).strip('"'))
                            if file.lower().endswith('.exe') and not file.startswith('\\\\') and Path(file).is_file():
                                paths.setdefault(Path(file).stem.lower(),file)
                        except OSError:pass
            except OSError:pass
    return paths

def display(w,app):
    if app in w.cfg.get('app_labels',{}):return w.cfg['app_labels'][app]
    if app=='chatgpt' and 'openai.codex_' in w.paths.get('chatgpt','').lower():return 'Codex (ChatGPT.exe)'
    if app in KNOWN:return tr(KNOWN[app][0])
    return app.capitalize()

@lru_cache(200)
def file_icon(path):
    return QFileIconProvider().icon(QFileInfo(path))

def app_icon(w,app):
    if app in w.paths and w.paths[app]:
        obj=file_icon(w.paths[app])
        if not obj.isNull():return obj
    if app in KNOWN:return KNOWN[app][1]
    return 'globe' if app in BROWSERS else 'app-window'

def sorted_apps(w):
    apps=set(w.cfg['rules'])
    recent=[k for k in w.recent if k in apps]
    return list(dict.fromkeys([GLOBAL,*recent,*sorted(apps,key=lambda k:(k not in w.paths,display(w,k).casefold()))]))

def choose_app(w,b):
    entries=[(a,display(w,a),app_icon(w,a),a,*[model.title(w.cfg,i) for i in model.app_wheels(w.cfg,a)]) for a in sorted_apps(w)]
    w.popup=Popup(b,entries,w.select_app,w.app,'搜索应用或圆盘',
                  [('添加应用','plus',lambda:add_app(w)),('管理应用','sliders',lambda:w.go('apps'))])

def add_app(w):
    d=Form(w,'添加应用',490)
    running=collect_paths()
    w.paths.update(collect_paths(True))
    choices=sorted((app for app in w.paths if app not in w.cfg['rules']),
                   key=lambda k:(k not in running,k))
    val=field('','输入进程名，例如 chrome.exe')
    search=find_field('搜索运行中或已安装的应用')
    listing=QListWidget()
    listing.setMinimumHeight(215)
    def fill(text=''):
        listing.clear()
        for app in choices:
            name=display(w,app)
            if text.lower() not in (app+' '+name).lower():continue
            it=QListWidgetItem(icon(app_icon(w,app)),name+'   ·   '+app+'.exe')
            it.setData(Qt.UserRole,app);listing.addItem(it)
    def browse():
        file=QFileDialog.getOpenFileName(d,tr('选择程序'),'','EXE (*.exe)')[0]
        if file:
            w.paths[Path(file).stem.lower()]=file
            val.setText(Path(file).name)
    listing.itemClicked.connect(lambda item:val.setText(item.data(Qt.UserRole)+'.exe'))
    listing.itemDoubleClicked.connect(lambda item:d.accept())
    search.textEdited.connect(fill);fill()
    default=Combo([(-1,'新建独立圆盘')]+[(i,tr(model.title(w.cfg,i))) for i in range(len(w.cfg['layers']))],-1)
    add(d.body,search,listing,add(row(),(val,1),btn('浏览',browse,'folder')),lab('初始圆盘'),default,
        muted('按程序文件名匹配。选择现有圆盘会共享其中的动作。'))
    def check():
        app=pf.app_id(val.text())
        if app in w.cfg['rules'] or app==GLOBAL:raise ValueError(tr('应用已存在'))
    d.validate=check
    if not d.exec():return
    app=pf.app_id(val.text())
    def create():
        current=default.currentData()
        model.add_app(w.cfg,app,current if current>=0 else None)
        if current<0:
            i=model.add_wheel(w.cfg,app,model.new_name(w.cfg,display(w,app)),preset='常用操作')
            model.set_wheels(w.cfg,app,[i])
    if w.change(create,False):w.select_app(app)

def create_ring(w,duplicate=False):
    cfg=w.cfg
    d=Form(w,'复制圆盘' if duplicate else '新建圆盘')
    text=model.new_name(cfg,model.title(cfg,w.idx)+' '+tr('副本') if duplicate else tr('新圆盘'))
    f=field(text);f.setMaxLength(48);f.selectAll()
    preset=Combo([('','空白圆盘'),*model.TEMPLATES.keys()],'')
    add(d.body,lab('圆盘名称'),f)
    if not duplicate:add(d.body,lab('从模板开始'),preset)
    add(d.body,muted(tr('添加到')+'  '+display(w,w.app)))
    def validate():
        name=f.text().strip()
        if not name or model.new_name(cfg,name)!=name:raise ValueError(tr('请填写不重复的名称'))
    d.validate=validate
    if not d.exec():return
    def save():
        w.idx=model.add_wheel(cfg,w.app,f.text().strip(),w.idx if duplicate else None,preset.currentData(),
                               'keyboard' if w.layout_open and w.app in cfg['keyboard_rings'] else 'mouse')
        w.key='8';w.direct=False
    if w.change(save,False):w.go('design')

def wheel_preview(w,preview,draft,index,disabled=(),data=None):
    from studio_canvas import WheelCanvas
    canvas=WheelCanvas(draft,index,interactive=False,grid=False)
    canvas.setFixedSize(320,320)
    rows=col(gap=5)
    visible=model.wheel_keys(draft,index)+'5'
    local=False
    for key in visible+''.join(k for k in model.KEYS if k not in visible):
        label,token=model.slot(draft,index,key)
        if not token and key not in disabled:continue
        local |= bool(token and token not in model.SHARED)
        action='不支持，已停用' if key in disabled else catalog.describe(draft,token)
        prefix=key if key in visible else tr('隐藏')+' '+key
        entry=add(row((8,4,8,4),8,'well'),chip(prefix),
                  (lab(label,13,wrap=True),1),lab(action,12,'danger' if key in disabled else 'muted'))
        entry.setToolTip(token)
        add(rows,entry)
    listing=scroll(add(rows,1))
    listing.setMinimumHeight(245)
    status='含 Windows 专属操作' if local else '共享动作兼容 Windows 和 macOS'
    add(preview,None if data is None else lab(model.title(draft,index),16,'text',True,wrap=True,translate=False),
        add(row(),canvas,(listing,1)),add(row(),chip(status),1,muted(display(w,w.app))))
    if disabled:add(preview,muted('未知动作将清空，保留名称。请在保存前重新指定。'))
    if data and data.get('extensions'):add(preview,muted('扩展只保存在本机，默认不随圆盘导出。'))

def review_wheel(w,doc=None):
    original=copy.deepcopy(w.cfg)
    if doc is None:
        from studio_gallery import Gallery
        d=Gallery(w)
    else:
        draft,index,disabled=model.prepare_wheel(w.cfg,w.app,doc)
        d=Form(w,'导入预览',720)
        d.preview_cfg,d.result_index=draft,index
        wheel_preview(w,d.body,draft,index,disabled,doc)
        d.ok.setText(tr('导入到草稿'))
    result=d.exec()
    d.deleteLater()
    if not result:return
    def change():
        if w.cfg!=original:raise ValueError('配置已变化，请重新预览')
        w.cfg.update(d.preview_cfg)
        w.idx=d.result_index
        w.direct=w.layout_open=False
        w.key='8'
    if w.change(change,False):
        w.go('design')
        if getattr(d,'detached',False):w.toast('已从当前应用移除，圆盘仍在全部圆盘中。')
        elif original!=w.cfg:w.toast('已导入草稿，请检查动作后保存')

def open_store(w):
    try:review_wheel(w)
    except ValueError as e:w.toast(str(e),True)

def dropped_wheel(mime):
    urls=mime.urls()
    if len(urls)!=1 or not urls[0].isLocalFile() or urls[0].host():return None
    path=urls[0].toLocalFile()
    if path.lower().endswith('.json') and not path.startswith(('//',chr(92)*2)):return path

def import_ring(w,path=None):
    if not path:path=QFileDialog.getOpenFileName(w,tr('导入圆盘'),'','JSON (*.json)')[0]
    if not path:return
    try:review_wheel(w,model.read_doc(path))
    except (OSError,ValueError,RecursionError) as e:w.toast(str(e),True)

def detach_template(w):
    if not confirm(w,'移除模板','仅取消与当前应用的关联。圆盘和修改会保留在全部圆盘中。'):return
    def change():
        ids=[i for i in model.app_wheels(w.cfg,w.app) if i!=w.idx]
        model.set_wheels(w.cfg,w.app,ids)
        w.idx=ids[0]
    if w.change(change,False):w.go('design')

def share_ring(w):
    try:
        data,omitted=model.share_copy(w.cfg,w.idx)
        d=Form(w,'脱敏分享',470)
        add(d.body,muted('只保留可见的跨平台动作和配色。名称重置为 OrbitPad，使用标准标签，不含自定义图标或扩展。'))
        if omitted:add(d.body,lab(tr('已排除的位置')+'  '+', '.join(omitted),wrap=True))
        add(d.body,muted(' · '.join(tr(label) for label,token in data['slots'].values() if token)))
        if not d.exec():return
        path=QFileDialog.getSaveFileName(w,tr('脱敏分享'),'OrbitPad-share.json','JSON (*.json)')[0]
        if path:model.export_doc(path,data);w.toast('圆盘已导出')
    except (OSError,ValueError) as e:w.toast(str(e),True)

def export_ring(w):
    try:
        include=False
        if model.style(w.cfg,w.idx).get('extensions'):
            include=confirm(w,'扩展数据','扩展来自原文件，可能包含私人信息。取消可继续导出精简文件。','包含扩展')
        data=model.public_wheel(w.cfg,w.idx,include_extensions=include)
        path=QFileDialog.getSaveFileName(w,tr('导出圆盘'),'OrbitPad-wheel.json','JSON (*.json)')[0]
        if path:model.export_doc(path,data);w.toast('圆盘已导出')
    except (OSError,ValueError) as e:w.toast(str(e),True)
def choose_ring(w,b):
    ids=w.shown_ids()
    items=[(i,tr(model.title(w.cfg,i)),'circle-dot' if i==w.idx else 'disc') for i in ids]
    w.popup=Popup(b,items,w.select_ring,w.idx,'搜索当前应用的圆盘',[
        ('新建圆盘','plus',lambda:create_ring(w)),('模板商店','layers',lambda:open_store(w)),('关联与排序','layers',lambda:arrange(w,w.app)),
        ('导入圆盘','import',lambda:import_ring(w))])

def rename_ring(w):
    value=ask(w,'重命名圆盘',tr(model.title(w.cfg,w.idx)),limit=48)
    if value==tr(model.title(w.cfg,w.idx)):return
    if value is not None:w.change(lambda:model.rename(w.cfg,w.idx,value))

def ring_menu(w,b):
    items=[('模板商店',lambda:open_store(w),'layers')]
    if (any(k in model.style(w.cfg,w.idx) for k in ('template','gallery')) and w.idx in model.app_wheels(w.cfg,w.app)
            and len(model.app_wheels(w.cfg,w.app))>1 and not w.layout_open):
        items.append(('移除模板',lambda:detach_template(w),'trash'))
    menu_at(b,items+[('重命名',lambda:rename_ring(w),'pencil'),('复制圆盘',lambda:create_ring(w,True),'copy-plus'),
        ('关联与排序',lambda:arrange(w,w.app),'layers'),None,
        ('导入圆盘',lambda:import_ring(w),'import'),('导出圆盘',lambda:export_ring(w),'upload'),('脱敏分享',lambda:share_ring(w),'upload'),
        ('圆盘外观',lambda:w.go('settings','appearance'),'palette')])

def arrange(w,app):
    d=Form(w,'关联与排序',510)
    cfg=w.cfg
    mouse=model.app_wheels(cfg,app)
    kb=model.app_wheels(cfg,app,'keyboard')
    initial=app in cfg['keyboard_rings']
    split=Switch(initial)
    device=['mouse']
    body=col(gap=5)
    names=pf.names(cfg)
    tabs=col()
    add(d.body,lab(display(w,app),16,'accent',True),muted('第一项为默认圆盘。同一圆盘可以关联到多个应用。'))
    if cfg['keyboard_enabled']:add(d.body,setting('键盘单独排序',split),tabs)
    add(d.body,body)
    def render(key=None):
        if key:device[0]=key
        if not split.isChecked() or not cfg['keyboard_enabled']:device[0]='mouse'
        clear(tabs.layout())
        if split.isChecked() and cfg['keyboard_enabled']:
            add(tabs,Segment([('mouse','鼠标'),('keyboard','键盘')],device[0],render))
        clear(body.layout())
        ids=kb if device[0]=='keyboard' else mouse
        def move(i,offset):
            ids.insert(i+offset,ids.pop(i));render()
        def remove(i):ids.pop(i);render()
        for j,i in enumerate(ids):
            up=btn('',lambda j=j:move(j,-1),'arrow-up','ghost','上移',32);up.setEnabled(j>0)
            down=btn('',lambda j=j:move(j,1),'arrow-down','ghost','下移',32);down.setEnabled(j<len(ids)-1)
            unlink=btn('',lambda j=j:remove(j),'unlink','ghost','取消关联',32);unlink.setEnabled(len(ids)>1)
            label=lab(model.title(cfg,i),14,'text',wrap=True)
            add(body,add(row((10,5,8,5),6,'well'),lab(str(j+1),13,'accent'),(label,1),
                         chip('默认') if j==0 else None,up,down,unlink))
        def link(i):ids.append(i);render()
        def show(b):
            entries=[(i,tr(model.title(cfg,i)),'disc') for i in range(len(names)) if i not in ids]
            d.popup=Popup(b,entries,link,None,'搜索所有圆盘')
        more=Choice(tr('关联已有圆盘'),'plus',show)
        more.setEnabled(len(ids)<6 and len(ids)<len(names))
        add(body,more)
    split.toggled.connect(lambda checked:render('keyboard' if checked else 'mouse'))
    render()
    if not d.exec():return
    def apply():
        model.set_wheels(cfg,app,mouse)
        if split.isChecked():model.set_wheels(cfg,app,kb,'keyboard')
        else:cfg['keyboard_rings'].pop(app,None)
    w.change(apply)

def exclusion_text(w,zh,en):
    return en if w.cfg.get('language')=='en' else zh

def edit_exclusions(w):
    from PySide6.QtWidgets import QCompleter
    def t(zh,en):return exclusion_text(w,zh,en)
    d=Form(w,t('排除应用','App exclusions'),510)
    names=set(w.cfg.get('excluded_apps',()))
    val=field('','输入进程名，例如 chrome.exe')
    paths={**w.paths,**collect_paths()}
    candidates=(set(paths)|set(w.cfg['rules']))-{GLOBAL}
    complete=QCompleter([x+'.exe' for x in sorted(candidates)],val)
    complete.setCaseSensitivity(Qt.CaseInsensitive)
    complete.setFilterMode(Qt.MatchContains)
    val.setCompleter(complete)
    listing=QListWidget()
    listing.setMinimumHeight(160)
    def refresh():
        listing.clear()
        listing.addItems([name+'.exe' for name in sorted(names)])
    def browse():
        path=QFileDialog.getOpenFileName(d,tr('选择程序'),'','EXE (*.exe)')[0]
        if path:val.setText(Path(path).name)
    def append():
        if not val.text().strip():return
        result=pf.exclusions([val.text()])[0]
        if result not in names and len(names)>=256:
            raise ValueError(t('最多排除 256 个应用','You can exclude up to 256 apps.'))
        names.add(result)
        val.clear();d.error.hide();refresh()
    def insert():
        try:append()
        except ValueError as e:
            d.error.setText(tr(str(e)));d.error.show()
    def remove():
        for item in listing.selectedItems():names.discard(item.text()[:-4])
        refresh()
    refresh()
    delete=btn('移除',remove,'trash-2')
    listing.itemSelectionChanged.connect(lambda:delete.setEnabled(bool(listing.selectedItems())))
    delete.setEnabled(False)
    add(d.body,muted(t('按前台进程名暂停圆盘和宏，保留鼠标原操作及已映射的数字输入。保存并应用后生效。',
                       'Pause wheels and macros by foreground process. Mouse input and remapped digits stay available. Save & apply to activate.')),
        add(row(),(val,1),btn('浏览',browse,'folder'),btn(t('添加','Add'),insert,'plus')),
        listing,add(row(),1,delete))
    d.validate=append
    if d.exec() and names!=set(w.cfg.get('excluded_apps',())):
        w.change(lambda:w.cfg.update(excluded_apps=sorted(names)))

def applications(w):
    def select(tab):
        w.app_tab=tab
        w.rebuild(navigation=True)
    tabs=Segment([('list','应用列表','panels-top-left'),('context','窗口与网站','globe')],w.app_tab,select)
    tabs.setFixedWidth(365)
    if w.app_tab=='context':
        from studio_context import panel
        return panel(w,tabs)
    cfg=w.cfg
    body=col(gap=14)
    def follow(v):w.change(lambda:cfg.update(global_follow=v))
    add(body,add(row(),tabs,1,lab('跟随前台应用',14,'text',True),Switch(cfg['global_follow'],follow)),
        muted('桌面和未分配的应用使用全局默认圆盘。关闭后，所有应用都使用全局默认。'))
    search=find_field('搜索应用、进程或圆盘')
    paused=set(cfg.get('excluded_apps',()))
    title=exclusion_text(w,'排除应用','Exclusions')+f' ({len(paused)})'
    add(body,add(row(gap=10),(search,1),btn(title,lambda:edit_exclusions(w)),
                 btn('全部圆盘',lambda:all_rings(w),'layers'),
                 btn('添加应用',lambda:add_app(w),'plus','primary')))
    records=col(gap=6)
    rows=[]
    for app in sorted_apps(w):
        ids=model.app_wheels(cfg,app)
        names=[tr(model.title(cfg,i)) for i in ids]
        main=display(w,app)
        def edit(a=app):w.select_app(a)
        def menu(b,a=app):
            def rename():
                label=ask(w,'显示名称',display(w,a),limit=36)
                if label:w.change(lambda:cfg['app_labels'].update({a:label}))
            def unlink():
                if confirm(w,'移除应用','仅移除应用关联，圆盘和动作会保留。','移除'):
                    w.change(lambda:model.remove_app(cfg,a))
            options=[('编辑圆盘',lambda:w.select_app(a),'pencil'),('关联与排序',lambda:arrange(w,a),'layers')]
            if a!=GLOBAL:
                options.extend([('显示名称',rename,'edit'),('移除应用',unlink,'unlink')])
            menu_at(b,options)
        more=btn('',symbol='ellipsis',kind='ghost',tip='更多')
        more.clicked.connect(lambda _,a=app,b=more,fn=menu:fn(b,a))
        mode=None
        if cfg['keyboard_enabled'] and app!=GLOBAL and cfg['follow']:
            def set_mode(value,a=app):w.change(lambda:pf.set_mode(cfg,a,value))
            mode=Combo([(False,'数字'),(True,'独立宏')],cfg['rules'][app][0],set_mode,105)
            mode.setToolTip(tr('键盘模式'))
        if app in paused:
            main+=exclusion_text(w,' · 已暂停',' · Paused')
            if mode:mode.setEnabled(False)
        ident=section(main,app+'.exe' if app!=GLOBAL else tr('其他应用'))
        ident.setMinimumWidth(155)
        note=lab('   /   '.join(names),13,'muted',wrap=True)
        note.setMaximumHeight(58);note.setToolTip(' · '.join(names))
        bodyrow=add(row((13,9,10,9),13,'card'),IconBox(app_icon(w,app),37),(ident,3),(note,5),mode,
                    btn('',edit,'arrow-up-right','ghost','编辑圆盘'),more)
        add(records,bodyrow)
        rows.append((' '.join([app,main,*names]).casefold(),bodyrow))
    def show(text):
        for data,r in rows:r.setVisible(text.strip().casefold() in data)
    search.textChanged.connect(show)
    add(body,scroll(records))
    return body

def all_rings(w):
    d=Form(w,'全部圆盘',535)
    cfg=w.cfg
    listing=col(gap=6)
    def refresh():
        clear(listing.layout())
        for i in range(len(cfg['layers'])):
            apps=model.users(cfg,i)
            def attach(i=i):
                d.accept()
                ids=model.app_wheels(cfg,w.app)
                if i in ids:w.select_ring(i)
                elif w.change(lambda:model.set_wheels(cfg,w.app,ids+[i]),False):w.select_ring(i)
            def remove(i=i):
                if confirm(d,'删除圆盘',tr('此操作将移除圆盘')+'  '+model.title(cfg,i),'删除'):
                    if w.change(lambda:model.remove_wheel(cfg,i),False):refresh()
            locked=i<6 or any(r['title']==pf.names(cfg)[i] for p in cfg['packs'] for r in p['profiles'])
            name=section(model.title(cfg,i),tr('关联应用')+' · '+str(len(apps)))
            add(listing,add(row((10,7,8,7),8,'well'),IconBox('disc',33),(name,1),
                btn('打开' if i in model.app_wheels(cfg,w.app) else '关联',attach,kind='small'),
                None if apps or locked else btn('',remove,'trash','ghost','删除',32)))
    refresh()
    add(d.body,muted(tr('当前应用')+' · '+display(w,w.app)),scroll(listing))
    d.resize(535,580);d.footer.hide()
    d.exec()
    if w.page=='apps':w.rebuild()
