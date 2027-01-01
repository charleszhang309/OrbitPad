"""Wheel workspace and optional physical layout inspector."""
import copy
from studio_ui import *
from studio_canvas import WheelCanvas,symbol,png_icon
import studio_apps as apps
import studio_schema as model
import pad_catalog as cat
import pad_actions
import pad_icons

def pair(w):
    return w.cfg['direct'][w.idx][w.key] if w.direct else model.slot(w.cfg,w.idx,w.key)

def context(w,k,point):
    def reset():
        original=pf.original(w.cfg,w.idx).get(k,model.DEFAULT_SLOT)
        w.change(lambda:model.put_piece(w.cfg,w.idx,k,(original,None,None)))
    def copy_piece():
        w.clipboard=model.get_piece(w.cfg,w.idx,k);w.toast('已复制扇区')
    def paste():w.change(lambda:model.put_piece(w.cfg,w.idx,k,w.clipboard))
    def empty():w.change(lambda:model.put_piece(w.cfg,w.idx,k,(model.DEFAULT_SLOT,None,None)))
    menu_at(w.canvas,[
        ('编辑动作',lambda:w.set_slot(k),'pencil'),('复制扇区',copy_piece,'copy'),
        ('粘贴扇区',paste if w.clipboard else None,'paste'),
        None,('恢复默认',reset,'rotate-ccw'),('清空动作',empty,'eraser')],point)

def icon_dialog(w):
    d=Form(w,'选择图标',466)
    items=QListWidget()
    items.setFlow(QListWidget.LeftToRight)
    items.setViewMode(QListWidget.IconMode)
    items.setMovement(QListWidget.Static)
    items.setResizeMode(QListWidget.Adjust)
    items.setGridSize(QSize(52,49));items.setIconSize(QSize(24,24))
    items.setMinimumHeight(270)
    items.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    def fill(query=''):
        items.clear()
        for name in SVG:
            if query.strip().lower() not in name:continue
            entry=QListWidgetItem(icon(name,'text',24),'')
            entry.setData(Qt.UserRole,name);entry.setToolTip(name)
            items.addItem(entry)
    fill()
    def picked(data):
        d.accept()
        def apply():
            slot=w.cfg['icons'].setdefault(pf.names(w.cfg)[w.idx],{})
            model.style(w.cfg,w.idx).get('macSymbols',{}).pop(w.key,None)
            if data:slot[w.key]=data
            else:slot.pop(w.key,None)
        w.change(apply)
    def browse():
        path=QFileDialog.getOpenFileName(d,tr('上传图标'),'','PNG / JPG / ICO / WebP (*.png *.jpg *.jpeg *.ico *.webp)')[0]
        if not path:return
        try:picked(pad_icons.encode(path))
        except (OSError,ValueError) as e:d.error.setText(tr(str(e)));d.error.show()
    items.itemClicked.connect(lambda item:picked(png_icon(item.data(Qt.UserRole))))
    add(d.body,find_field('按英文名称搜索图标',fill),items,add(row(),
        btn('自动图标',lambda:picked(None),'rotate-ccw'),1,btn('上传图标',browse,'upload')))
    d.footer.hide()
    d.exec()

def assign(w,k,token,*,as_direct=None):
    if as_direct is None:as_direct=w.direct
    choices=cat.tokens(w.cfg)|pad_actions.catalog(w.cfg,as_direct)
    label=choices.get(token)
    if not label:return w.toast('找不到这个动作',True)
    if token.startswith(('OR:','OW:','OP:L')):
        dest=token[4:] if token.startswith('OP:L') else token[3:]
        label=model.title(w.cfg,pf.names(w.cfg).index(dest))
    w.key=k
    w.change(lambda:model.assign(w.cfg,w.idx,k,[label[:12],token],as_direct))

def pick_action(w,button):
    import studio_library
    def new(kind):
        token=studio_library.new_action(w,kind)
        if token:assign(w,w.key,token)
    rows=[]
    for token,name,group,slug,detail in studio_library.entries(w.cfg,w.direct,True):
        if token in ('OR:'+pf.names(w.cfg)[w.idx],'OP:L'+pf.names(w.cfg)[w.idx]):continue
        rows.append((token,tr(name)+'   ·   '+tr(group),slug,tr(detail),name,detail))
    w.popup=Popup(button,rows,lambda t:assign(w,w.key,t),pair(w)[1],
        '搜索功能、快捷键或宏',[('录入快捷键','command',lambda:shortcut(w)),
          ('新建自定义动作','plus',lambda:new('text')),('打开动作库','shapes',lambda:w.go('actions'))],384)

def shortcut(w):
    old,token=pair(w)
    if token.startswith(('OS:','OP:','OX:','OD:','OM:','OW:','OR:','LR:')):token=''
    d=Form(w,'设置快捷键')
    name=field(tr(old) if old!='未分配' else '','动作名称');name.setMaxLength(12)
    record=KeyField(token)
    text=field(token,'Ctrl+C > Ctrl+V' if w.direct else 'Ctrl+Shift+P')
    record.recorded.connect(text.setText)
    add(d.body,lab('名称'),name,lab('录入快捷键'),record,lab('或手动输入'),text,
        muted('多个快捷键用 > 分隔，最多六步。' if w.direct else '单个快捷键。复杂操作请到「自定义宏」中创建。'))
    def check():
        s=text.text().strip()
        result=pf.sequence(s)
        if not result or (not w.direct and (len(result)>1 or '@' in s)):raise ValueError(tr('请录入一个有效的快捷键'))
        d.result_key=' > '.join(result)
        cat.name_of(name.text().strip() or d.result_key[:12])
    d.validate=check
    record.setFocus()
    if d.exec():
        label=(old if name.text()==tr(old) else name.text().strip()) or d.result_key[:12]
        w.change(lambda:model.assign(w.cfg,w.idx,w.key,[label,d.result_key],w.direct))

def keyboard(w):
    cfg=w.cfg
    def select(value):
        w.direct=value
        if w.idx not in w.shown_ids():w.idx=w.shown_ids()[0]
        w.rebuild()
    keyboard=col(gap=8)
    add(keyboard,Segment([(False,'圆盘动作'),(True,'独立宏')],w.direct,select))
    if w.direct and w.app in cfg['keyboard_rings']:
        opts=[(i,model.title(cfg,i)) for i in w.shown_ids()]
        add(keyboard,Combo(opts,w.idx,w.select_ring))
    for keys in ('789','456','123') if w.direct else ('789','456','123','0/*'):
        bars=row(gap=6)
        for k in keys:
            pair=cfg['direct'][w.idx][k] if w.direct else model.slot(cfg,w.idx,k)
            label=tr(pair[0])
            width=83
            caption=QFontMetrics(font(12)).elidedText(label,Qt.ElideRight,width-8)
            key=btn(k+'  '+caption,lambda k=k:w.set_slot(k),kind='active' if w.key==k else '',tip=label,height=39)
            key.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
            key.setStyleSheet('padding:0 2px;font-size:12px;')
            add(bars,(key,1))
        add(keyboard,bars)
    return keyboard

def details(w):
    name,token=pair(w)
    cfg=w.cfg
    k=w.key
    index=w.idx
    direct=w.direct
    hot=(token and not token.startswith(('OS:','OP:','OX:','OD:','OM:','OW:','OR:','LR:')))
    src=cat.icon_for(name,token) if direct else symbol(cfg,index,k)
    def rename(text):
        if not text.strip() or not text.isprintable():return
        if len(text.strip())>12:
            w.toast('名称需 1–12 个字符',True);return
        def action():
            if w.direct:cfg['direct'][index][k][0]=text.strip()
            else:cfg['layers'][index].setdefault(k,model.DEFAULT_SLOT.copy())[0]=text.strip()
        w.change(action,False)
        w.canvas.update()
    f=field(tr(name),'动作名称',rename)
    f.setMaxLength(max(len(tr(name)),12))
    def fix():
        if not f.text().strip():f.setText(tr(pair(w)[0]))
    f.editingFinished.connect(fix)
    row1=add(row(),None if direct else btn('',lambda:icon_dialog(w),src,tip='选择图标',height=38,width=42),(f,1))
    def clear_slot():
        if direct:w.change(lambda:model.assign(cfg,index,k,model.DEFAULT_SLOT,True))
        else:w.change(lambda:model.put_piece(cfg,index,k,(model.DEFAULT_SLOT,None,None)))
    def restore():
        original=pf.original(cfg,index,direct=direct).get(k,model.DEFAULT_SLOT)
        if direct:w.change(lambda:model.assign(cfg,index,k,original,True))
        else:w.change(lambda:model.put_piece(cfg,index,k,(original,None,None)))
    number=str(model.wheel_keys(cfg,index).find(k)+1)
    desc=tr('中心动作') if k=='5' else (tr('扇区编号') if cfg['language']=='en' else '扇区')+' '+number.zfill(2)
    if w.layout_open:desc=tr('按键')+' '+k
    body=col(gap=11)
    info=cat.describe(cfg,token)
    label=tr(info) if not hot else tr('快捷键')+'   '+token
    if token in cat.BUILTINS:label=tr(cat.BUILTINS[token][0])
    if token.startswith(('OR:','OW:','OP:L')):
        i=pf.names(cfg).index(token[4:] if token.startswith('OP:L') else token[3:])
        label=tr('子圆盘' if token.startswith('OR:') else '切换圆盘' if token.startswith('OW:') else '组合层')+' · '+tr(model.title(cfg,i))
    if not token:label=tr('选择动作')
    act=Choice(label,src,lambda b:pick_action(w,b))
    add(body,add(row(),title('动作设置'),1,chip(desc)),lab('显示名称',13,'muted'),row1,
        lab('执行动作',13,'muted'),act)
    if token.startswith('OD:dial_'):
        add(body,setting('滚轮调节器',btn('滚轮设置',lambda:w.go('settings','wheel'),'sliders'),
            '选择后滚动调节。点击、按 Esc 或停滚 3 秒退出。'))
    if token.startswith('OP:L'):
        tap=cfg.get('layer_taps',{}).get(pf.names(cfg)[index]+'|'+k)
        add(body,muted(tr('轻按')+' · '+tr(tap[0] if tap else '未分配')+'   '+tr('长按组合，双击锁定')))
        if tap:
            def unbind():
                w.change(lambda:model.assign(cfg,index,k,tap[:],True))
            add(body,btn('解除组合键',unbind,'unlink'))
    if token.startswith('OM:'):
        def edit_macro():
            w.macro=token[3:];w.macro_step=0;w.go('macros')
        add(body,btn('编辑宏',edit_macro,'zap'))
    elif token.startswith(('OX:','OP:P')):
        import studio_library
        add(body,btn('编辑动作',lambda:studio_library.edit_action(w,token),'pencil'))
    else:
        add(body,add(row(gap=6),(btn('录入快捷键',lambda:shortcut(w),'command'),1),
          btn('',lambda:w.go('actions'),'shapes',tip='打开动作库')))
    if not direct:
        def set_color(color):
            def save():
                d=model.style(cfg,index,True).setdefault('colors',{})
                if color:d[k]=color
                else:d.pop(k,None)
            w.change(save)
        selected=model.style(cfg,index).get('colors',{}).get(k,'')
        add(body,line(),lab('扇区颜色',13,'muted'),palette_row(w,selected,set_color))
    add(body,add(row(gap=5),(btn('恢复默认',restore,'rotate-ccw','ghost'),1),
                     (btn('清空动作',clear_slot,'eraser','ghost'),1)))
    return body

def rebuild_inspector(w):
    def layout(flag):
        w.layout_open=flag
        w.direct=False
        w.rebuild()
    clear(w.inspector.layout())
    detail=col((0,0,4,0),15)
    if w.cfg['keyboard_enabled'] and (w.layout_open or w.idx in model.app_wheels(w.cfg,w.app)):
        add(w.inspector,Segment([(False,'功能编辑','sliders'),(True,'键盘布局','keyboard')],w.layout_open,layout))
    if w.layout_open:add(detail,keyboard(w),line())
    add(detail,details(w))
    if not w.layout_open:
        import studio_library
        add(detail,line(),studio_library.quick_actions(w))
    add(detail,1)
    add(w.inspector,scroll(detail))

def design(w):
    cfg=w.cfg
    top=row(gap=10)
    selector=Choice(apps.display(w,w.app),apps.app_icon(w,w.app),lambda b:apps.choose_app(w,b))
    current=Choice(tr(model.title(cfg,w.idx)),'disc',lambda b:apps.choose_ring(w,b))
    options=btn('',symbol='ellipsis',tip='更多',height=41)
    options.clicked.connect(lambda:apps.ring_menu(w,options))
    new=btn('新建圆盘',lambda:apps.create_ring(w),'plus',height=41)
    add(top,(selector,6),IconBox('chevron-right',17,'dim','',16),(current,5),new,options)
    shell=card(14,13)
    w.canvas=WheelCanvas(cfg,w.idx,w.key)
    def pick_canvas(key):
        if w.layout_open:
            w.direct=False
            w.layout_open=w.idx not in model.app_wheels(w.cfg,w.app)
            w.key=key;w.rebuild()
        else:w.set_slot(key)
    w.canvas.picked.connect(pick_canvas)
    def assign_slot(k,token):
        w.direct=False
        w.layout_open=w.layout_open and w.idx not in model.app_wheels(w.cfg,w.app)
        assign(w,k,token,as_direct=False)
    def swap(a,b):
        w.direct=False
        w.layout_open=w.layout_open and w.idx not in model.app_wheels(w.cfg,w.app)
        w.key=b
        w.change(lambda:model.swap(cfg,w.idx,a,b))
    w.canvas.swapped.connect(swap)
    w.canvas.assigned.connect(assign_slot)
    def show_context(k,p):
        if w.layout_open:pick_canvas(k)
        context(w,k,p)
    w.canvas.context.connect(show_context)
    count=len(model.wheel_keys(cfg,w.idx))
    def resize(n):w.change(lambda:model.style(cfg,w.idx,True).update(count=n))
    def color():
        value=QColorDialog.getColor(QColor(model.accent(cfg,w.idx)),w,tr('圆盘强调色'))
        if value.isValid():w.change(lambda:model.style(cfg,w.idx,True).update(accent=value.name()))
    def theme(b):
        def restore():
            def clear():
                item=model.style(cfg,w.idx,True)
                for k in ('count','accent'):item.pop(k,None)
            w.change(clear)
        menu_at(b,[('圆盘强调色',color,'palette'),('跟随全局外观',restore,'rotate-ccw'),
                   ('圆盘外观',lambda:w.go('settings','appearance'),'sliders')])
    setup=btn('',symbol='palette',kind='ghost',tip='圆盘外观')
    setup.clicked.connect(lambda:theme(setup))
    label=lab('实时预览',14,'text',True)
    shared=len(model.users(cfg,w.idx))
    users=chip(tr('共享')+' · '+str(shared),'muted','raised') if shared>1 else None
    if users:users.setToolTip(' · '.join(apps.display(w,k) for k in model.users(cfg,w.idx)))
    add(shell,add(row((4,0,0,0)),label,users,1,Combo([(n,str(n)+' '+tr('扇区')) for n in model.COUNTS],count,resize,114),setup),
        (w.canvas,1))
    ids=w.shown_ids()
    def cycle(i):w.select_ring(ids[(ids.index(w.idx)+i)%len(ids)])
    prev=btn('',lambda:cycle(-1),'chevron-left','ghost','上一圆盘',32)
    nxt=btn('',lambda:cycle(1),'chevron-right','ghost','下一圆盘',32)
    prev.setEnabled(len(ids)>1);nxt.setEnabled(len(ids)>1)
    hint=muted('点选编辑，拖动交换，右键查看更多' if not w.direct else '圆盘与独立宏分别配置')
    add(shell,add(row((3,0,0,0),6),IconBox('mouse-pointer-2',18,'dim','',16),(hint,1),prev,
                  lab(f'{ids.index(w.idx)+1}  /  {len(ids)}',13,'muted',True),nxt))
    w.inspector=card((16,16,12,13),15)
    w.inspector.setMinimumWidth(335 if cfg['language']=='zh' else 352)
    w.inspector.setMaximumWidth(415)
    rebuild_inspector(w)
    main=add(row(gap=16),(shell,7),(w.inspector,4))
    return add(col(gap=16),top,(main,1))
