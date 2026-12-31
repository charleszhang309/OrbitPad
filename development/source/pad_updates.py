"""User-initiated GitHub Releases updates. No shell command from the feed."""
import hashlib,json,os,queue,re,subprocess,sys,tempfile,threading,webbrowser,zipfile
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from uuid import uuid4

VERSION='0.5.0'
NEXT_VERSION=''
PENDING=[]
NOTES=[
    '新增滚轮调节器，支持系统音量、应用缩放及最多 12 个自定义调节器。',
    '可添加最多 8 个鼠标触发器，分别选择应用、圆盘和打开方式。侧键和中键可保留短按原功能。',
    '新手引导支持录入按键、选择应用和模拟练习。',
    '自动保留最近 10 份旧配置，可预览并恢复到草稿。',
    '可排除指定应用、手动暂停快捷操作或在全屏时自动暂停。',
    '修复设备重连后误触发和小屏幕圆盘裁切，更新时等控制中心就绪再切换版本。',
]
REPO='charleszhang309/OrbitPad'
HOME='https://github.com/'+REPO
API='https://api.github.com/repos/'+REPO+'/releases/latest'
ASSET='OrbitPad-windows-x64.zip'

def version(v):
    if not isinstance(v,str) or not re.fullmatch(r'v?\d{1,5}\.\d{1,5}\.\d{1,5}',v):raise ValueError('版本号无效')
    return tuple(map(int,v.lstrip('v').split('.')))

def release(doc):
    tag=doc['tag_name']
    if doc.get('draft') or doc.get('prerelease') or version(tag)<=version(VERSION):return None
    target=HOME+'/releases/download/'+tag+'/'+ASSET
    asset=next((a for a in doc['assets'] if a['name']==ASSET),{})
    digest=asset.get('digest') or ''
    if asset.get('browser_download_url')!=target or not re.fullmatch('sha256:[a-f0-9]{64}',digest):
        raise ValueError('此版本缺少可信下载地址或 SHA-256')
    if not 0<asset['size']<=120*1024**2:raise ValueError('更新包大小异常')
    return tag.lstrip('v'),target,digest[7:],asset['size']

def latest():
    from urllib.error import URLError
    # The manifest is a release asset with the same strict repository and digest checks.
    manifest=HOME+'/releases/latest/download/orbitpad-update.json'
    for url in (API,manifest):
        try:
            req=Request(url,headers={'User-Agent':'OrbitPad/'+VERSION,'Cache-Control':'no-cache'})
            with urlopen(req,timeout=12) as r:
                final=urlsplit(r.geturl())
                if final.scheme!='https' or final.hostname not in ('api.github.com','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
                    raise ValueError('发布仓库地址已改变')
                return release(json.loads(r.read(1024*1024)))
        except (URLError,TimeoutError):
            if url==manifest:raise

def unpack(archive,folder):
    with zipfile.ZipFile(archive) as z:
        items=z.infolist()
        if len(items)>10000 or sum(i.file_size for i in items)>450*1024**2:raise ValueError('解压大小异常')
        seen=set()
        for item in items:
            name=item.filename
            parts=name.rstrip('/').split('/')
            if (parts[0]!='OrbitPad' or any(not p or p.endswith((' ','.')) for p in parts)
                or ':' in name or '\\' in name or name.lower() in seen or (item.external_attr>>16)&0o170000==0o120000):
                raise ValueError('更新包路径无效')
            seen.add(name.lower())
        if 'OrbitPad/OrbitPad.exe' not in z.namelist():raise ValueError('缺少应用程序')
        z.extractall(folder)

def exe(root,v):
    version(v)
    return root/'versions'/v/'OrbitPad'/'OrbitPad.exe'

def active_stamp(root,v):
    """Identify the original redirect without changing it during a trial launch."""
    version(v)
    try:raw=(root/'data/active-version').read_bytes()
    except FileNotFoundError:return 'absent'
    if version(raw.decode('ascii').strip())>=version(v):
        raise ValueError('更新未完成，当前版本已保留。')
    return hashlib.sha256(raw).hexdigest()

def stage(root,info):
    v,url,digest,size=info
    active_stamp(root,v)
    base=root/'versions'
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        tmp=Path(tmp)
        archive=tmp/'app.zip'
        h=hashlib.sha256()
        with urlopen(Request(url,headers={'User-Agent':'OrbitPad/'+VERSION}),timeout=35) as r,archive.open('wb') as out:
            dest=urlsplit(r.geturl())
            if dest.scheme!='https' or dest.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
                raise ValueError('下载来源不匹配')
            while chunk:=r.read(262144):
                if out.tell()+len(chunk)>size:raise ValueError('下载超出预期大小')
                h.update(chunk)
                out.write(chunk)
        if archive.stat().st_size!=size or h.hexdigest()!=digest:raise ValueError('校验失败，继续使用当前版本')
        unpack(archive,tmp/'new')
        active_stamp(root,v)
        target=base/v
        if target.exists():
            # Never place the previous copy inside the temporary directory until
            # the replacement succeeds. Even a failed restore leaves it recoverable.
            previous=base/('previous-'+uuid4().hex)
            target.rename(previous)
            try:(tmp/'new').rename(target)
            except OSError:
                previous.rename(target)
                raise
            previous.rename(tmp/'previous')
        else:(tmp/'new').rename(target)
    return v

def launch(root,v,*,trial=False):
    program=exe(root,v)
    if not program.is_file() or version(v)<=version(VERSION):return False
    args=[str(program),'--edit','--updated']
    if root.name.lower()=='kinebridge03':args.append('--legacy-data')
    if trial:args.append('--orbitpad-trial='+active_stamp(root,v))
    subprocess.Popen(args,cwd=program.parent,env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1'))
    return True

def trial_flag():
    return next((a for a in sys.argv if a.startswith('--orbitpad-trial=')),None)

def abandon_trial():
    sys.argv[:]=[a for a in sys.argv if not a.startswith('--orbitpad-trial=')]

def confirm_startup(root):
    """Commit a staged build only after its host receives the editor handshake."""
    flag=trial_flag()
    if flag is None:return False
    abandon_trial()
    if ('--updated' not in sys.argv or not getattr(sys,'frozen',False)
            or exe(root,VERSION).resolve()!=Path(sys.executable).resolve()
            or active_stamp(root,VERSION)!=flag.partition('=')[2]):
        raise ValueError('更新未完成，当前版本已保留。')
    live=root/'data/active-version'
    tmp=live.with_name('active-'+uuid4().hex+'.tmp')
    try:
        tmp.write_text(VERSION,encoding='ascii')
        tmp.replace(live)
    finally:tmp.unlink(missing_ok=True)
    return True

def redirect(root):
    if '--rollback' in sys.argv:return False
    try:return launch(root,(root/'data/active-version').read_text(encoding='ascii').strip())
    except (OSError,ValueError):return False

def activate(editor,v):
    import pad_profiles as pf
    import tkinter.messagebox as mb
    root=pf.ROOT
    if not mb.askokcancel('OrbitPad','新版已校验。保存草稿并重启到 '+v+'？取消后可稍后继续。',parent=editor.w):return
    editor.save()
    if editor.c.editor:return
    try:
        if not launch(root,v,trial=True):raise OSError('找不到已校验的新版本')
    except (OSError,ValueError) as err:
        editor.c.notice(str(err))
        return
    editor.c.quit()

def backdrop():
    from PIL import Image,ImageDraw
    import math
    im=Image.new('RGB',(840,294))
    g=ImageDraw.Draw(im)
    for x in range(840):
        t=x/839
        g.line((x,0,x,294),fill=(37+int(7*t),38+int(14*t),43+int(43*t)))
    for i in range(38):
        x=120+(i*223)%717
        y=14+(i*57)%182
        g.ellipse((x,y,x+2,y+2),fill='#b1dbff')
    for r in range(88,0,-1):
        g.ellipse((565-r,149-r,565+r,149+r),fill=(60+r//2,122+r,207+r//2))
    for j in range(9):
        pts=[]
        for x in range(2,842,3):
            y=186+j*11+(18+j*3)*math.sin(x/87+j*.12)
            pts.append((x,y))
        g.polygon(pts+[(840,294),(0,294)],fill=(34-j,67-4*j,104-5*j))
        g.line(pts,fill=(88-j*5,171-j*11,221-j*9),width=2)
    for x in range(190):
        g.line((x,0,x,294),fill=tuple(int(a+(b-a)*x/190) for a,b in zip((37,38,43),im.getpixel((x,142)))))
    return im.resize((420,147),Image.Resampling.LANCZOS)

def about(editor,f):
    import tkinter as tk
    from PIL import ImageTk,Image
    from pad_glass import label,card,Pill,MINT,TEXT,SUB,CARD
    top=card(f,26,74,749,163)
    def picture(parent,image,x,y):
        photo=ImageTk.PhotoImage(image)
        w=tk.Label(parent,image=photo,bg=CARD,bd=0)
        w.photo=photo
        w.place(x=x,y=y)
    picture(top,backdrop(),315,2)
    with Image.open(Path(__file__).with_name('kine.ico')) as icon:
        picture(top,icon.resize((70,70),Image.Resampling.LANCZOS),17,16)
    label(top,100,15,'OrbitPad',23,TEXT,True)
    label(top,222,24,'v'+VERSION,13,MINT)
    label(top,100,55,'Windows 10 / 11    ·    x64',13)
    state=label(f,26,531,'仅在点击更新时连接 GitHub。更新前会校验 SHA-256。',13)
    def check():
        import pad_profiles as pf
        if getattr(editor,'updating',False):return
        editor.updating=True
        btn.configure(state='disabled')
        state.configure(text='正在检查 GitHub 正式版…',fg=MINT)
        result=queue.Queue()
        def work():
            try:
                info=latest()
                if info and getattr(editor,'staged',None)!=info[0]:
                    result.put(('status','正在下载并校验 v'+info[0]+' …'))
                    stage(pf.ROOT,info)
                result.put(('done',info[0] if info else None))
            except Exception as err:result.put(('error',str(err)))
        def poll():
            try:kind,data=result.get_nowait()
            except queue.Empty:
                editor.c.root.after(120,poll)
                return
            if kind=='status':
                if state.winfo_exists():state.configure(text=data)
                editor.c.root.after(120,poll)
                return
            editor.updating=False
            if kind=='done' and data:editor.staged=data
            if not state.winfo_exists():return
            btn.configure(state='normal')
            if kind=='error':state.configure(text='更新未完成，当前版本已保留。'+data[:58],fg='#ffb997')
            elif data:activate(editor,data)
            else:state.configure(text='已是最新正式版  ·  v'+VERSION,fg=MINT)
        threading.Thread(target=work,daemon=True).start()
        poll()
    btn=Pill(top,'一键更新',123,check,True)
    btn.place(x=19,y=99,width=123,height=35)
    def link(parent,title,x,y,w,url):
        Pill(parent,title,w,lambda:webbrowser.open(url)).place(x=x,y=y,width=w,height=34)
    link(top,'所有版本  ↗',155,99,124,HOME+'/releases')
    change=card(f,26,251,749,150)
    label(change,12,6,'本版更新',16,TEXT,True)
    for j,line in enumerate(NOTES):label(change,13,39+29*j,'•   '+line,13)
    links=card(f,26,415,749,92)
    label(links,13,8,'GitHub 仓库',15,TEXT,True)
    address=label(links,13,37,HOME,13,MINT)
    address.configure(cursor='hand2')
    address.bind('<Button-1>',lambda e:webbrowser.open(HOME))
    link(links,'查看源码  ↗',452,22,122,HOME)
    link(links,'问题反馈  ↗',590,22,128,HOME+'/issues/new')
