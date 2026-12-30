"""Import VIA keyboard definitions and simulate key slots, with no device output."""
import json,math,re
from pathlib import Path
import pad_profiles as pf

def parse(data):
    if len(data)>1500000:raise ValueError('定义文件超过 1.5 MB')
    obj=json.loads(data)
    def number(v):
        if type(v) is int:return v
        if isinstance(v,str):return int(v,16 if v.lower().startswith('0x') else 10)
        raise ValueError('设备标识必须是数值')
    name=obj['name']
    vid,pid=number(obj['vendorId']),number(obj['productId'])
    rows,cols=number(obj['matrix']['rows']),number(obj['matrix']['cols'])
    if not isinstance(name,str) or not 1<=len(name)<=96 or not 1<=vid<=65535 or not 0<=pid<=65535 or not (1<=rows<=64 and 1<=cols<=64):
        raise ValueError('设备标识或矩阵范围无效')
    keys=[];seen=set();encoders=set();y=0
    for row in obj['layouts']['keymap']:
        if not isinstance(row,list):raise ValueError('需要 VIA layouts.keymap 布局')
        x=0;w=h=1
        for item in row:
            if isinstance(item,dict):
                if any(item.get(k) for k in ['r','rx','ry','x2','y2','w2','h2']):
                    raise ValueError('暂不支持旋转或异形键帽')
                x+=float(item.get('x',0));y+=float(item.get('y',0))
                w=float(item.get('w',w));h=float(item.get('h',h))
                if not (0<w<=16 and 0<h<=16 and abs(x)<=256 and abs(y)<=256):raise ValueError('键位几何范围无效')
                continue
            if not isinstance(item,str) or len(item)>512:raise ValueError('键位标签格式错误')
            labels=item.split('\n')
            pos=re.fullmatch(r'(\d+),(\d+)',labels[0].strip())
            knob=next((v.strip() for v in labels if re.fullmatch(r'e\d{1,2}',v.strip())),None)
            opt=next((re.fullmatch(r'\d+,(\d+)',v.strip()) for v in labels[1:] if re.fullmatch(r'\d+,\d+',v.strip())),None)
            if not opt or int(opt[1])==0:
                if not pos and not knob:raise ValueError('缺少矩阵坐标')
                if pos:
                    r,c=int(pos[1]),int(pos[2])
                    if r>=rows or c>=cols or (r,c) in seen:raise ValueError('矩阵坐标越界或重复')
                    seen.add((r,c))
                if knob:encoders.add(knob)
                keys.append(dict(label=(labels[0] if pos else '')+(' '+knob if knob else ''),x=x,y=y,w=w,h=h,switch=bool(pos)))
            x+=w;w=h=1
        y+=1
    if not 1<=len(keys)<=256:raise ValueError('布局需要 1–256 个位置')
    return dict(name=name,vid=vid,pid=pid,rows=rows,cols=cols,keys=keys,encoders=sorted(encoders),bindings={})

def simulate(profile,idx,cfg,layer):
    row=profile['keys'][idx]
    k=profile['bindings'].get(str(idx))
    if not k:return row['label']+'  ·  未绑定'
    if k=='Fn':return 'F13  ·  打开或关闭圆盘'
    if k in ('F19','F20'):return k+'  ·  滚轮'+('向上' if k=='F19' else '向下')
    name,key=cfg['direct'][layer][k]
    code=next(f for f,d in pf.DIRECT.items() if d==k)
    return f'{code}  ·  数字 {k}  ·  宏 {name}   {key}'

def devices():
    import hid
    return {(d['vendor_id'],d['product_id']) for d in hid.enumerate() if d.get('usage_page')==0xff60 and d.get('usage')==0x61}

def editor(parent,cfg,layer):
    from pad_tools import text
    from tkinter import filedialog,ttk
    import tkinter as tk
    from pad_glass import BG,Pill
    w=tk.Frame(parent,bg=BG)
    w.place(x=22,y=58,width=760,height=515)
    def button(w,title,x,y,width,cmd,primary=False):
        Pill(w,title,width,cmd,primary).place(x=x,y=y,width=width,height=34)
    profiles=cfg.get('via',{})
    state={}
    choices=ttk.Combobox(w,state='readonly')
    choices.place(x=21,y=21,width=386,height=34)
    info=text(w,'导入 VIA 键盘定义 JSON，或载入演示布局。',20,68,715)
    canvas=tk.Canvas(w,width=714,height=262,bg='#16171b',highlightthickness=0)
    canvas.place(x=22,y=104)
    for j in range(12):
        x=315+j%4*22
        y=49+j//4*21
        canvas.create_rectangle(x,y,x+16,y+15,outline='#7acef7' if j==5 else '#596573',
            fill='#27506a' if j==5 else '#262b34')
    canvas.create_text(357,143,text='尚未载入键盘布局',font=('Microsoft YaHei UI',-17,'bold'),fill='#ecf2f8')
    canvas.create_text(357,178,text='导入对应设备的 VIA JSON，或先试用演示布局。',font=('Microsoft YaHei UI',-13),fill='#afb3be')
    action=ttk.Combobox(w,state='readonly',values=['未绑定','Fn',*pf.DIGITS,'F19','F20'])
    action.place(x=22,y=388,width=151,height=35);action.current(0)
    result=text(w,'仅模拟，不发送快捷键，不写键盘。',20,443,720)
    text(w,'导入与模拟绑定均存入草稿。仅支持默认布局，不会写入键盘。',20,478,715)
    def draw():
        if not state:return
        profile=profiles[state['id']]
        keys=profile['keys'];canvas.delete('all')
        x0=min(k['x'] for k in keys);y0=min(k['y'] for k in keys)
        width=max(k['x']+k['w'] for k in keys)-x0
        height=max(k['y']+k['h'] for k in keys)-y0
        scale=min(690/width,246/height,97)
        for j,k in enumerate(keys):
            x=(714-width*scale)/2+(k['x']-x0)*scale
            y=(262-height*scale)/2+(k['y']-y0)*scale
            x1=x+k['w']*scale-3;y1=y+k['h']*scale-3
            tag='via'+str(j);binding=profile['bindings'].get(str(j),'')
            canvas.create_rectangle(x,y,x1,y1,fill='#22504c' if j==state['index'] else '#262c33',outline='#63d9c3' if j==state['index'] else '#454952',tags=tag)
            canvas.create_text((x+x1)/2,(y+y1)/2,text=k['label']+('\n'+binding if binding else ''),fill='white',tags=tag)
            canvas.tag_bind(tag,'<Button-1>',lambda e,j=j:select(j))
    def select(j):
        state['index']=j
        profile=profiles[state['id']]
        action.set(profile['bindings'].get(str(j),'未绑定'))
        result.config(text=simulate(profile,j,cfg,layer))
        draw()
    def load(key):
        state['id']=key
        choices.configure(values=[v['name']+'  ·  '+i for i,v in profiles.items()])
        choices.current(list(profiles).index(key))
        p=profiles[key]
        status='演示' if key.startswith('demo') else '发现同 VID/PID 的接口' if (p['vid'],p['pid']) in devices() else '未连接'
        info.config(text=f"{status}    /    {p['rows']} × {p['cols']} 矩阵    /    {len(p['keys'])} 个位置    /    {len(p['encoders'])} 个编码器")
        select(0)
    def ingest(demo=False):
        try:
            path=Path(__file__).with_name('via-demo.json') if demo else filedialog.askopenfilename(parent=w,filetypes=[('VIA JSON','*.json')])
            if not path:return
            with Path(path).open('rb') as f:p=parse(f.read(1500001))
            key=('demo-' if demo else '')+f"{p['vid']:04X}:{p['pid']:04X}"
            if key in profiles and profiles[key]['keys']==p['keys']:p['bindings']=profiles[key]['bindings']
            elif key in profiles:raise ValueError('相同标识已有其他布局，未覆盖')
            profiles[key]=p;cfg['via']=profiles;load(key)
        except (OSError,ValueError,TypeError,AttributeError,KeyError,OverflowError,RecursionError) as e:result.config(text='导入失败 · '+str(e)[:70])
    def bind():
        if not state:return
        profile=profiles[state['id']];j=str(state['index'])
        if action.current()==0:profile['bindings'].pop(j,None)
        else:profile['bindings'][j]=action.get()
        cfg['via']=profiles
        select(int(j))
    choices.bind('<<ComboboxSelected>>',lambda e:load(list(profiles)[choices.current()]))
    button(w,'演示布局',427,21,136,lambda:ingest(True))
    button(w,'导入 VIA JSON',575,21,162,ingest,True)
    button(w,'模拟绑定',184,388,140,bind,True)
    if profiles:load(next(iter(profiles)))
    return w
