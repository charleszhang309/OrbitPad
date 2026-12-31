"""Local, reusable sequences. Recording is opt-in and confined to a focused field."""
import copy
from types import SimpleNamespace
from time import monotonic
from studio_ui import *
from studio_library import value_fields,remove
import studio_schema as model
import studio_apps as apps
import pad_catalog as cat
import pad_runner
import pad_win as win

STEP_TYPES={'key':'快捷键','builtin':'内置动作','delay':'等待',**cat.TYPES}
DEFAULTS={'key':'','builtin':'OD:copy','delay':180,'text':'','url':'https://','app':'','file':''}
def describe(step):
    kind,value=step['type'],step['value']
    if kind=='delay':return f'{value} ms'
    if kind=='builtin':return tr(cat.BUILTINS[value][0])
    return str(value)

def step_form(parent,step,create=False):
    d=Form(parent,'添加步骤' if create else '编辑步骤',488)
    holder=col()
    cache=dict(DEFAULTS)
    cache[step['type']]=step['value']
    def render(kind):
        if hasattr(d,'getter'):cache[d.kind]=d.getter()
        clear(holder.layout());d.kind=kind
        value=cache[kind]
        if kind=='builtin':
            choices=[(code,tr(title)+'    ·    '+tr(group)) for code,(title,_,__,group) in cat.BUILTINS.items() if group!='OrbitPad']
            f=Combo(choices,value)
            d.getter=f.currentData;add(holder,f)
        elif kind=='delay':
            f=QSpinBox();f.setMinimumHeight(38);f.setRange(10,60000);f.setValue(value);f.setSuffix(' ms')
            d.getter=f.value;add(holder,f)
        elif kind=='key':
            f=field(value,'Ctrl+Shift+P')
            recorder=KeyField()
            recorder.recorded.connect(f.setText)
            add(holder,recorder,lab('或手动输入',13,'muted'),f)
            d.getter=f.text
        else:
            content,f=value_fields(d,kind,value);add(holder,content)
            d.getter=f.text
    add(d.body,lab('步骤类型'),Combo(list(STEP_TYPES.items()),step['type'],render),lab('内容'),holder)
    render(step['type'])
    def validate():
        d.saved=dict(type=d.kind,value=cat.validate_payload(d.kind,d.getter()))
    d.validate=validate
    if d.exec():return d.saved

def metadata(w,obj):
    d=Form(w,'宏设置' if obj else '新建宏')
    label=field(obj['name'] if obj else '','宏名称');label.setMaxLength(12)
    opts=[('','所有应用')]+[(app,apps.display(w,app)) for app in apps.sorted_apps(w) if app!=model.GLOBAL]
    if obj and obj.get('app') and obj['app'] not in w.cfg['rules']:opts.append((obj['app'],obj['app']))
    restrict=Combo(opts,obj.get('app','') if obj else '')
    add(d.body,lab('名称'),label,lab('适用范围'),restrict)
    if not obj:
        start=Combo([('key','录入第一个快捷键'),('builtin','从内置动作开始'),('text','从文本开始'),
                  ('sample','示例 · 全选并复制')],'key')
        add(d.body,lab('第一步'),start)
        d.ok.setText(tr('下一步'))
    def check():
        name=cat.name_of(label.text())
        if any(item is not obj and item['name']==name for item in w.cfg['macros'].values()):
            raise ValueError(tr('已有同名宏'))
    d.validate=check
    if not d.exec():return
    name=label.text().strip()
    if not obj:
        kind=start.currentData()
        if kind=='sample':steps=[dict(type='builtin',value='OD:select'),dict(type='builtin',value='OD:copy')]
        else:
            result=step_form(w,dict(type=kind,value=DEFAULTS[kind]),True)
            if not result:return
            steps=[result]
        def create():
            w.macro=cat.new_id();w.macro_step=0
            w.cfg['macros'][w.macro]=dict(name=name,app=restrict.currentData(),steps=steps)
        w.change(create)
    else:
        def apply():
            model.update_label(w.cfg,'OM:'+w.macro,obj['name'],name)
            obj.update(name=name,app=restrict.currentData())
        w.change(apply)

def record(w,steps):
    d=Form(w,'录入快捷键序列',475)
    f=KeyField(capture=True)
    history=[];box=QListWidget();box.setFixedHeight(185)
    timed=Switch(False)
    def push(value):
        if not value:return
        if len(history)+len(steps)>=50:
            d.error.setText(tr('最多 50 步'));d.error.show();return
        history.append((value,monotonic()))
        box.addItem(f'{len(history):02}    '+value)
        box.scrollToBottom()
    def reset():
        history.clear();box.clear();f.clear()
    f.recorded.connect(push)
    add(d.body,muted('仅记录下方录入框中的快捷键，不记录其他窗口的输入。'),
        f,box,setting('保留输入间隔',timed),btn('重新录入',reset,'refresh'))
    def validate():
        plan=[]
        for j,(chord,t) in enumerate(history):
            if j and timed.isChecked():
                plan.append(dict(type='delay',value=clamp(round((t-history[j-1][1])*1000),10,60000)))
            plan.append(dict(type='key',value=chord))
        if not plan:raise ValueError(tr('请先录入快捷键'))
        if len(plan)+len(steps)>50:raise ValueError(tr('最多 50 步'))
        d.plan=plan
    d.validate=validate
    f.setFocus()
    if d.exec():
        def extend():
            steps.extend(d.plan);w.macro_step=len(steps)-1
        w.change(extend)

def export_macro(w):
    p=QFileDialog.getSaveFileName(w,tr('导出宏'),'OrbitPad-macro.json','JSON (*.json)')[0]
    if not p:return
    try:
        model.export_doc(p,dict(format='orbitpad-macro-1',macro=w.cfg['macros'][w.macro]))
        w.toast('已导出宏')
    except (ValueError,OSError) as e:w.toast(str(e),True)

def import_macro(w):
    p=QFileDialog.getOpenFileName(w,tr('导入宏'),'','JSON (*.json)')[0]
    if not p:return
    try:
        doc=model.read_doc(p,512000)
        if not isinstance(doc,dict) or doc.get('format')!='orbitpad-macro-1':raise ValueError(tr('宏格式无效'))
        item=cat.validate_macro(doc['macro'])
        if not review(w,item,'导入宏','导入到草稿'):return
        reserved={a['name'] for a in w.cfg['macros'].values()}
        original=item['name'];n=1
        while item['name'] in reserved:
            n+=1;item['name']=original[:8]+' '+str(n)
        def put():
            w.macro=cat.new_id();w.macro_step=0
            w.cfg['macros'][w.macro]=item
        w.change(put)
    except (OSError,KeyError,ValueError,TypeError,AttributeError,IndexError,RecursionError) as e:w.toast(str(e),True)

def review(w,obj,caption,confirm_text=None,step=None):
    d=Form(w,caption,540)
    text=col()
    add(d.body,add(col(gap=4),lab(obj['name'],14,'text',True,translate=False),lab(obj.get('app') or tr('所有应用'),12,'muted',translate=False)))
    for j,item in enumerate(obj['steps']):
        if step is not None and j!=step:continue
        add(text,add(row((10,8,10,8),9,'well'),lab(str(j+1).zfill(2),12,'accent'),
                      (add(col(gap=4),lab(STEP_TYPES[item['type']],14,'text',True),
                           lab(describe(item),13,'muted',wrap=True,translate=False)),1)))
    view=scroll(text);view.setMinimumHeight(140);view.setMaximumHeight(340)
    add(d.body,view)
    if confirm_text:
        add(d.body,muted('导入只添加到宏库，不会执行或自动绑定。请核对内容和本机路径。' if caption=='导入宏' else
                         '将真实执行。确认后 5 秒内切到目标窗口并保持前台，Esc 可中止。'))
        d.ok.setText(tr(confirm_text).replace('&','&&'))
        d.ok.setDefault(False)
    else:
        d.footer.layout().itemAt(1).widget().hide()
        d.ok.setText(tr('关闭'))
    return d.exec()

class Trial:
    """An explicit test. Require stable foreground, never type into the editor."""
    @property
    def saved_profile(self):
        return self.w.draft.base

    @property
    def paused(self):
        return self.w.ipc is not None and (self.w.ipc/'paused').exists()
    def __init__(self,w,step):
        self.w=w
        self.step=step
        self.cfg=copy.deepcopy(w.cfg)
        self.root=self
        self.router=SimpleNamespace(generation=0)
        self.visible=False;self.busy=False;self.cancelled=False
        self.end=monotonic()+5.
        self.stable=None;self.since=0
        self.token='OM:'+w.macro
    def after(self,ms,fn):
        QTimer.singleShot(ms,lambda:None if self.cancelled else fn())
    def countdown(self):
        if self.cancelled:return
        if self.paused or win.u.GetAsyncKeyState(27)&0x8000:self.cancel();return
        now=monotonic();target=win.foreground()
        if target!=self.stable:self.stable=target;self.since=now
        if now<self.end:
            self.after(40,self.countdown);return
        if not target[0] or target[1]==os.getpid() or now-self.since<1. or not win.exe(target[1]):
            self.finish(False,'目标窗口未就绪，已取消执行');return
        pad_runner.run(self,self.token,target,step=self.step,on_done=self.finish)
    def finish(self,ok,message):
        if self.w.runner is not self:return
        self.w.runner=None;self.cancelled=True
        self.w.toast(message,not ok)
        if self.w.page=='macros':self.w.rebuild()
    def cancel(self):
        if not pad_runner.stop(self):self.finish(False,'已停止执行')

def test(w,step=None):
    if w.runner:w.runner.cancel();return
    try:pad_runner.preview(w.cfg,'OM:'+w.macro,step)
    except ValueError as e:w.toast(str(e),True);return
    if not review(w,w.cfg['macros'][w.macro],'测试宏','开始倒计时',step):return
    w.runner=Trial(w,step)
    w.rebuild()
    w.toast('请在 5 秒内切到测试窗口，按 Esc 取消')
    w.runner.countdown()

def macros(w):
    cfg=w.cfg
    def choose(ident):w.macro=ident;w.macro_step=0;w.rebuild()
    left=card(15,11);left.setFixedWidth(229 if cfg['language']=='zh' else 238)
    add(left,add(row(),title('我的宏'),1,btn('',lambda:import_macro(w),'import','ghost','导入宏',33)),
         btn('新建宏',lambda:metadata(w,None),'plus','primary'))
    listed=col(gap=5)
    for ident,macro in cfg['macros'].items():
        b=btn('  '+macro['name'],lambda i=ident:choose(i),'zap','nav',height=39)
        b.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        b.setCheckable(True);b.setChecked(ident==w.macro)
        b.setToolTip(macro['name'])
        add(listed,b)
    add(listed,1)
    add(left,(scroll(listed),1),line(),muted('宏可以绑定到多个扇区。修改一次，所有关联同步更新。'))
    main=card(19,15)
    if not w.macro:
        def example():
            def create():
                w.macro=cat.new_id();w.macro_step=0
                cfg['macros'][w.macro]=dict(name=tr('全选并复制'),app='',steps=[
                    dict(type='builtin',value='OD:select'),dict(type='builtin',value='OD:copy')])
            w.change(create)
        add(main,1,add(row(),1,IconBox('zap',62),1),add(row(),1,lab('把常用步骤放进一个动作',19,'text',True),1),
            add(row(),1,lab('组合快捷键、文本、等待时间和应用操作',14,'muted'),1),
            add(row(),1,btn('新建宏',lambda:metadata(w,None),'plus','primary'),
                    btn('试用示例',example,'layers'),1),1)
        return add(row(gap=16),left,(main,1))
    obj=cfg['macros'][w.macro]
    steps=obj['steps']
    def move(j,offset):
        def action():
            w.macro_step=j+offset;steps.insert(w.macro_step,steps.pop(j))
        w.change(action)
    def drop(j):w.change(lambda:steps.pop(j))
    def edit(j=None,kind='key'):
        item=step_form(w,steps[j] if j is not None else dict(type=kind,value=DEFAULTS[kind]),j is None)
        if item is None:return
        def action():
            if j is None:
                steps.append(item)
                w.macro_step=len(steps)-1
            else:
                steps[j]=item;w.macro_step=j
        w.change(action)
    def more():
        def duplicate():
            def work():
                item=copy.deepcopy(obj);item['name']=(item['name'][:7]+' '+tr('副本'))[:12]
                w.macro=cat.new_id();cfg['macros'][w.macro]=item
            w.change(work)
        menu_at(options,[('宏设置',lambda:metadata(w,obj),'settings'),('复制宏',duplicate,'copy'),
            ('导出宏',lambda:export_macro(w),'upload'),None,('删除',lambda:remove(w,'OM:'+w.macro),'trash')])
    options=btn('',more,'ellipsis',tip='更多')
    def bind():
        import studio_design
        w.page='design'
        w.direct=False
        w.layout_open=w.idx not in model.app_wheels(w.cfg,w.app)
        if w.key not in model.wheel_keys(w.cfg,w.idx)+'5':w.key='8'
        studio_design.assign(w,w.key,'OM:'+w.macro,as_direct=False)
    name=add(col(gap=4),lab(obj['name'],14,'text',True,translate=False),
             lab(obj.get('app') or tr('所有应用'),12,'muted',translate=False))
    add(main,add(row(gap=11),IconBox('zap',42),(name,1),btn('分配到圆盘',bind,'disc'),options),line())
    def add_step():
        menu_at(step_btn,[(label,lambda kind=key:edit(None,kind),cat.TYPE_ICON[key]) for key,label in STEP_TYPES.items()])
    step_btn=btn('添加步骤',add_step,'plus')
    add(main,add(row(),title('执行步骤'),chip(str(len(steps))+' / 50'),1,
                 btn('录入',lambda:record(w,steps),'circle-dot'),step_btn))
    items=col(gap=7)
    for j,step in enumerate(steps):
        def select(idx=j):
            if w.macro_step!=idx:w.macro_step=idx;w.rebuild()
        up=btn('',lambda j=j:move(j,-1),'up','ghost','上移',31);up.setEnabled(j>0)
        down=btn('',lambda j=j:move(j,1),'down','ghost','下移',31);down.setEnabled(j<len(steps)-1)
        delete=btn('',lambda j=j:drop(j),'trash','ghost','删除',31);delete.setEnabled(len(steps)>1)
        text=describe(step)
        action=btn('  '+text,select,cat.TYPE_ICON[step['type']],'active' if j==w.macro_step else 'flat',text)
        action.setToolTip(text)
        action.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        action.setStyleSheet('text-align:left;padding:0 9px;')
        add(items,add(row((10,8,7,8),5,'well'),lab(str(j+1).zfill(2),12,'accent' if j==w.macro_step else 'muted'),
            (action,1),lab(STEP_TYPES[step['type']],12,'muted'),up,down,
            btn('',lambda j=j:edit(j),'pencil','ghost','编辑步骤',31),delete))
    add(items,1)
    add(main,(scroll(items),1),line(),muted('默认间隔 180 毫秒。切换窗口或按 Esc 会中止执行。'))
    if w.runner:add(main,btn('停止测试',w.runner.cancel,'circle-stop','danger'))
    else:add(main,add(row(),btn('预览',lambda:review(w,obj,'预览宏'),'eye'),1,
             btn('测试选中步骤',lambda:test(w,w.macro_step),'circle-play'),btn('测试全部',lambda:test(w),'play','primary')))
    return add(row(gap=16),left,(main,1))
