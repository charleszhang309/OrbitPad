"""User-triggered, data-only GitHub catalog."""
import json,hashlib,re,copy,queue,threading
from urllib.request import Request,urlopen
import pad_profiles as pf
BASE='https://raw.githubusercontent.com/charleszhang309/kine-bridge-plugins/main/'

def fetch(name):
    with urlopen(Request(BASE+name,headers={'User-Agent':'OrbitPad/0.4','Cache-Control':'no-cache'}),timeout=9) as result:
        if result.url!=BASE+name:raise ValueError('下载地址已改变')
        data=result.read(150001)
        if len(data)>150000:raise ValueError('文件过大')
        return data

def index():
    doc=json.loads(fetch('index.json'))
    if doc['schema']!=1 or not isinstance(doc['packs'],list) or len(doc['packs'])>60:raise ValueError('不支持的目录版本')
    seen=set()
    for item in doc['packs']:
        if not re.fullmatch('[a-z0-9-]{1,36}',item['id']) or item['id'] in seen:raise ValueError('无效的包名')
        if not re.fullmatch('[a-f0-9]{64}',item['sha256']) or type(item['version'])!=int or item['version']<1:raise ValueError('无效的版本或校验值')
        if not isinstance(item['name'],str) or not 1<=len(item['name'])<=48:raise ValueError('无效的名称')
        seen.add(item['id'])
    return doc['packs']

def download(item):
    if not re.fullmatch('[a-z0-9-]{1,36}',item['id']):raise ValueError('包名无效')
    data=fetch('kine-'+item['id']+'.json')
    if hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError('文件校验失败，请稍后刷新目录')
    obj=json.loads(data)
    if set(obj)!={'name','id','color','version','profiles'} or any(obj[k]!=item[k] for k in ('name','id','version')):raise ValueError('元数据不匹配')
    if not re.fullmatch('#[a-fA-F0-9]{6}',obj['color']) or not 1<=len(obj['profiles'])<=24:raise ValueError('配置包无效')
    titles=set()
    for row in obj['profiles']:
        if set(row)!={'title','apps','keys'} or set(row['keys'])!=set(pf.KEYS):raise ValueError('键位定义不完整')
        if not isinstance(row['title'],str) or not 1<=len(row['title'])<=20 or row['title'] in titles:raise ValueError('名称无效')
        titles.add(row['title'])
        if not isinstance(row['apps'],list) or not 1<=len(row['apps'])<=12 or any(app!=pf.app_id(app) for app in row['apps']):raise ValueError('程序名无效')
        for pair in row['keys'].values():
            if not isinstance(pair,list) or len(pair)!=2:raise ValueError('动作无效')
            label,key=pair
            if not isinstance(label,str) or not 1<=len(label.strip())<=12 or len(key)>50 or ('@' in key or '>' in key):raise ValueError('快捷键无效')
            pf.sequence(key)
    return obj

def merge(cfg,pack):
    result=copy.deepcopy(cfg)
    old=next((p for p in result['packs'] if p['id']==pack['id']),None)
    if old is None:pf.install(result,pack,verified=True)
    else:
        if old['version']>=pack['version']:raise ValueError('已经是当前版本或更新版本')
        prev={r['title']:r for r in old['profiles']}
        if set(prev)!={r['title'] for r in pack['profiles']}:raise ValueError('应用列表变更，请先备份再手动重新安装')
        for row in pack['profiles']:
            before=prev[row['title']]
            i=pf.names(result).index(row['title'])
            for section in ('layers','direct'):
                for k,v in result[section][i].items():
                    if k in before['keys'] and v==before['keys'][k]:result[section][i][k]=list(row['keys'][k])
        result['packs'][result['packs'].index(old)]=copy.deepcopy(pack)
    return pf.validate(result)

def online(editor):
    from pad_tools import dialog,text,button
    from tkinter import messagebox
    import tkinter as tk
    w=dialog(editor.w,'OrbitPad   /   GitHub 插件商店','660x550')
    text(w,'charleszhang309 / kine-bridge-plugins     ·     GitHub',21,12,615)
    box=tk.Listbox(w,bg='#20272b',fg='white',font=('Microsoft YaHei UI',-15),bd=0,exportselection=False,selectbackground='#226357')
    box.place(x=23,y=53,width=610,height=114)
    detail=tk.Text(w,bg='#191e22',fg='#d1dce6',font=('Microsoft YaHei UI',-13),wrap='word',bd=0)
    detail.place(x=23,y=184,width=594,height=227)
    scroll=tk.Scrollbar(w,command=detail.yview)
    scroll.place(x=617,y=184,width=16,height=227)
    detail.config(yscrollcommand=scroll.set)
    msg=text(w,'正在获取目录…',22,421,611)
    items=[]
    ready=[]
    def preview(value):
        detail.config(state='normal');detail.delete('1.0','end');detail.insert('end',value);detail.config(state='disabled')
    def clear(event=None):
        ready.clear();preview('选择插件包，点击下载预览。只处理 JSON 快捷键，不执行插件代码。')
    def task(fn,then):
        output=queue.Queue()
        def run():
            try:output.put((True,fn()))
            except Exception as e:output.put((False,str(e)))
        def poll():
            if output.empty():w.after(75,poll);return
            ok,val=output.get()
            box.config(state='normal')
            for b in buttons:b.config(state='normal')
            if not ok:msg.config(text='读取失败 · '+val[:88]);return
            then(val)
        box.config(state='disabled')
        for b in buttons:b.config(state='disabled')
        threading.Thread(target=run,daemon=True).start();poll()
    def refresh(data):
        items[:]=data
        box.delete(0,'end');clear()
        for row in items:
            existing=next((p['version'] for p in editor.d['packs'] if p['id']==row['id']),0)
            status='可安装' if not existing else '可更新' if existing<row['version'] else '已安装'
            box.insert('end',f"  {row['name']}     v{row['version']}     ·     {status}")
        msg.config(text=f'已读取 {len(data)} 个插件包')
    def show(pack):
        ready[:]=[pack]
        preview(chr(10).join(r['title']+'   /   '+', '.join(r['apps'])+chr(10)+'   '.join(k+' '+name+' '+key for k,(name,key) in r['keys'].items())+chr(10) for r in pack['profiles']))
        msg.config(text='SHA-256 校验通过。请检查快捷键，安装仅修改草稿。')
    def get():
        if not box.curselection():return
        row=items[box.curselection()[0]]
        clear();msg.config(text='正在下载 '+row['name'])
        task(lambda:download(row),show)
    def apply():
        if not ready:msg.config(text='请先选择插件包并下载预览');return
        try:editor.d=merge(editor.d,ready[0])
        except ValueError as e:msg.config(text=str(e));return
        w.destroy();editor.page(3)
    def remove():
        if not box.curselection():return
        ident=items[box.curselection()[0]]['id']
        pack=next((p for p in editor.d['packs'] if p['id']==ident),None)
        if pack and messagebox.askyesno('卸载配置包','移除对应的动作、圆盘和规则？',parent=w):
            pf.remove_pack(editor.d,pack)
            editor.layer=0;editor.fill();w.destroy();editor.page(3)
    buttons=[button(w,'检查更新',22,485,130,lambda:task(index,refresh)),button(w,'下载预览',165,485,140,get),button(w,'卸载',318,485,115,remove),button(w,'安装或更新',451,485,182,apply,True)]
    box.bind('<<ListboxSelect>>',clear)
    task(index,refresh)
