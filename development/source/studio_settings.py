"""Inline settings, data-only plug-ins, release checks and configuration backups."""
from pathlib import Path
import os
import sys
import shutil
import copy
from studio_ui import *
import studio_apps as apps
import studio_schema as model
import studio_session as session
import pad_store
import pad_updates as updates
from PySide6.QtGui import QImage
import studio_input
import studio_devices

def startup_path():
    startup=Path(os.getenv('APPDATA',''))/'Microsoft/Windows/Start Menu/Programs/Startup'
    for label in ('OrbitPad 控制中心.lnk','OrbitPad.lnk','KINE Bridge 控制中心.lnk'):
        path=startup/label
        if path.is_file():return path
    return startup/'OrbitPad.lnk'

def startup(w,on):
    """Change only OrbitPad's own login shortcut. Retain an old shortcut when disabled."""
    path=startup_path()
    try:
        if not w.draft.write:raise ValueError(tr('预览模式不会修改系统设置'))
        if path.is_file()==on:return
        import comtypes.client
        store=pf.ROOT/'data'/'startup'
        store.mkdir(parents=True,exist_ok=True)
        shell=comtypes.client.CreateObject('WScript.Shell',dynamic=True)
        if on:
            path.parent.mkdir(parents=True,exist_ok=True)
            target=Path(sys.executable)
            arguments=''
            if not getattr(sys,'frozen',False):
                target=target.with_name('pythonw.exe')
                arguments='-E -s "'+str(Path(__file__).with_name('pad_center.py'))+'"'
            elif pf.ROOT.name.lower()=='kinebridge03':arguments='--legacy-data'
            if not target.is_file():raise ValueError(tr('未找到启动程序'))
            shortcut=shell.CreateShortcut(str(path))
            shortcut.TargetPath=str(target)
            shortcut.Arguments=arguments
            shortcut.WorkingDirectory=str(target.parent)
            shortcut.IconLocation=str(target if getattr(sys,'frozen',False) else Path(__file__).with_name('kine.ico'))
            shortcut.Save()
        else:
            old=shell.CreateShortcut(str(path))
            if Path(old.TargetPath).name.lower()!='orbitpad.exe' and 'pad_center.py' not in old.Arguments.lower():
                raise ValueError(tr('同名快捷方式属于其他应用，未修改'))
            shutil.move(str(path),str(store/(cat_id()+'.lnk')))
        w.toast('启动设置已生效')
    except Exception as err:w.toast(str(err),True)
    finally:w.rebuild()

def cat_id():
    from uuid import uuid4
    return uuid4().hex

def export(w):
    path=QFileDialog.getSaveFileName(w,tr('导出配置'),'OrbitPad-settings.json','JSON (*.json)')[0]
    if not path:return
    try:
        model.export_doc(path,w.cfg)
        w.toast('配置已导出，请妥善保管')
    except (ValueError,OSError) as e:w.toast(str(e),True)
def restore(w):
    path=QFileDialog.getOpenFileName(w,tr('恢复配置'),str(pf.CONFIG.parent/'backups'),'JSON (*.json)')[0]
    if not path:return
    def load():
        cfg=model.read_doc(path,20*1024*1024)
        pf.validate(model.migrate(pf.validate(cfg)))
        warning=tr('恢复后网站识别保持关闭，可在应用管理中开启。') if cfg.get('site_matching') and not w.cfg.get('site_matching') else ''
        if not confirm(w,'恢复配置',tr('请仅导入可信的个人备份。宏和动作可能打开程序或文件。恢复会替换当前草稿，设备总开关和实机键位保持不变。')+
           '\n\n'+str(len(cfg['layers']))+' '+tr('个圆盘')+'  ·  '+str(len(cfg['macros']))+' '+tr('个宏')+
           ('\n'+warning if warning else ''),'恢复到草稿'):return
        if w.draft.write:session.backup()
        w.draft.replace(cfg)
    w.change(load)

def history(w):
    def t(zh,en):return en if w.cfg['language']=='en' else zh
    if not w.draft.write:return
    try:files=session.snapshots()
    except OSError as e:w.toast(str(e),True);return
    if not files:
        w.toast(t('尚无自动快照。下次保存已有配置时会保留旧版本。',
                  'No snapshots yet. Save changes to an existing profile to create one.'))
        return
    d=Form(w,t('自动快照','Automatic snapshots'),470)
    d.ok.setText(tr('恢复到草稿'))
    summary=lab('',14,'text',wrap=True)
    candidate=None
    def preview(index):
        nonlocal candidate
        candidate=None
        d.ok.setEnabled(False)
        try:
            cfg=session.read_snapshot(files[index])
        except (OSError,ValueError,TypeError,AttributeError,KeyError,IndexError,OverflowError,RecursionError):
            summary.setText(t('此快照已损坏或不可读取，请选择其他版本。',
                              'This snapshot is invalid or unavailable. Choose another one.'))
            return
        rows=[(t('圆盘','Wheels'),'layers'),(t('应用规则','App rules'),'rules'),
              (t('窗口与网站','Windows & sites'),'context_rules'),
              (t('宏','Macros'),'macros'),(t('自定义动作','Custom actions'),'custom_actions')]
        differences=[t('当前草稿  →  所选快照','Current draft  →  Selected snapshot'),'']
        for name,key in rows:
            before,after=w.cfg.get(key,[]),cfg.get(key,[])
            label=t('  ·  已变化','  ·  Changed') if before!=after else ''
            differences.append(f'{name}    {len(before)}  →  {len(after)}{label}')
        skip={'keyboard_enabled','mouse_enabled',*(key for _,key in rows)}
        changed=sum(1 for key in (w.cfg.keys()|cfg.keys())-skip if w.cfg.get(key)!=cfg.get(key))
        differences.append(t(f'其他设置差异    {changed} 项',f'Other settings changed    {changed}'))
        if cfg.get('site_matching') and not w.cfg.get('site_matching'):
            differences.append(tr('恢复后网站识别保持关闭，可在应用管理中开启。'))
        summary.setText('\n'.join(differences))
        candidate=cfg
        d.ok.setEnabled(True)
    choices=[(i,f'{p.stem[5:9]}-{p.stem[9:11]}-{p.stem[11:13]}    '
                f'{p.stem[14:16]}:{p.stem[16:18]}:{p.stem[18:20]}.{p.stem[21:24]}')
             for i,p in enumerate(files)]
    selector=Combo(choices,0)
    selector.currentIndexChanged.connect(preview)
    add(d.body,selector,add(card(),summary),muted(t(
        '仅恢复可信的快照。此操作替换草稿，可撤销。鼠标与键盘总开关保持不变，保存并应用后才会启用快照中的动作。',
        'Only restore trusted snapshots. This replaces your draft and can be undone. Input switches stay unchanged. Actions take effect after Save & apply.')))
    preview(0)
    if d.exec() and candidate is not None:
        w.change(lambda:w.draft.replace(candidate))

def general(w):
    cfg=w.cfg
    def option(key,pairs,wide=186):
        return Combo(pairs,cfg[key],lambda value:w.change(lambda:cfg.update({key:value})),wide)
    def toggle(key):return Switch(cfg[key],lambda value:w.change(lambda:cfg.update({key:value}),False))
    appearance=add(card(gap=16),add(row(),IconBox('sliders',36),title('界面')),line(),
        setting('语言  /  Language',option('language',[('zh','简体中文'),('en','English')])),
        setting('界面主题',option('palette',[('system','跟随系统'),('dark','深色'),('light','浅色')])),
        setting('过渡动画',toggle('animations'),'切换页面与确认动作时播放动画。'))
    startupcard=add(card(gap=16),add(row(),IconBox('power',36),title('启动与切换')),line(),
        setting('登录 Windows 时启动',Switch(startup_path().is_file(),lambda v:startup(w,v)),'在托盘中运行，更改立即生效。'),
        setting('跟随前台应用',toggle('global_follow'),'关闭后始终使用全局默认圆盘。'))
    storage=add(card(gap=13),add(row(),IconBox('database',36),title('备份与恢复')),line(),
        muted('备份包含本机动作、宏和提示词。恢复会先加载为草稿，不会写入设备。'),
        add(row(),btn('导出配置',lambda:export(w),'file-output'),btn('恢复配置',lambda:restore(w),'file-input'),
            btn('配置目录',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(pf.CONFIG.parent))),'folder'),1))
    en=cfg['language']=='en'
    def pause_switch(key):
        return Switch(cfg.get(key,False),lambda value:w.change(lambda:cfg.update({key:value}),False))
    add(startupcard,line(),
        setting('Pause in full screen' if en else '全屏时自动暂停',pause_switch('pause_fullscreen'),
            'Includes full-screen video and games. Maximized windows stay active.' if en else
            '覆盖单个显示器的全屏窗口，包括视频和游戏。普通最大化窗口不受影响。'),
        setting('Pause shortcut' if en else '暂停快捷键',pause_switch('pause_hotkey'),
            'Ctrl + Alt + Shift + Space toggles pause. You can always use the tray menu.' if en else
            'Ctrl + Alt + Shift + 空格 暂停或恢复。也可随时从托盘菜单操作。'))
    browse=btn('Browse snapshots' if en else '查看快照',lambda:history(w),'archive')
    browse.setEnabled(w.draft.write)
    add(storage,line(),setting('Automatic snapshots' if en else '自动快照',browse,
        'Keeps the previous 10 saved configurations locally, including macros and prompts.' if en else
        '保存并应用时，在本机保留最近 10 份旧配置，含宏与提示词。'))
    return add(col(gap=13),appearance,startupcard,storage,1)

class SurfacePreview(QWidget):
    """Use the overlay renderer on a local pattern, without reading the desktop."""
    def __init__(self,cfg,index):
        super().__init__()
        self.cfg,self.index=cfg,index
        self.setMinimumSize(230,230)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.render_frame)
        self.image=None
        self.schedule()

    def schedule(self):
        if not self.timer.isActive():self.timer.start(24)

    def render_frame(self):
        from pad_wheel import paint
        theme=dict(self.cfg['theme'],scale=100,transparency=model.transparency(self.cfg))
        cfg=dict(self.cfg,theme=theme,compact=True,_mouse=True,_hover='8')
        frame=paint(cfg,self.index,'8','',False)
        self.image=QImage(frame.tobytes(),frame.width,frame.height,QImage.Format_RGBA8888).copy()
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setPen(Qt.NoPen)
        gradient=QLinearGradient(0,0,self.width(),self.height())
        for pos,tone in [(0,'#293354'),(.45,'#476079'),(1,'#96645e')]:
            gradient.setColorAt(pos,QColor(tone))
        p.setBrush(gradient)
        p.drawRoundedRect(QRectF(self.rect()),12,12)
        p.setBrush(QColor(255,255,255,47))
        for y in range(18,self.height()-8,18):
            for x in range(18,self.width()-8,18):p.drawEllipse(QPointF(x,y),1.2,1.2)
        if self.image:
            size=min(self.width()-10,self.height()-10,round(374*self.cfg['theme']['scale']/100))
            p.setOpacity(self.cfg['theme']['opacity']/100)
            p.drawImage(QRect((self.width()-size)//2,(self.height()-size)//2,size,size),self.image)
        p.end()


def appearance(w):
    cfg=w.cfg;theme=cfg['theme']
    def change(key,value):w.change(lambda:theme.update({key:value}))
    def mode(label,key,hint):
        chk=Switch(cfg.get(key,False),lambda v:w.change(lambda:cfg.update({key:v})))
        if key=='hide_tabs':chk.setEnabled(not cfg['compact'])
        return setting(label,chk,hint)
    def combo(label,key,values):
        return setting(label,Combo([(n,str(n)+('%' if key!='count' else '')) for n in values],theme[key],
                       lambda v:change(key,v),100))
    color=theme['color'] if pf.valid_color(theme['color']) else ''
    edit=field(color,'#84DFCE')
    edit.setMaxLength(7);edit.setFixedWidth(145)
    edit.setObjectName('accent_hex')
    swatches=palette_row(w,color,lambda v:change('color',v or '自动'))
    def preview_color(value):
        v=value.strip()
        if not v.startswith('#'):v='#'+v
        if not pf.valid_color(v):return False
        if not w.change(lambda:theme.update(color=v),False):return False
        for dot in swatches.findChildren(Dot):
            dot.active=dot.value.lower()==v.lower()
            dot.update()
        canvas.schedule()
        return True
    def custom():
        if not preview_color(edit.text()):w.toast('请填写六位十六进制颜色',True);return
        w.rebuild()
    edit.textEdited.connect(preview_color)
    edit.returnPressed.connect(custom)
    canvas=SurfacePreview(cfg,w.idx)
    slider=QSlider(Qt.Horizontal)
    slider.setObjectName('surface_transparency')
    slider.setAccessibleName(tr('背景透明度'))
    slider.setRange(0,100)
    slider.setValue(model.transparency(cfg))
    value=lab(str(slider.value())+'%',14,'accent',True)
    value.setFixedWidth(48)
    def adjust(level):
        value.setText(str(level)+'%')
        if not slider.isSliderDown():w.change(lambda:theme.update(transparency=level),False)
        else:theme['transparency']=level
        canvas.schedule()
    def start():
        slider.before=copy.deepcopy(cfg)
    def finish():
        if getattr(slider,'before',None) is not None:
            w.draft.record(slider.before)
            slider.before=None
            w.status()
    slider.sliderPressed.connect(start)
    slider.sliderReleased.connect(finish)
    slider.valueChanged.connect(adjust)
    def reset():
        for key in ('finish','transparency','reduce_motion'):theme.pop(key,None)
    finish_select=Combo(list(model.FINISHES.items()),theme.get('finish','midnight'),
                        lambda v:change('finish',v),146)
    props=add(card(gap=12),add(row(),title('圆盘外观'),1,
        btn('恢复主题默认值',lambda:w.change(reset),'rotate-ccw','ghost')),line(),
        setting('圆盘主题',finish_select),
        add(row(),lab('背景透明度'),(slider,1),value),
        muted('只淡化盘面，图标和文字保持清晰。'),
        setting('减少动态效果',Switch(theme.get('reduce_motion',False),
                lambda v:w.change(lambda:theme.update(reduce_motion=v),False))),line(),
        mode('精简模式','compact','只显示圆环，隐藏顶部和底部工具栏。'),
        mode('隐藏圆盘名称栏','hide_tabs','保留顶部操作栏与底部快捷键。'),line(),
        combo('显示尺寸','scale',[75,85,100,110,125]),combo('整体不透明度','opacity',[65,75,85,95,100]),
        combo('默认扇区数','count',list(model.COUNTS)),line(),
        title('圆盘强调色'),swatches,
        add(row(),edit,btn('应用颜色',custom,'check'),1),muted('左侧调色板图标可恢复自动配色。'))
    style=model.style(cfg,w.idx)
    note='自定义外观优先，可在圆盘设计中恢复跟随全局。' if 'count' in style or 'accent' in style else '调整配色和扇区数后，预览会立即更新。'
    preview=add(card(),title('实时预览'),muted(model.title(cfg,w.idx)),(canvas,1),muted(note))
    return add(col(gap=13),add(row(gap=14),(props,5),(preview,5)),1)

def settings(w):
    from studio_window import TABS
    bar=row(gap=4)
    for key,(label,sym) in TABS.items():
        b=btn(label,lambda key=key:w.go('settings',key),sym,'active' if key==w.tab else 'ghost',height=40)
        b.setStyleSheet('padding:0 8px;')
        add(bar,(b,1))
    body={'global':general,'appearance':appearance,'keyboard':studio_input.keyboard,'mouse':studio_input.mouse,
          'wheel':studio_input.wheel,'via':studio_devices.devices}[w.tab](w)
    return add(col(gap=13),bar,(scroll(add(col((0,0,5,0)),body)),1))

def plugins(w):
    cfg=w.cfg
    def refresh():
        def done(items):
            w.store_remote=items
            w.progress=''
            if w.page=='plugins':w.rebuild()
            w.toast('已刷新 GitHub 目录')
        w.progress='正在获取目录…'
        w.background(pad_store.index,done);w.rebuild()
    def export_pack(pack):
        path=QFileDialog.getSaveFileName(w,tr('导出预设'),'kine-'+pack['id']+'.json','JSON (*.json)')[0]
        if not path:return
        try:model.export_doc(path,pack);w.toast('已导出预设')
        except (ValueError,OSError) as err:w.toast(str(err),True)
    def local_pack():
        path=QFileDialog.getOpenFileName(w,tr('导入本地包'),'','JSON (*.json)')[0]
        if not path:return
        try:
            data=model.read_doc(path,150000)
            if data not in pf.catalog():raise ValueError('仅支持与内置目录一致的配置包')
            install(data)
        except (ValueError,OSError,TypeError,RecursionError) as err:w.toast(str(err),True)
    sync=btn('刷新 GitHub 目录',refresh,'refresh')
    sync.setEnabled(not w.net_busy)
    body=col(gap=12)
    add(body,add(row(),(section('应用扩展','安装预设圆盘和快捷键。插件只包含数据，不执行远程代码。'),1),btn('导入本地包',local_pack,'import'),sync))
    if w.progress and w.net_busy:add(body,muted(w.progress))
    available={item['id']:item for item in w.store_remote}
    local={p['id']:p for p in pf.catalog()}
    installed={p['id']:p for p in cfg['packs']}
    def install(pack):
        def apply():
            merged=pad_store.merge(w.cfg,pack)
            w.cfg.update(merged)
        if w.change(apply):w.toast('已加入草稿，保存后生效')
    def fetch(item):
        w.progress='正在下载并校验…'
        def done(obj):
            w.progress=''
            if w.page!='plugins':
                w.toast('已离开插件商店，未更改配置');return
            if confirm(w,'安装扩展',tr('将添加或更新以下圆盘')+'\n\n'+' · '.join(tr(row['title']) for row in obj['profiles']),'加入草稿'):
                install(obj)
            else:w.rebuild()
        w.background(lambda:pad_store.download(item),done);w.rebuild()
    def remove(pack):
        if confirm(w,'移除扩展','插件提供的圆盘及其修改会从草稿中移除。可以用撤销恢复。','移除'):
            w.change(lambda:pf.remove_pack(cfg,pack))
    for ident in dict.fromkeys([*local,*installed,*available]):
        pack=installed.get(ident) or local.get(ident)
        remote=available.get(ident)
        item=pack or remote
        ver=item['version']
        title_row=add(row(),lab(item['name'],16,'text',True),chip('v'+str(ver),'muted','raised'),1)
        logo=IconBox('shapes' if ident=='adobe' else 'layout-grid' if ident=='office' else 'package',48,
                    item.get('color','accent'),'raised')
        info=col(gap=7)
        add(info,title_row)
        if pack:add(info,muted('   ·   '.join(tr(p['title']) for p in pack['profiles'])))
        buttons=row()
        if ident in local:add(buttons,btn('',lambda p=local[ident]:export_pack(p),'file-output','ghost','导出预设'))
        if ident in installed:
            add(buttons,chip('已安装'),btn('移除',lambda pack=pack:remove(pack),kind='ghost'))
        elif pack:add(buttons,btn('安装',lambda pack=pack:install(pack),'plus','primary'))
        if remote and (not pack or remote['version']>ver):
            get=btn('更新' if pack else '下载',lambda item=remote:fetch(item),'download')
            get.setEnabled(not w.net_busy);add(buttons,get)
        add(body,add(card(21),add(row(gap=16),logo,(info,1),buttons)))
    add(body,add(row(),IconBox('shield-check',27,'accent','',19),
        (muted('只在点击刷新时联网。下载后校验 SHA-256、动作格式和版本。'),1)),1)
    return scroll(body)

class OrbitArt(QWidget):
    """Vector header, painted at the display's actual pixel density."""
    def __init__(self):
        super().__init__()
        self.setMinimumWidth(162);self.setMaximumWidth(340);self.setMinimumHeight(146)
    def paintEvent(self,e):
        import math
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        c=QPointF(self.width()*.55,self.height()*.5)
        r=min(self.width()*.25,self.height()*.42)
        g=QRadialGradient(c,r*1.5)
        g.setColorAt(0,QColor(115,211,224,55));g.setColorAt(1,QColor(61,157,179,0))
        p.setPen(Qt.NoPen);p.setBrush(g);p.drawEllipse(c,r*1.5,r*1.5)
        p.setBrush(Qt.NoBrush)
        p.translate(c);p.rotate(-19)
        for i in range(4):
            p.setPen(QPen(QColor(111,205,203,60+i*30),1.2))
            p.drawEllipse(QPointF(),r*(1.98-i*.27),r*(.66-i*.073))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(C['accent']));p.drawEllipse(QPointF(r*1.71,0),4,4)
        p.setBrush(QColor(C['blue']));p.drawEllipse(QPointF(-r*1.18,-r*.36),3,3)
        g=QLinearGradient(-r*.2,-r*.6,r*.3,r*.59)
        g.setColorAt(0,QColor('#94e8d4'));g.setColorAt(.52,QColor('#4a9ead'));g.setColorAt(1,QColor('#354771'))
        p.setBrush(g);p.drawEllipse(QPointF(),r*.68,r*.68)
        p.setBrush(Qt.NoBrush)
        for i in range(4):
            p.setPen(QPen(QColor(127,222,208,125+i*32),1.5))
            x=r*(1.98-i*.27);y=r*(.66-i*.073)
            p.drawArc(QRectF(-x,-y,2*x,2*y),196*16,148*16)
        p.end()

def link(label,url,symbol='arrow-up-right'):
    return btn(label,lambda:QDesktopServices.openUrl(QUrl(url)),symbol,'ghost')

def check_update(w):
    def checked(info):
        w.update_info=info
        w.progress=tr('发现新版本')+'  '+info[0] if info else tr('当前没有更新的正式版')
        if w.page=='about':w.rebuild()
        w.toast(w.progress)
    w.progress='正在检查更新…';w.background(updates.latest,checked);w.rebuild()

def install_update(w):
    info=w.update_info
    if not w.ipc or not info:return w.toast('预览模式不会安装更新')
    if not confirm(w,'更新 OrbitPad',tr('保存当前草稿并下载新版本，校验通过后重启。')+'\n\nOrbitPad '+info[0],'更新并重启'):return
    if not w.save():return
    def staged(v):
        w.progress=''
        if w.dirty or w.via_busy or w.page!='about':
            w.toast('已暂存更新，请返回关于与更新继续');return
        try:
            if not updates.launch(pf.ROOT,v,trial=True):raise OSError(tr('启动更新失败'))
        except (OSError,ValueError) as e:
            w.toast(str(e),True);return
        w.signal('restart')
        w.close()
    w.progress='正在下载并校验…'
    w.background(lambda:updates.stage(pf.ROOT,info),staged);w.rebuild()

def about(w):
    home=updates.HOME
    action=btn('一键更新' if w.update_info else '检查更新',lambda:install_update(w) if w.update_info else check_update(w),
               'cloud-download' if w.update_info else 'refresh','primary')
    action.setEnabled(not w.net_busy)
    brand=IconBox(QIcon(str(Path(__file__).with_name('kine.ico'))),62,bg='',glyph=62)
    dev='Development' if w.cfg['language']=='en' else '开发版'
    version='v'+(updates.NEXT_VERSION+' · '+dev if updates.PENDING else updates.VERSION)
    name=add(col(gap=5),add(row(),lab('OrbitPad',24,'text',True),chip(version),1),muted('Windows 10 / 11  ·  x64'))
    heading=add(col(gap=11),add(row(gap=15),brand,(name,1)),lab('让常用操作触手可及。',16,'text',True),
        add(row(),action,link('发行版',home+'/releases','external-link'),1))
    main=add(card(21),add(row(gap=12),(heading,5),(OrbitArt(),3)))
    if w.progress:add(main,lab(w.progress,13,'accent',wrap=True))
    info=add(card(),add(row(),IconBox('code-xml',38),(section('GitHub 仓库',updates.REPO),1)),
        line(),add(row(gap=4),link('源代码',home),link('问题反馈',home+'/issues/new'),1))
    project=add(card(),add(row(),IconBox('book-open',38),(section('项目与支持','MIT License  ·  OrbitPad'),1)),
        line(),add(row(gap=4),link('English',home+'#readme'),link('简体中文',home+'/blob/main/README.zh-CN.md'),1))
    changes=card()
    if updates.PENDING:
        add(changes,add(row(),title('Unreleased changes' if w.cfg['language']=='en' else '尚未发布的改动'),chip(dev),1))
        for text in updates.PENDING:
            add(changes,add(row(),IconBox('check',21,'accent','',16),(lab(text,14,'muted',wrap=True),1)))
        add(changes,line())
    add(changes,add(row(),title('更新内容'),chip(updates.VERSION),1))
    for text in updates.NOTES:
        add(changes,add(row(),IconBox('check',21,'accent','',16),(lab(text,14,'muted',wrap=True),1)))
    if w.cfg['language']=='zh':add(changes,muted('OrbitPad brings your favorite actions within reach.'))
    add(changes,line(),muted('界面图标来自 Lucide。Qt for Python 使用 LGPLv3 授权。'),
        add(row(),link('Lucide','https://lucide.dev/license'),link('Qt for Python','https://doc.qt.io/qtforpython-6/licenses.html'),1))
    return scroll(add(col(gap=14),main,add(row(gap=14),(info,1),(project,1)),changes,1))
