"""Import VIA keyboard definitions for the OrbitPad setup wizard."""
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
    if not isinstance(obj,dict) or 'layouts' not in obj:raise ValueError('请导入 VIA 设备定义文件，键位备份不含物理布局')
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
                if knob:
                    if knob in encoders or int(knob[1:])>15:raise ValueError('旋钮重复或越界')
                    encoders.add(knob)
                keys.append(dict(label=(labels[0] if pos else '')+(' '+knob if knob else ''),x=x,y=y,w=w,h=h,switch=bool(pos)))
            x+=w;w=h=1
        y+=1
    if not seen or not 1<=len(keys)<=256:raise ValueError('布局需要 1–256 个位置')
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


def drop_files(w,ingest):
    import ctypes as c,sys
    if sys.platform!='win32':return
    ui=c.windll.comctl32;shell=c.windll.shell32
    ptr=c.c_void_p
    hwnd=ptr(w.winfo_toplevel().winfo_id())
    outer=ptr(c.windll.user32.GetParent(hwnd))
    if outer.value:hwnd=outer
    callback=c.WINFUNCTYPE(c.c_ssize_t,ptr,c.c_uint,ptr,ptr,ptr,ptr)
    ui.DefSubclassProc.restype=c.c_ssize_t
    @callback
    def proc(window,msg,wp,lp,*args):
        if msg==0x233:
            try:
                buf=c.create_unicode_buffer(32768)
                if shell.DragQueryFileW(ptr(wp),0,buf,len(buf)):
                    w.after_idle(ingest,False,buf.value)
            finally:shell.DragFinish(ptr(wp))
            return 0
        return ui.DefSubclassProc(ptr(window),msg,ptr(wp),ptr(lp))
    if ui.SetWindowSubclass(hwnd,proc,99,0):
        shell.DragAcceptFiles(hwnd,1)
        def remove(ev):
            if ev.widget==w:
                shell.DragAcceptFiles(hwnd,0)
                ui.RemoveWindowSubclass(hwnd,proc,99)
        w.bind('<Destroy>',remove,add='+')

def editor(parent,cfg,layer,center):
    import tkinter as tk
    import threading,queue
    from tkinter import filedialog,ttk,messagebox
    import pad_devices as dev
    from pad_tools import text
    from pad_glass import BG,Pill,MINT
    w=tk.Frame(parent,bg=BG)
    w.place(x=22,y=58,width=760,height=515)
    profiles=cfg.get('via',{})
    state={}
    def busy():return getattr(center,'via_busy',False)
    def button(title,x,y,width,cmd,primary=False):
        Pill(w,title,width,lambda:None if busy() else cmd(),primary).place(x=x,y=y,width=width,height=34)
    def combo(x,y,width,values=()):
        box=ttk.Combobox(w,state='readonly',values=values)
        box.place(x=x,y=y,width=width,height=34)
        if values:box.current(0)
        return box
    choices=combo(4,6,320)
    devices_box=combo(333,6,172)
    info=text(w,'拖入 VIA 定义文件，自动生成可编辑的布局。',4,49,755)
    canvas=tk.Canvas(w,width=750,height=229,bg='#191d24',highlightthickness=0)
    canvas.place(x=4,y=80)
    canvas.create_text(375,98,text='拖入键盘定义 JSON',font=('Microsoft YaHei UI',-21,'bold'),fill=MINT)
    canvas.create_text(375,139,text='选择启动键   /   检查选区   /   预览后应用',font=('Microsoft YaHei UI',-14),fill='#b6c7da')
    tool=combo(4,319,156,['选择启动键','编辑选区','指定功能'])
    rolebox=combo(168,319,112,['保留原键',*dev.ROLES])
    gesture=combo(288,319,148,dev.GESTURES)
    level=combo(444,319,102,['层 0'])
    wheel=combo(554,319,200,['保留原旋钮'])
    status=text(w,'导入和保存草稿不会写键盘。设备操作单独确认。',4,364,750)
    detail=text(w,'无滚轮时用 − / + 选择，Enter 确认。除号和乘号换盘，0 选盘。',4,473,750)
    def say(msg):status.configure(text=msg[:96])
    def profile():return profiles[state['id']]
    def base():
        if not state.get('snap'):return None
        prefix=str(level.current())+','
        return {k[len(prefix):]:v for k,v in state['snap']['map'].items() if k.startswith(prefix)}
    def store():
        p=profile()
        p['roles']={str(i):r for i,r in state['roles'].items()}
        p['gesture']=gesture.current()
        cfg['via']=profiles
    def draw():
        p=profile();keys=p['keys'];canvas.delete('all')
        x0=min(k['x'] for k in keys);y0=min(k['y'] for k in keys)
        width=max(k['x']+k['w'] for k in keys)-x0
        height=max(k['y']+k['h'] for k in keys)-y0
        scale=min(732/width,213/height,86)
        codes=base()
        for i,k in enumerate(keys):
            x=(750-width*scale)/2+(k['x']-x0)*scale
            y=(229-height*scale)/2+(k['y']-y0)*scale
            x1=x+k['w']*scale-3;y1=y+k['h']*scale-3
            tag='via'+str(i);role=state['roles'].get(i)
            fill='#235b5b' if role=='启动' else '#304763' if role else '#252c36'
            label=k['label']
            if codes and k['switch']:
                code=codes[dev.pos(k)]
                label=dev.LABEL.get(code,f'{code:04X}')
            canvas.create_rectangle(x,y,x1,y1,fill=fill,outline=MINT if role else '#414957',tags=tag)
            title=(role+'\n' if role else '')+label if scale>=40 else role or label
            canvas.create_text((x+x1)/2,(y+y1)/2,text=title,fill=MINT if role else '#b1bfce',justify='center',
                font=('Microsoft YaHei UI',-max(8,min(14,int(scale/3)))),tags=tag)
            canvas.tag_bind(tag,'<Button-1>',lambda e,i=i:select(i))
            canvas.tag_bind(tag,'<Button-3>',lambda e,i=i:select(i,True))
        info.config(text=f"{p['rows']} × {p['cols']} 矩阵     {len(keys)} 个位置     {len(p['encoders'])} 个旋钮    ·    已选 {len(state['roles'])} 键     右击移除，未选键保持原样")
    def select(i,remove=False):
        if busy():return
        k=profile()['keys'][i]
        if not k['switch']:say('请选择带实体开关的按键');return
        roles=state['roles']
        if remove:r=None
        elif tool.current()==0:r='启动'
        elif tool.current()==1:
            r=None if i in roles else next((x for x in '789456123' if x not in roles.values()),None)
            if r is None and i not in roles:say('九个宏位已满，可用「指定功能」分配导航键');return
        else:r=rolebox.get() if rolebox.current()>0 else None
        old=roles.pop(i,None)
        if r:
            for j,v in list(roles.items()):
                if v==r:
                    roles.pop(j)
                    if old:roles[j]=old
            roles[i]=r
        store();draw()
        say(k['label']+'  ·  '+(r or '保留原键')+'    '+('双击间隔 320 ms，长按 480 ms。' if r=='启动' else '点击「预览」核对全部分配。'))
    def recommend(*_):
        if not state:return
        state['roles']=dev.recommend(profile(),base())
        if wheel.current()>0 and len(state['roles'])>10 and not base():
            state['roles']=dict(list(state['roles'].items())[:10])
        store();draw()
        say('请选择启动键，再用「编辑选区」逐键选择宏区。' if not state['roles'] else '青色为启动键，蓝色为选区。点击任意可用键更改启动位置。')
    def show_active():
        if not state.get('targets'):return False
        uid=state['targets'][devices_box.current()]['id']
        file=dev.folder()/(uid+'.json')
        if not file.exists():return False
        try:
            data=json.loads(file.read_text('utf8'))
            plan=data['plan']
            if profile()['keys']!=data['layout']['keys']:raise ValueError()
            state['roles']={int(i):r for i,r in plan['roles'].items()}
            gesture.current(plan['gesture'])
            level.configure(values=['层 '+str(i) for i in range(data['before']['layers'])])
            level.current(plan['layer'])
            if plan['wheel']:wheel.current(1+profile()['encoders'].index(plan['wheel']))
            draw()
            say('本机已保存此设备的分配。重新配置前请先恢复原键位。' if data['active'] else '发现中断的操作，请先恢复原键位。')
        except Exception:say('设备记录无法匹配，请检查备份及定义文件。')
        return True
    def load(key):
        if busy():return
        state.clear();state.update(id=key,targets=[])
        choices.configure(values=[v['name']+'   '+i for i,v in profiles.items()])
        choices.current(list(profiles).index(key))
        p=profile()
        level.configure(values=['层 0']);level.current(0)
        wheel.configure(values=['保留原旋钮',*['接管旋钮 '+v for v in p['encoders']]])
        wheel.current(0);gesture.current(p.get('gesture',0));tool.current(0)
        state['roles']={int(i):r for i,r in p.get('roles',{}).items()} if 'roles' in p else dev.recommend(p)
        if not key.startswith('demo'):
            try:state['targets']=dev.endpoints(p)
            except (OSError,ImportError):pass
        devices_box.configure(values=['USB  ·  '+d['id'][:8] for d in state['targets']] or ['离线模拟'])
        devices_box.current(0)
        draw()
        detail.config(text=('小键盘  ·  + 移动，Enter 确认，长按 + 换盘，长按 Enter 选盘。' if len(p['keys'])<=9 else '无滚轮时用 − / + 选择，Enter 确认。除号和乘号换盘，0 选盘。'))
        say('请选择启动键，逐键添加宏区。大键盘默认不接管任何键。' if len(p['keys'])>32 else '青色为推荐启动键。请先读取当前键位，再选择启动键和触发方式。')
        show_active()
    def ingest(demo=False,path=None):
        if busy():return
        try:
            path=Path(__file__).with_name('via-demo.json') if demo else path or filedialog.askopenfilename(parent=w,filetypes=[('VIA JSON','*.json')])
            if not path:return
            with Path(path).open('rb') as f:p=parse(f.read(1500001))
            key=('demo-' if demo else '')+f"{p['vid']:04X}:{p['pid']:04X}"
            if key in profiles and profiles[key]['keys']!=p['keys']:raise ValueError('相同标识已有其他布局，未覆盖')
            p['roles']={str(i):r for i,r in dev.recommend(p).items()}
            profiles[key]=p;cfg['via']=profiles;load(key)
        except Exception as e:say('导入失败 · '+str(e))

    def layout():
        return {k:v for k,v in profile().items() if k not in ('roles','gesture','bindings')}
    def operate(mode):
        if not state:say('请先导入设备定义');return
        p=layout()
        uid=state['targets'][devices_box.current()]['id'] if state['targets'] else None
        args={}
        if mode=='preview' and uid and show_active():return
        if mode=='preview':
            try:
                snap=state.get('snap')
                offline=snap is None
                if offline:
                    m={'0,'+dev.pos(k):4 for k in p['keys'] if k['switch']}
                    for i,r in state['roles'].items():
                        m['0,'+dev.pos(p['keys'][i])]=next((k for k,v in dev.NAV.items() if v==r),4)
                    for e in p['encoders']:
                        for d in range(2):m[f'0,{e},{d}']=0
                    snap=dict(layers=1,map=m)
                wheel_index=wheel.current()
                selected=p['encoders'][wheel_index-1] if wheel_index else None
                plan=dev.compile_plan(p,state['roles'],snap,gesture.current(),selected,level.current())
                rows=[f"{a}    {snap['map'][a]:04X} → F{c-91}    {plan['bindings']['F'+str(c-91)][0]}" for a,c in plan['changes'].items()]
                msg=gesture.get()+'   ·   '+str(len(rows))+' 项改动\n'+'\n'.join(rows)
                if plan['native']:msg+='\n盘内导航，保留原键    '+'  '.join(plan['native'])
                if offline:
                    messagebox.showinfo('离线模拟 · 虚拟键码',msg+'\n\n读取实机键位后才能应用。',parent=w)
                    return
                if not uid or uid!=state.get('read_id'):raise ValueError('目标发生变化，请重新读取')
                msg+=f"\n\n{p['name']}  USB {uid[:8]}   ·   请确认实物与默认布局一致。\n将备份并写入所选层。退出软件后改键仍保留，换电脑前请恢复。"
                if not messagebox.askyesno('确认写入选定设备',msg,parent=w,default='no'):return
                args=dict(snap=snap,plan=plan)
            except Exception as e:say(str(e));return
        if not uid:say('没有匹配的 USB 设备，请检查连接后刷新。');return
        if mode=='restore':
            if not (dev.folder()/(uid+'.json')).exists():
                say('此设备没有待恢复的 OrbitPad 备份。');return
            if not messagebox.askyesno('恢复原键位',f'将设备 {uid[:8]} 恢复到 OrbitPad 接管前的键位？',parent=w,default='no'):return
            args=dict(restore=True)
        center.via_busy=True
        for b in boxes:b.configure(state='disabled')
        say('正在校验 USB 设备，请保持连接…')
        q=queue.Queue()
        def run():
            try:q.put((dev.operate(p,uid,**args),None))
            except Exception as err:q.put((None,err))
        def done():
            if q.empty():w.after(60,done);return
            result,error=q.get()
            center.via_busy=False
            for b in boxes:b.configure(state='readonly')
            center.reload_routes()
            load(state['id'])
            devices_box.current(next((i for i,d in enumerate(state['targets']) if d['id']==uid),0))
            show_active()
            if error:say('未完成 · '+str(error));return
            if mode=='read':
                state.update(snap=result,read_id=uid)
                level.configure(values=['层 '+str(i) for i in range(result['layers'])]);level.current(0)
                if show_active():return
                recommend()
                say(f"已读取 {result['layers']} 层 · 请选择实际使用层和启动键，点击预览确认。")
            else:say('已通过全量读回，'+('原键位已恢复。' if mode=='restore' else '设备配置已立即生效。'))
        threading.Thread(target=run,daemon=False).start()
        w.after(60,done)
    boxes=[choices,devices_box,tool,rolebox,gesture,level,wheel]
    choices.bind('<<ComboboxSelected>>',lambda e:load(list(profiles)[choices.current()]))
    def reset_target(e):
        if state:
            state.pop('snap',None);state.pop('read_id',None)
            level.configure(values=['层 0']);level.current(0)
            wheel.current(0);gesture.current(0);recommend()
            if not show_active():say('已切换设备，请重新读取。')
    devices_box.bind('<<ComboboxSelected>>',reset_target)
    level.bind('<<ComboboxSelected>>',recommend)
    gesture.bind('<<ComboboxSelected>>',lambda e:store() if state else None)
    def adjust_wheel(e):
        if not state:return
        roles=state['roles']
        if wheel.current()>0 and len(roles)==12 and list(roles.values())[-2:]==['-','+']:
            state['roles']=dict(list(roles.items())[:10])
            store();draw();say('旋钮已替代上一个和下一个选项键，腾出两个独立键码。')
    wheel.bind('<<ComboboxSelected>>',adjust_wheel)
    rolebox.bind('<<ComboboxSelected>>',lambda e:tool.current(2))
    button('演示布局',514,6,104,lambda:ingest(True))
    button('导入 JSON',627,6,127,ingest,True)
    button('刷新',4,421,81,lambda:load(state['id']) if state else None)
    button('读取键位',94,421,114,lambda:operate('read'))
    button('推荐',217,421,83,recommend)
    def clear():
        if state:
            state['roles']={};store();draw();say('选区已清空，请指定启动键。')
    button('清空选区',309,421,110,clear)
    button('恢复原键位',428,421,132,lambda:operate('restore'))
    button('预览并应用',569,421,185,lambda:operate('preview'),True)
    for file in dev.folder().glob('*.json'):
        try:
            p=json.loads(file.read_text('utf8'))['layout']
            profiles.setdefault(f"{p['vid']:04X}:{p['pid']:04X}",dict(p,bindings={}))
        except (ValueError,OSError,KeyError,TypeError):pass
    if profiles:load(next(iter(profiles)))
    drop_files(w,ingest)
    return w
