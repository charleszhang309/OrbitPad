"""Native foreground wheel for OrbitPad. No HID output."""
import json,os,sys,time,threading,queue,tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk,Image,ImageDraw
import pystray
import pad_win as win
import pad_lightroom as lr
import pad_profiles as pf
from pad_wheel import chooser,paint,hit,W,H,BG,TEXT,SUB,PANEL
from pathlib import Path
import ctypes as C
import hid

class Center:
    def __init__(self,root):
        self.root=root
        def report(kind,err,tb):
            win.diag(('error',kind.__name__,str(err)))
            self.router.close_menu()
            self.visible=False
            self.root.withdraw()
            self.root.after(100,self.poll)
        root.report_callback_exception=report
        root.withdraw()
        root.overrideredirect(True)
        root.attributes('-topmost',True)
        root.configure(bg=BG)
        self.view=tk.Label(root,bg=BG,bd=0,highlightthickness=0,padx=0,pady=0)
        self.view.pack()
        from pad_meter import Meter
        self.meter=Meter(root)
        self.router=win.Router()
        self.router.meter=True
        self.dial=lr.Dial()
        self.visible=False
        self.busy=False
        self.editor=None
        self.cfg=pf.load()
        self.router.wheel_rules=self.cfg['wheels']
        self.app=''
        self.selected={}
        self.picking=False
        self.choices=list(range(6))
        self.width,self.height=W,H
        self.last_window=None
        self.root.after(200,self.watch)
        self.router.single=self.cfg.get('single',True)
        self.layer=self.cfg['layer']
        self.slot='8'
        self.hover=None
        self.rotated=False
        self.target=None
        self.status=''
        self.photo=None
        self.frame=None
        self.pending=None
        self.drag=None
        self.posfile=pf.ROOT/'data'/'wheel-position.json'
        self.view.bind('<ButtonPress-1>',self.grab)
        self.view.bind('<Double-Button-1>',self.recenter)
        self.view.bind('<B1-Motion>',self.move)
        self.view.bind('<Motion>',self.motion)
        self.view.bind('<ButtonRelease-1>',self.click)
        self.view.bind('<MouseWheel>',lambda ev:self.rotate(1 if ev.delta<0 else -1))
        self.view.bind('<Button-3>',lambda ev:self.cycle(1) if self.visible and not self.picking else None)
        root.bind('<Escape>',lambda e:self.cancel())
        root.bind('<FocusOut>',lambda e:root.after(80,self.checkfocus))
        root.protocol('WM_DELETE_WINDOW',self.cancel)
        self.icon=None
        self.root.after(25,self.poll)
    def finish_dial(self):
        self.dial.stop()
        self.router.adjusting=False
    def poll(self):
        if self.dial.target:
            try:self.dial.tick(win.foreground())
            except (ValueError,OSError) as err:
                self.finish_dial()
                self.notice(str(err))
            self.router.adjusting=bool(self.dial.target)
        if self.visible and self.router.menu and win.u.GetForegroundWindow()!=self.router.menu:
            self.checkfocus()
        steps=0
        for _ in range(32):
            try:event,value=self.router.q.get_nowait()
            except queue.Empty:break
            if event=='wheel':
                if self.visible and self.drag is None and value[0]==self.router.generation and win.foreground()[0]==self.router.menu:
                    steps+=value[1]
                continue
            if steps and self.visible:
                self.rotate(steps)
                steps=0
            if event=='show':self.open(value)
            elif event=='ring':
                action,epoch=value
                if self.visible and epoch==self.router.generation and win.foreground()[0]==self.router.menu:
                    if action==0:
                        self.picking=not self.picking
                        if not self.picking:self.layer=self.selected.get(self.app,self.choices[0])
                        self.draw()
                        self.position(self.pointer)
                    else:
                        was_picker=self.picking
                        self.picking=False
                        self.cycle(action)
                        if was_picker:self.position(self.pointer)
                    win.diag(('ring',self.layer,self.picking))
            elif event=='volume_meter':self.volume_meter()
            elif event=='encoder':self.encoder(value)
            elif event=='direct':self.direct(value)
            elif event=='mode_hold':
                if self.visible and not self.picking and self.drag is None and value==self.router.generation and win.foreground()[0]==self.router.menu:
                    self.toggle()
            elif event=='toggle':self.toggle()
            elif event=='pad':self.pad(value)
            elif event=='cancel':self.cancel()
            elif event=='edit':self.edit()
            elif event=='quit':self.quit();return
            elif event in ('error','conflict'):self.notice(value or 'Ctrl + Alt + 空格被占用，请从托盘打开编辑器。')
        if steps and self.visible:self.rotate(steps)
        self.root.after(16,self.poll)
    def notice(self,s):
        self.status=s
        if self.icon:
            try:self.icon.notify(s,'OrbitPad')
            except Exception:pass
    def checkfocus(self):
        if not self.visible or not self.router.menu:return
        current=win.u.GetForegroundWindow()
        if current and current!=self.router.menu:
            win.diag('foreground-changed')
            self.hide()
            self.last_window=None
    def place(self,x,y,bounds):
        W,H=self.width,self.height
        l,t,r,b=bounds
        x=max(l,min(x,r-W))
        y=max(t,min(y,b-H))
        self.root.geometry(f'{W}x{H}+{x}+{y}')
        self.xy=(x,y)
    def position(self,point,reset=False):
        W,H=self.width,self.height
        l,t,r,b=area=win.work_area(*point)
        if not reset:
            try:
                x,y=json.loads(self.posfile.read_text())
                if type(x)==int and type(y)==int and l<=x+W//2<r and t<=y+H//2<b:
                    self.place(x,y,area)
                    return
            except (OSError,ValueError,TypeError):pass
        self.place((l+r-W)//2,(t+b-H)//2,area)
    def grab(self,e):
        if not self.compact() and e.y<52*pf.scale(self.cfg) and e.x<330*pf.scale(self.cfg):
            self.drag=(e.x,e.y)
            if self.pending:self.root.after_cancel(self.pending);self.pending=None
    def recenter(self,e):
        if not self.compact() and e.y<52*pf.scale(self.cfg) and e.x<330*pf.scale(self.cfg):
            self.grab(e)
            self.position((e.x_root,e.y_root),True)
    def move(self,e):
        if self.drag is None:return
        x,y=self.drag
        self.place(e.x_root-x,e.y_root-y,win.work_area(e.x_root,e.y_root))
    def release_drag(self):
        self.drag=None
        self.pending=self.root.after(25000,self.cancel)
        self.pointer=self.root.winfo_pointerxy()
        try:
            tmp=self.posfile.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.xy))
            tmp.replace(self.posfile)
        except OSError:self.notice('窗口位置未能保存')
    def open(self,target):
        win.diag(('invoke',self.visible,self.busy,bool(self.editor),win.foreground()==target))
        if self.visible:self.cancel();return
        if self.busy or not target or not target[0]:return
        # The editor owns a draft. Other applications use the saved profile.
        if target[1]==os.getpid():
            if self.editor:self.notice('请切到目标应用再按 Fn，键盘配置可以留在后台。')
            return
        if self.editor and self.editor.grab_current():
            self.notice('请先关闭键盘配置中的弹出对话框。')
            return
        if win.foreground()!=target:return
        self.meter.hide()
        self.finish_dial()
        self.target=target
        self.exe=win.exe(target[1])
        if not self.exe:return
        self.app=self.exe.lower()
        self.refresh_mode()
        self.choices=pf.rings(self.cfg,self.app)
        self.layer=self.selected.get(self.app,self.choices[0])
        if self.layer not in self.choices:self.layer=self.choices[0]
        self.picking=False
        self.slot='8'
        self.hover=None
        self.rotated=False
        self.pointer=self.root.winfo_pointerxy()
        self.visible=True
        self.ready=any(x['usage_page']==1 and x['usage']==6 for x in hid.enumerate(0x36b0,0x3124))
        self.draw()
        r=self.root
        self.position(self.pointer)
        r.update_idletasks()
        self.present(win.u.GetAncestor(r.winfo_id(),2))
        r.deiconify()
        r.update_idletasks()
        hwnd=win.u.GetAncestor(r.winfo_id(),2)
        self.present(hwnd)
        activated=win.u.SetForegroundWindow(hwnd)
        if not activated and win.foreground()==target:
            src=win.k.GetCurrentThreadId()
            dst=win.u.GetWindowThreadProcessId(target[0],None)
            if dst and dst!=src and win.u.AttachThreadInput(src,dst,True):
                try:
                    if win.foreground()==target:
                        win.u.BringWindowToTop(C.c_void_p(hwnd))
                        activated=win.u.SetForegroundWindow(hwnd)
                finally:win.u.AttachThreadInput(src,dst,False)
        r.lift()
        r.focus_force()
        self.router.down.clear()
        self.router.open_menu(hwnd)
        self.router.reserve_special()
        self.pending=r.after(25000,self.cancel)
        r.after(180,self.checkfocus)
    def draw(self):
        if not self.visible:return
        if self.picking:
            im=chooser(self.cfg,self.exe,self.choices,self.layer)
        else:
            im=paint(dict(self.cfg,_hover=getattr(self,'hover',None),_rings=self.choices,macro=pf.is_macro(self.cfg,self.exe.lower())),self.layer,self.slot,self.exe,self.ready,self.rotated)
        self.width,self.height=im.size
        self.frame=im
        if self.compact() and not self.picking and (self.rotated or self.hover in tuple(pf.ring_keys(self.cfg))):
            self.ripple(im,self.slot if self.rotated else self.hover)
        self.view.configure(width=self.width,height=self.height)
        if self.root.winfo_ismapped():
            self.root.update_idletasks()
            self.present(win.u.GetAncestor(self.root.winfo_id(),2))
    def ripple(self,frame,key):
        import math,pad_layered
        keys=pf.ring_keys(self.cfg)
        if key not in keys:return
        angle=2*math.pi*keys.index(key)/len(keys)-math.pi/2
        scale=frame.width/404
        x,y=[round(scale*(202+86*v)) for v in (math.cos(angle),math.sin(angle))]
        def animate(n):
            if not self.visible or self.frame is not frame or self.drag is not None:return
            hwnd=self.router.menu
            if not hwnd or win.u.GetForegroundWindow()!=hwnd:return
            if n>=8:
                self.present(hwnd)
                return
            r=round(scale*(6+14*(1-(1-n/8)**2)))
            overlay=Image.new('RGBA',(2*r+2,2*r+2))
            ImageDraw.Draw(overlay).ellipse((0,0,2*r,2*r),outline=(202,250,255,138-16*n),width=2)
            temp=frame.copy()
            temp.alpha_composite(overlay,(x-r,y-r))
            pad_layered.present(hwnd,temp,self.cfg['theme']['opacity'])
            self.root.after(22,animate,n+1)
        self.root.after(15,animate,0)
    def present(self,hwnd):
        import pad_layered
        pad_layered.present(hwnd,self.frame,self.cfg['theme']['opacity'])
    def hide(self):
        self.drag=None
        self.visible=False
        self.router.close_menu()
        self.router.down.clear()
        if self.pending:self.root.after_cancel(self.pending);self.pending=None
        self.root.withdraw()
    def cancel(self):
        if not self.visible:return
        active=win.foreground()[1]==os.getpid()
        self.hide()
        if active and self.target:win.u.SetForegroundWindow(self.target[0])
    def compact(self):
        return self.cfg.get('compact',False) and not self.picking
    def locate(self,e):
        if self.picking:
            j=(e.y-60)//56
            return ('pick',self.choices[j]) if 0<=j<len(self.choices) and (e.y-60)%56<48 else ('',None)
        x,y=e.x/pf.scale(self.cfg),e.y/pf.scale(self.cfg)
        keys=pf.ring_keys(self.cfg)
        if self.compact():return hit(x+88,y+104,keys)
        if (self.cfg['hide_tabs'] or len(self.choices)<2) and y>=52:return hit(x,y+46,keys)
        typ,k=hit(x,y,keys)
        if typ=='layer':return (typ,self.choices[k]) if k<len(self.choices) else ('',None)
        return typ,k
    def motion(self,e):
        self.view.configure(cursor='fleur' if not self.compact() and e.y<52*pf.scale(self.cfg) and e.x<330*pf.scale(self.cfg) else '')
        if self.rotated:return
        if abs(e.x_root-self.pointer[0])+abs(e.y_root-self.pointer[1])<5:return
        typ,key=self.locate(e)
        hover=key if typ=='slot' else None
        if self.hover!=hover:
            self.hover=hover
            self.draw()
    def click(self,e):
        if self.drag is not None:
            self.release_drag()
            return
        typ,key=self.locate(e)
        if typ=='slot':self.pad(key)
        elif typ=='pick':self.pick(key)
        elif typ=='layer':self.switch_layer(key)
        elif typ=='mode':self.toggle()
        elif typ=='edit':self.edit()
        elif typ=='exit':self.cancel()
    def cycle(self,n):
        self.switch_layer(self.choices[(self.choices.index(self.layer)+n)%len(self.choices)])
    def pick(self,idx):
        self.selected[self.app]=idx
        self.picking=False
        self.switch_layer(idx)
        self.position(self.pointer)
    def rotate(self,n):
        if not self.visible or self.drag is not None:return
        if getattr(self,'picking',False):self.cycle(n);return
        self.rotated=True
        keys=pf.ring_keys(getattr(self,'cfg',{}))
        self.slot=keys[((keys.index(self.slot) if self.slot in keys else 0)+n)%len(keys)]
        self.draw()
    def switch_layer(self,idx):
        if not self.picking:self.selected[self.app]=idx
        self.layer=idx
        self.rotated=False
        self.slot='8'
        self.hover=None
        self.pointer=self.root.winfo_pointerxy()
        self.draw()
    def pad(self,key):
        if not self.visible or win.foreground()[1]!=os.getpid():return
        if self.drag is not None:return
        if getattr(self,'picking',False):
            if key=='Enter':self.pick(self.layer)
            elif key in ('-','+','.'):self.cycle(-1 if key=='-' else 1)
            elif key in '123456' and int(key)<=len(self.choices):self.pick(self.choices[int(key)-1])
            return
        if key=='5' and self.rotated:self.choose(self.slot)
        elif key in pf.KEYS:self.choose(key)
        elif key=='Enter':self.choose(self.slot)
        elif key=='Home':self.cancel()
        elif key=='.':self.cycle(1)
        elif key in ('-','+'):self.rotate(1 if key=='+' else -1)
    def choose(self,key):
        if not self.visible or win.foreground()[1]!=os.getpid():return
        label,shortcut=self.cfg['layers'][self.layer][key]
        if not shortcut:self.edit();return
        hwnd,pid=self.target
        if not win.u.IsWindow(hwnd):self.cancel();return
        self.busy=True
        self.hide()
        win.u.SetForegroundWindow(hwnd)
        def commit():
            self.busy=False
            target=(hwnd,pid)
            if shortcut in lr.ACTIONS:
                if win.foreground()!=target or win.exe(pid).lower()!='lightroom':return
                keyname=shortcut[3:]
                if keyname=='Off':return
                if keyname in lr.PARAMS:
                    try:
                        self.dial.start(target,keyname)
                        self.router.adjusting=True
                    except OSError:
                        self.finish_dial()
                        self.notice('请检查 KINE Bridge 增效工具')
                    return
                ok=win.send_keys(target,[pf.VK[keyname]])
            else:ok=win.send(target,shortcut)
            win.diag(('commit',key,self.layer,ok))
            if not ok:self.notice('未发送快捷键，请检查前台窗口并松开修饰键。')
        self.root.after(100,commit)
    def edit(self):
        if self.visible:self.hide()
        if self.editor:self.editor.deiconify();self.editor.lift();return
        import pad_editor
        self.panel=pad_editor.Editor(self)
    def volume_meter(self):
        if not self.visible and self.cfg.get('meter',True) and hasattr(self,'meter'):
            self.meter.volume()
    def encoder(self,data):
        target,step,epoch,when=data
        if self.visible or time.monotonic()-when>.4 or epoch!=self.router.generation or win.foreground()!=target:return
        app=win.exe(target[1]).lower()
        dial=getattr(self,'dial',None)
        if dial and dial.target==target and app=='lightroom':
            dial.roll(step)
            return
        action=self.cfg['wheels'].get(app,['音量','音量'])[int(step>0)]
        if action=='音量':
            if win.volume(step):self.volume_meter()
        elif action!='禁用' and not self.busy and target[1]!=os.getpid():win.send(target,action)
    def direct(self,data):
        key,target,epoch,started=data
        if time.monotonic()-started>10 or self.visible or epoch!=self.router.generation or win.foreground()!=target:return
        if target[1]==os.getpid():
            if self.editor:self.panel.physical(key)
            return
        app=win.exe(target[1]).lower()
        if not pf.is_macro(self.cfg,app):
            if not win.digit(key):self.notice('数字输入失败，请检查窗口权限')
            return
        if self.busy:return
        i=pf.macro_layer(self.cfg,app)
        label,text=self.cfg['direct'][i][key]
        steps=pf.sequence(text)
        if not steps:
            self.notice(f'{pf.names(self.cfg)[i]} · {key} 未分配')
            return
        self.busy=True
        def advance():
            if epoch!=self.router.generation or self.visible or win.foreground()!=target or not pf.is_macro(self.cfg,app):
                self.busy=False
                return
            action,delay=pf.step(steps.pop(0))
            if not win.send(target,action):
                self.busy=False
                self.notice('宏已停止，请检查前台窗口和修饰键')
            elif steps:self.root.after(delay,advance)
            else:self.busy=False
        advance()
    def watch(self):
        try:
            target=win.foreground()
            if not target[0] or target[1]==os.getpid() or self.visible or target==self.last_window:return
            kind=C.create_unicode_buffer(100)
            win.u.GetClassNameW(C.c_void_p(target[0]),kind,100)
            if kind.value in ('Shell_TrayWnd','Shell_SecondaryTrayWnd','NotifyIconOverflowWindow','#32768'):return
            name=win.exe(target[1]).lower()
            if name:self.last_window=target
            if name!=self.app:
                self.app=name
                self.refresh_mode()
        finally:self.root.after(300,self.watch)
    def refresh_mode(self):
        if self.icon:
            self.icon.icon=self.mode_image()
            self.icon.title='OrbitPad  ·  '+('宏模式' if pf.is_macro(self.cfg,self.app) else '数字模式')+('  ·  '+self.app[:24] if self.cfg['follow'] else '')
            self.icon.update_menu()
    def toggle(self):
        if self.visible:self.cancel()
        if self.editor:
            self.editor.lift()
            self.notice('请在键盘配置中选择模式，保存并应用后生效')
            return
        draft=pf.copy.deepcopy(self.cfg)
        app=getattr(self,'app','')
        try:
            pf.set_mode(draft,app,not pf.is_macro(draft,app))
            self.cfg=pf.save(draft)
        except (OSError,ValueError) as e:self.notice(str(e));return
        self.refresh_mode()
        self.notice((app+' · ' if self.cfg['follow'] else '')+('宏模式 · 1–9 执行快捷键' if pf.is_macro(self.cfg,app) else '数字模式 · 1–9 输入数字'))
    def mode_image(self):
        with Image.open(Path(__file__).with_name('kine.ico')) as icon:
            size=win.u.GetSystemMetrics(49)
            im=icon.ico.getimage((size,size)).convert("RGBA") if (size,size) in icon.ico.sizes() else icon.resize((size,size),Image.Resampling.LANCZOS)
        if pf.is_macro(self.cfg,self.app):
            ImageDraw.Draw(im).ellipse((size*2//3,size*2//3,size-1,size-1),fill='#ffca83',outline='#171a21',width=1)
        return im
    def tray(self):
        im=self.mode_image()
        def cb(op):
            return lambda icon,item:self.router.q.put((op,None))
        item=pystray.MenuItem
        self.icon=pystray.Icon('KINEPad',im,'OrbitPad 控制中心  ·  Ctrl + Alt + 空格',pystray.Menu(item('可视化键盘设置',cb('edit'),default=True),item(lambda item:'宏模式'+(' · '+self.app[:22] if self.cfg['follow'] else ''),cb('toggle'),checked=lambda item:pf.is_macro(self.cfg,self.app)),item('退出控制中心',cb('quit'))))
        self.refresh_mode()
        threading.Thread(target=self.icon.run,daemon=True).start()
    def quit(self):
        self.meter.close()
        self.finish_dial()
        self.router.close_menu()
        self.router.stop.set()
        if self.icon:self.icon.stop()
        self.root.destroy()

if __name__=='__main__':
    (pf.ROOT/'data').mkdir(parents=True,exist_ok=True)
    import pad_updates
    if pad_updates.redirect(pf.ROOT):sys.exit()
    win.u.SetProcessDPIAware()
    win.k.CreateMutexW.restype=C.c_void_p
    for attempt in range(60):
        C.set_last_error(0)
        mutex=win.k.CreateMutexW(None,False,'Local\\KINEBridgePad03')
        if not mutex:sys.exit(1)
        if C.get_last_error()!=183:break
        win.k.CloseHandle(mutex)
        if '--updated' not in sys.argv:
            (pf.ROOT/'data'/'edit.signal').touch()
            sys.exit()
        time.sleep(.15)
    else:sys.exit(1)
    C.windll.shell32.SetCurrentProcessExplicitAppUserModelID('OrbitPad.Desktop')
    root=tk.Tk()
    icon_file=Path(__file__).with_name('kine.ico')
    if icon_file.is_file():root.iconbitmap(default=str(icon_file))
    center=Center(root)
    center.tray()
    center.router.start()
    def signals():
        for op in ('edit','quit'):
            p=pf.ROOT/'data'/(op+'.signal')
            if p.exists():
                p.unlink(missing_ok=True)
                center.router.q.put((op,None))
        root.after(750,signals)
    signals()
    if '--edit' in sys.argv or not pf.CONFIG.exists():root.after(350,center.edit)
    root.mainloop()
