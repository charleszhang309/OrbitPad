"""Searchable action library. Assignment is always separate from execution."""
from studio_ui import *
from studio_canvas import DRAG_ACTION
import studio_schema as model
import pad_actions
import pad_catalog as cat

def entries(cfg,direct=False,rings=False):
    for token,(label,chord,slug,category) in cat.BUILTINS.items():
        if token.startswith(('OD:smart_', 'OD:sys_')):
            group='系统与文件' if token.startswith('OD:sys_') else '选中文字' if token[9:] in cat.pad_smart.SELECTION else '剪贴板工具'
            yield token,label,group,slug,''
            continue
        if token in (cat.DIAL_VOLUME,cat.DIAL_ZOOM):
            yield token,label,'滚轮调节器',slug,'上下滚动调节'
            continue
        yield token,label,category,slug,'' if chord.startswith('@') else chord
    for ident,item in cfg.get('adjusters',{}).items():
        detail='↑ '+tr(item['up'])+'   ↓ '+tr(item['down'])
        yield cat.DIAL_USER+ident,item['name'],'滚轮调节器','sliders',detail
    for ident,obj in cfg['custom_actions'].items():
        yield 'OX:'+ident,obj['name'],'我的动作',cat.TYPE_ICON[obj['type']],cat.TYPES[obj['type']]
    for ident,obj in cfg['macros'].items():
        yield 'OM:'+ident,obj['name'],'自定义宏','zap',str(len(obj['steps']))+' '+tr('步')
    for token,label in pad_actions.catalog(cfg,direct).items():
        if token.startswith('OP:L'):
            if rings:yield token,model.title(cfg,pf.names(cfg).index(token[4:])),'组合层','layers','轻按保留原动作'
        elif token.startswith('OP:P'):yield token,label,'提示词','sparkles','动态预览' if token[4:] in cfg.get('dynamic_prompts',[]) else '保护草稿'
        else:yield token,label,'AI 助手',cat.icon_for(label,token),'Codex' if token not in ('OP:capture','OP:paste') else ''
    if rings:
        for i,name in enumerate(pf.names(cfg)):
            yield 'OW:'+name,model.title(cfg,i),'切换圆盘','disc','切换到其他圆盘'
            if not any(p[1].startswith('OR:') for p in cfg['layers'][i].values()):
                yield 'OR:'+name,model.title(cfg,i),'子圆盘','layers','打开子圆盘'

class Quick(QPushButton):
    def __init__(self,w,token,label,slug):
        super().__init__()
        self.token=token
        self.setIcon(icon(slug,'muted',17));self.setIconSize(QSize(15,15))
        self.setText(tr(label));self.setToolTip(tr(label))
        self.setCursor(Qt.OpenHandCursor)
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.setStyleSheet('padding:0 3px;font-size:12px;')
        self.setFixedHeight(32)
        self.origin=None
        import studio_design
        self.clicked.connect(lambda:studio_design.assign(w,w.key,token))
    def mousePressEvent(self,e):
        self.origin=e.pos()
        super().mousePressEvent(e)
    def mouseMoveEvent(self,e):
        if self.origin and e.buttons() & Qt.LeftButton and (e.pos()-self.origin).manhattanLength()>=QApplication.startDragDistance():
            self.origin=None;self.setDown(False)
            drag=QDrag(self);mime=QMimeData()
            mime.setData(DRAG_ACTION,self.token.encode())
            drag.setMimeData(mime);drag.setPixmap(self.grab())
            drag.setHotSpot(self.rect().center());drag.exec(Qt.CopyAction)
        else:super().mouseMoveEvent(e)

def quick_actions(w):
    body=col(gap=6)
    add(body,add(row(),lab('常用动作',13,'muted'),1,btn('全部',lambda:w.go('actions'),'arrow-up-right','ghost',height=30)))
    items=['copy','paste','undo','save','capture','find']
    for i in (0,3):
        r=row(gap=6)
        for code in items[i:i+3]:
            tk='OD:'+code
            label,_,slug,_=cat.BUILTINS[tk]
            add(r,(Quick(w,tk,label,slug),1))
        add(body,r)
    return body

def value_fields(parent,kind,value=''):
    box=col(gap=6)
    text=field(value,{'text':'输入一行文本，不会自动发送','url':'https://','app':'选择本机应用程序',
                      'file':'选择文件或文件夹','prompt':'输入单行提示词'}.get(kind,''))
    text.setMaxLength(2000 if kind=='prompt' else 2048)
    def browse(folder=False):
        if folder:path=QFileDialog.getExistingDirectory(parent,tr('选择文件夹'))
        else:path=QFileDialog.getOpenFileName(parent,tr('选择文件'),'', 'EXE (*.exe)' if kind=='app' else '*')[0]
        if path:text.setText(os.path.normpath(path))
    add(box,add(row(),(text,1),
        btn('',lambda:browse(False),'file',tip='选择文件') if kind in ('file','app') else None,
        btn('',lambda:browse(True),'folder',tip='选择文件夹') if kind=='file' else None))
    return box,text

def new_action(w,kind='text',token=None):
    cfg=w.cfg
    prompt=kind=='prompt'
    if token:
        ident=token[4 if prompt else 3:]
        if prompt:name,value=cfg['prompts'][ident]
        else:
            obj=cfg['custom_actions'][ident]
            name,value=obj['name'],obj['value'];kind=obj['type']
    else:
        ident=str(max([0,*map(int,cfg['prompts'])])+1) if prompt else cat.new_id()
        name=value=''
    d=Form(w,'编辑动作' if token else '新建提示词' if prompt else '新建自定义动作',500)
    label=field(name,'名称');label.setMaxLength(12)
    add(d.body,lab('显示名称'),label)
    holder=col(gap=5)
    def render(selected):
        clear(holder.layout())
        fields,d.val=value_fields(d,selected,value if selected==kind else '')
        d.kind=selected
        add(holder,lab('提示词正文' if prompt else '内容'),fields)
    if not prompt:add(d.body,lab('动作类型'),Combo(list(cat.TYPES.items()),kind,render))
    render(kind)
    if prompt:
        mode=Combo([('literal','固定提示词 · 仅填入空白 Codex 输入框'),('dynamic','动态提示词 · 预览后手动复制')],
                   'dynamic' if ident in cfg.get('dynamic_prompts',[]) else 'literal')
        variables=Combo([(v,'{'+v+'}') for v in cat.pad_smart.VARIABLES])
        def insert():
            mode.setCurrentIndex(1)
            d.val.insert('{'+variables.currentData()+'}')
            d.val.setFocus()
        add(d.body,mode,holder,add(row(),(variables,1),btn('插入变量',insert)),
            muted('动态模式只在触发时读取所用变量，不填入草稿或发送。'))
    else:add(d.body,holder,muted(
           '内容仅保存在本机。文本不会自动发送，程序不接受命令行参数。'))
    def validate():
        cat.name_of(label.text())
        val=d.val.text()
        if prompt:
            if not val.strip() or not val.isprintable():raise ValueError(tr('请输入有效的单行提示词'))
        else:cat.validate_payload(d.kind,val)
    d.validate=validate
    if not d.exec():return
    code=('OP:P' if prompt else 'OX:')+ident
    def save():
        new=label.text().strip()
        if prompt:
            cfg['prompts'][ident]=[new,d.val.text()]
            if mode.currentData()=='dynamic':
                if ident not in cfg.setdefault('dynamic_prompts',[]):cfg['dynamic_prompts'].append(ident)
            elif ident in cfg.get('dynamic_prompts',[]):cfg['dynamic_prompts'].remove(ident)
        else:cfg['custom_actions'][ident]=dict(name=new,type=d.kind,value=d.val.text())
        if token:model.update_label(cfg,token,name,new)
    if w.change(save):return code

def edit_action(w,token):
    if token.startswith('OM:'):
        w.macro=token[3:];w.macro_step=0;w.go('macros')
    elif token.startswith(('OX:','OP:P')):new_action(w,'prompt' if token.startswith('OP:P') else 'text',token)

def remove(w,token):
    refs=list(model.references(w.cfg,token))
    if refs:
        w.toast(tr('请先移除关联')+' · '+', '.join(model.title(w.cfg,i)+' / '+k for _,i,k,_ in refs[:4]),True);return
    if not confirm(w,'删除动作','该动作将从库中移除。','删除'):return
    for prefix,name in [('OM:','macros'),('OX:','custom_actions'),('OP:P','prompts')]:
        if token.startswith(prefix):
            def discard():
                ident=token[len(prefix):]
                if name=='prompts' and ident in w.cfg.get('dynamic_prompts',[]):
                    w.cfg['dynamic_prompts'].remove(ident)
                w.cfg[name].pop(ident)
            return w.change(discard)

def library(w):
    import studio_design
    cfg=w.cfg
    def assign(code):
        w.page='design'
        studio_design.assign(w,w.key,code)
        if w.page=='design':w.rebuild()
    def choose(k):
        w.category=k;w.filter_text='';w.rebuild()
    def assistant():
        existing='AI 助手' in pf.names(cfg)
        if not existing:
            if not w.change(lambda:pad_actions.assistant(cfg),False):return
        w.select_app('codex')
        w.select_ring(pf.names(cfg).index('AI 助手'))
    def create():
        menu_at(create_btn,[('自定义动作',lambda:new_action(w),'plus'),
                            ('提示词',lambda:new_action(w,'prompt'),'sparkles'),
                            ('自定义宏',lambda:w.go('macros'),'zap'),
                            ('打开 AI 助手' if 'AI 助手' in pf.names(cfg) else '添加 Codex AI 助手',assistant,'layers')])
    cats=['全部','我的动作','自定义宏','滚轮调节器','提示词','AI 助手','选中文字','剪贴板工具','系统与文件',*cat.GROUPS]
    groups=card(9,4);groups.setFixedWidth(176 if cfg['language']=='zh' else 194)
    for k in cats:
        b=btn(k,lambda k=k:choose(k),kind='nav',height=37);b.setCheckable(True);b.setChecked(k==w.category)
        add(groups,b)
    add(groups,1)
    listing=col(gap=7)
    results=scroll(listing)
    rows=list(entries(cfg,w.direct))
    def fill(text):
        w.filter_text=text
        clear(listing.layout())
        query=text.strip().casefold()
        matches=0
        if w.category=='滚轮调节器':
            add(listing,add(card(),setting('滚轮调节器',btn('滚轮设置',lambda:w.go('settings','wheel'),'sliders'),
                '选择后滚动调节。点击、按 Esc 或停滚 3 秒退出。')))
        if w.category=='AI 助手':
            add(listing,add(card(),setting('Codex',btn('打开 AI 助手' if 'AI 助手' in pf.names(cfg) else '添加 Codex AI 助手',assistant,'layers'),
            '提示词保留已有草稿。需要听写时请在键盘独立宏中绑定「按住听写」。')))
        for token,label,group,slug,detail in rows:
            if w.category!='全部' and group!=w.category:continue
            if query not in ' '.join([label,tr(label),detail,tr(detail),group,tr(group),token]).casefold():continue
            matches+=1
            def options(button,tk=token):
                menu_at(button,[('编辑动作',lambda:edit_action(w,tk),'pencil'),
                                ('删除',lambda:remove(w,tk),'trash')])
            more=None
            if token.startswith(('OM:','OX:','OP:P')):
                more=btn('',symbol='ellipsis',kind='ghost',tip='更多')
                more.clicked.connect(lambda _,b=more,tk=token:options(b,tk))
            desc=tr(detail) or tr(group)
            text=section(label,tr(group) if desc!=tr(group) else '')
            add(listing,add(row((14,9,12,9),12,'card'),IconBox(slug,36),(text,2),
                 (lab(desc,13,'muted',wrap=True),1),more,btn('分配',lambda tk=token:assign(tk),'plus')))
        if not matches:add(listing,add(card(),lab('这里还没有动作',15,'muted'),btn('新建动作',create,'plus')))
        add(listing,1)
    create_btn=btn('新建动作',create,'plus','primary')
    f=find_field('搜索名称、功能或快捷键')
    f.setText(w.filter_text)
    f.textChanged.connect(fill)
    fill(w.filter_text)
    current=tr(model.title(cfg,w.idx))+'   /   '+(tr('按键')+' '+w.key if w.layout_open else tr(studio_design.pair(w)[0]))
    bar=add(row(),(f,1),create_btn)
    dest=add(row((13,4,7,4),8,'well'),lab('分配到',13,'muted'),(lab(current,14,'accent',True,wrap=True),1),
             btn('更改位置',lambda:w.go('design'),'edit','ghost'))
    holder=scroll(groups);holder.setFixedWidth(groups.width()+10)
    return add(col(gap=13),bar,dest,(add(row(gap=10),holder,(results,1)),1))
