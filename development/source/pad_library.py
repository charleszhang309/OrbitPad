"""Inline action library. Changes belong to the editor draft."""
import tkinter as tk
from tkinter import ttk
from pad_glass import card,label,Pill,MINT,PANEL,TEXT,SUB
import pad_profiles as pf
import pad_actions as actions

def library(editor,parent):
    cfg=editor.d
    prompts=actions.setup(cfg)
    status=label(parent,26,531,'更改保存在草稿中，点击右下角「保存并应用」生效。')
    def say(msg,bad=False):status.configure(text=msg,fg='#ffac92' if bad else MINT)
    def button(p,x,y,width,title,cmd,primary=False):
        Pill(p,title,width,cmd,primary).place(x=x,y=y,width=width,height=34)
    def combo(p,x,y,width,values):
        box=ttk.Combobox(p,state='readonly',values=values)
        box.place(x=x,y=y,width=width,height=34)
        if values:box.current(0)
        return box
    def refresh():
        editor.fill()
        editor.page(8)
    def create():
        try:i=actions.assistant(cfg)
        except ValueError as err:say(str(err),True);return
        editor.layer=i;editor.key='5';editor.tab='direct'
        refresh()
    label(parent,128,23,'快捷操作与组合键',14)
    if 'AI 助手' not in pf.names(cfg):button(parent,600,14,176,'添加 Codex AI 助手',create)
    else:label(parent,594,24,'✓   已添加 AI 助手层',14,MINT,True)
    a=card(parent,24,64,365,454)
    b=card(parent,401,64,376,454)
    label(a,15,11,'动作分配',17,TEXT,True)
    label(a,15,48,'使用位置',13)
    tab=combo(a,15,76,183,['独立宏','圆盘动作'])
    tab.current(int(editor.tab=='layers'))
    key=combo(a,206,76,130,[])
    layer=combo(a,15,121,321,pf.names(cfg))
    layer.current(editor.layer)
    label(a,15,168,'选择动作',13)
    act=combo(a,15,195,321,[])
    cur=label(a,15,241,'',13,MINT)
    desc=label(a,15,274,'',13)
    desc.configure(wraplength=310,justify='left')
    def choices():
        return actions.catalog(cfg,not tab.current())
    def dest():
        return cfg['layers' if tab.current() else 'direct'][layer.current()]
    def hint(e=None):
        if act.current()<0:return
        code=list(choices())[act.current()]
        helptext='仅在 Codex 桌面端执行。'
        if code.startswith('OP:L'):helptext='单击保留原动作，约 350 毫秒后执行。按住临时切层，双击锁定，再单击解锁。切换窗口自动解锁。'
        elif code=='OP:voice':helptext='只用于独立宏。按住开始 Codex 听写，松开请求转写。请先清空输入框。'
        elif code.startswith('OP:P') or code=='OP:skill':helptext='仅填入空白的 Codex 输入框。保留已有草稿，不自动发送。'
        elif code in ('OP:paste','OP:capture'):helptext='可在其他应用中使用。粘贴使用当前剪贴板内容。'
        desc.configure(text=helptext)
    def sync(e=None):
        slots=list(pf.KEYS if tab.current() else pf.DIGITS)
        previous=key.get() or editor.key
        key.configure(values=slots)
        key.set(previous if previous in slots else slots[0])
        name,value=dest()[key.get()]
        backup=cfg.get('layer_taps',{}).get(layer.get()+'|'+key.get()) if not tab.current() else None
        cur.configure(text='当前   ·   '+name+('   /   单击 '+backup[0] if backup and value.startswith('OP:L') else ''))
        items=choices()
        act.configure(values=[('提示词   /   ' if k.startswith('OP:P') else '')+v for k,v in items.items()])
        act.current(list(items).index(value) if value in items else 0)
        hint()
    def bind():
        k=key.get()
        items=choices();code=list(items)[act.current()]
        if code=='OP:L'+pf.names(cfg)[layer.current()]:say('请选择其他目标层',True);return
        name=items[code][:12]
        try:actions.assign(cfg,'layers' if tab.current() else 'direct',layer.current(),k,name,code)
        except ValueError as err:say(str(err),True);return
        editor.fill()
        sync()
        say(f'已分配到 {layer.get()}   ·   {tab.get()}   ·   {k}    →    {name}')
    for box in [tab,key,layer]:box.bind('<<ComboboxSelected>>',sync)
    act.bind('<<ComboboxSelected>>',hint)
    def undo_layer():
        k=key.get()
        old=cfg.get('layer_taps',{}).get(layer.get()+'|'+k)
        if tab.current() or not old or not dest()[k][1].startswith('OP:L'):
            say('请先选择已绑定切层的独立宏键',True);return
        actions.assign(cfg,'direct',layer.current(),k,*old)
        editor.fill();sync();say('已恢复单击原动作')
    button(a,15,385,128,'解除组合键',undo_layer)
    button(a,151,385,185,'分配动作',bind,True)
    label(b,15,11,'提示词',17,TEXT,True)
    label(b,15,48,'本地保存   ·   仅填入草稿',13)
    pick=combo(b,15,76,238,[])
    label(b,15,121,'名称',13)
    title=tk.StringVar()
    tk.Entry(b,textvariable=title,font=('Microsoft YaHei UI',-14),bg=PANEL,fg=TEXT,relief='flat',insertbackground=MINT).place(x=15,y=149,width=333,height=33)
    label(b,15,196,'正文   ·   单行，最多 2000 字',13)
    body=tk.Text(b,wrap='char',font=('Microsoft YaHei UI',-14),bg=PANEL,fg=TEXT,relief='flat',insertbackground=MINT,padx=9,pady=8,undo=True)
    body.place(x=15,y=224,width=333,height=138)
    editing=[None]
    def load(k):
        editing[0]=k
        pick.configure(values=[v[0] for v in prompts.values()])
        pick.set('')
        if k is not None:pick.current(list(prompts).index(k))
        name,text=prompts.get(k,('',''))
        title.set(name);body.delete('1.0','end');body.insert('1.0',text)
        body.edit_reset()
    def references(code):
        return [row for group in [*cfg['direct'],*cfg['layers'],cfg.get('layer_taps',{})] for row in group.values() if row[1]==code]
    def save():
        k=editing[0] or str(max([3]+[int(i) for i in prompts])+1)
        pair=[title.get().strip(),body.get('1.0','end-1c').strip()]
        if any(v[0]==pair[0] and i!=k for i,v in prompts.items()):say('提示词名称已使用',True);return
        try:actions.setup({'prompts':prompts|{k:pair}})
        except ValueError as err:say(str(err),True);return
        for row in references('OP:P'+k):
            if row[0]==prompts[k][0]:row[0]=pair[0]
        prompts[k]=pair
        editor.fill();load(k);sync()
        act.current(list(choices()).index('OP:P'+k));hint()
        say('已更新提示词草稿。选择左侧键位并分配动作，最后保存并应用。')
    def remove():
        k=editing[0]
        if not k:return
        if references('OP:P'+k):say('请先解除这条提示词的所有绑定',True);return
        del prompts[k];load(next(iter(prompts),None));sync();say('已从草稿移除')
    pick.bind('<<ComboboxSelected>>',lambda e:load(list(prompts)[pick.current()]))
    button(b,261,76,87,'新建',lambda:load(None))
    button(b,15,385,101,'移除',remove)
    button(b,125,385,223,'更新提示词草稿',save,True)
    load(next(iter(prompts),None));sync()
