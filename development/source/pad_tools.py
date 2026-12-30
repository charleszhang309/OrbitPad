import tkinter as tk
from tkinter import ttk,messagebox
import pad_profiles as pf
from pad_glass import BG,PANEL,TEXT,SUB,MINT,Pill,card,label
FONT='Microsoft YaHei UI'

def dialog(parent,title,size):
    w=tk.Toplevel(parent,bg=BG)
    w.title(title)
    w.transient(parent)
    w.geometry(size)
    w.grab_set()
    w.bind('<Escape>',lambda e:w.destroy())
    return w

def text(w,label,x,y,width=510):
    a=tk.Label(w,text=label,bg=BG,fg=SUB,font=(FONT,-14),anchor='w',justify='left',wraplength=width)
    a.place(x=x,y=y,width=width)
    return a

def button(w,label,x,y,width,cmd,main=False):
    b=tk.Button(w,text=label,command=cmd,bg=MINT if main else PANEL,fg=BG if main else TEXT,relief='flat',bd=0,cursor='hand2',font=(FONT,-14))
    b.place(x=x,y=y,width=width,height=34)
    return b

def timeline(parent,var):
    steps=[x.strip() for x in var.get().split('>') if x.strip()]
    w=dialog(parent,'OrbitPad   /   宏步骤','568x485')
    text(w,'拖动步骤可排序。每步的延迟用于等待下一步，最后一步不等待。',20,16)
    box=tk.Listbox(w,font=(FONT,-16),fg=TEXT,bg=PANEL,selectbackground='#205752',bd=0,highlightthickness=0,exportselection=False,activestyle='none')
    box.place(x=22,y=60,width=522,height=177)
    combo=tk.StringVar(w)
    delay=tk.StringVar(w,'180')
    field=tk.Entry(w,textvariable=combo,font=(FONT,-16),bg=PANEL,fg=TEXT,insertbackground=MINT,relief='flat')
    field.place(x=22,y=255,width=207,height=34)
    tk.Spinbox(w,from_=20,to=5000,increment=20,textvariable=delay,font=(FONT,-14),relief='flat').place(x=353,y=255,width=114,height=34)
    text(w,'毫秒',477,259,67)
    msg=text(w,'点击录制，然后按一组快捷键。最多 6 步。',20,355)
    def selected(event=None):
        if not box.curselection():return
        token=steps[box.curselection()[0]]
        name,_,ms=token.partition('@')
        combo.set(name);delay.set(ms or '180')
    def refresh(index=0):
        box.delete(0,'end')
        for i,item in enumerate(steps):
            key,_,ms=item.partition('@')
            box.insert('end',f"  {i+1:02}     {key}     ·     "+((ms or '180')+' ms' if i+1<len(steps) else '结束'))
        if steps:
            box.selection_set(min(index,len(steps)-1));selected()
    def drag(event):
        if not box.curselection():return 'break'
        old=box.curselection()[0];new=box.nearest(event.y)
        if old!=new:steps.insert(new,steps.pop(old));refresh(new)
        return 'break'
    def change(op):
        index=box.curselection()[0] if box.curselection() else None
        if op=='del':
            if index is not None:steps.pop(index);refresh()
            return
        try:
            if '>' in combo.get() or '@' in combo.get():raise ValueError('一次只编辑一步')
            token=pf.sequence(combo.get()+'@'+delay.get())[0]
            if op=='add':
                if len(steps)>=6:raise ValueError('最多 6 步')
                steps.append(token);index=len(steps)-1
            elif index is not None:steps[index]=token
            else:raise ValueError('请先添加一步')
            refresh(index);msg.config(text='已更新，点击完成将步骤写回草稿。')
        except ValueError as e:msg.config(text=str(e))
    def record():
        rec.focus_set()
        rec.config(text='按快捷键…',bg=MINT,fg=BG)
        def stop(event=None):
            rec.unbind('<KeyPress>');rec.config(text='录制',bg=PANEL,fg=TEXT)
        def capture(ev):
            if ev.keycode in (16,17,18,160,161,162,163,164,165):return 'break'
            if ev.keycode==27:stop();return 'break'
            mods=[name for bit,name in [(4,'Ctrl'),(0x20000,'Alt'),(1,'Shift')] if ev.state&bit]
            key=next((name for name,v in pf.VK.items() if v==ev.keycode),'')
            try:
                if not key:raise ValueError('不支持这个按键')
                combo.set(pf.sequence('+'.join(mods+[key]))[0])
                msg.config(text='已录入，点添加或替换应用这一步。')
            except ValueError as e:msg.config(text=str(e))
            stop();return 'break'
        rec.bind('<KeyPress>',capture)
        rec.bind('<FocusOut>',stop)
    rec=button(w,'录制',239,255,96,record)
    for i,(label,op) in enumerate([('添加','add'),('替换','edit'),('删除','del')]):
        button(w,label,22+i*110,305,100,lambda op=op:change(op))
    def finish():
        try:var.set(' > '.join(pf.sequence(' > '.join(steps))))
        except ValueError as e:msg.config(text=str(e));return
        w.destroy()
    box.bind('<<ListboxSelect>>',selected)
    box.bind('<B1-Motion>',drag)
    button(w,'取消',322,425,104,w.destroy)
    button(w,'完成',438,425,106,finish,True)
    refresh()
    return w

def encoder(parent,cfg,current):
    w=card(parent,26,78,750,436)
    label(w,18,15,'应用与预设',16,TEXT,True)
    label(w,18,45,'只在圆盘关闭时生效。未配置的应用使用系统音量。')
    rules=cfg['wheels']
    presets={'系统音量':['音量','音量'],'Photoshop 笔刷':[']','['],'Premiere 时间轴':['Right','Left'],'浏览器切换标签':['Ctrl+Shift+Tab','Ctrl+Tab'],'页面滚动':['Up','Down'],'禁用':['禁用','禁用']}
    app=ttk.Combobox(w,values=sorted(set(cfg['rules'])|set(rules)|{'photoshop','adobe premiere pro',current}))
    app.place(x=20,y=88,width=333,height=38);app.set(current)
    preset=ttk.Combobox(w,state='readonly',values=list(presets))
    preset.place(x=370,y=88,width=345,height=38);preset.set('选择预设')
    entries=[]
    for i,title in enumerate(['向上滚动','向下滚动']):
        tk.Label(w,text=('↑    ' if i==0 else '↓    ')+title,bg=w['bg'],fg=TEXT,font=(FONT,-15)).place(x=20,y=167+60*i)
        e=ttk.Entry(w,font=(FONT,-16))
        e.place(x=157,y=160+60*i,width=558,height=37)
        entries.append(e)
    def fill(pair):
        for e,a in zip(entries,pair):e.delete(0,'end');e.insert(0,a)
    def load(event=None):
        fill(rules.get(app.get().lower().removesuffix('.exe'),presets['系统音量']))
        preset.set('选择预设')
    load()
    app.bind('<<ComboboxSelected>>',load)
    preset.bind('<<ComboboxSelected>>',lambda e:fill(presets[preset.get()]))
    msg=label(w,18,286,'可填写快捷键、音量或禁用。选择系统音量并更新即可移除该应用的自定义规则。')
    def apply():
        try:
            name=pf.app_id(app.get())
            pair=[pf.wheel_key(e.get().strip()) for e in entries]
        except ValueError as e:msg.config(text=str(e));return
        if pair==presets['系统音量']:rules.pop(name,None)
        else:rules[name]=pair
        msg.configure(text=name+' 的滚轮规则已更新，点击「保存并应用」生效。',fg=MINT)
        app.configure(values=sorted(set(app['values'])|set(rules)))
    Pill(w,'重置为音量',132,lambda:fill(presets['系统音量'])).place(x=427,y=359,width=132,height=35)
    Pill(w,'更新规则',144,apply,True).place(x=571,y=359,width=144,height=35)
    return w
