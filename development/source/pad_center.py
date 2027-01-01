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

import pad_routes,pad_actions,pad_runner,pad_adjust
import pad_context
import studio_schema as model
import studio_session as session
import studio_words
from studio_words import tr
class Center:
    paused=False
    auto_paused=False
    draw_scale=None
    def __init__(self,root,studio=False):
        self.studio=studio
        self.root=root
        def report(kind,err,tb):
            win.diag(('error',kind.__name__,str(err)))
            if self.poll_timer is not None:self.root.after_cancel(self.poll_timer)
            self.router.reset()
            self.reset_runtime()
            self.poll_timer=self.root.after(100,self.poll)
        root.report_callback_exception=report
        root.withdraw()
        root.overrideredirect(True)
        root.attributes('-topmost',True)
        root.configure(bg=BG)
        self.view=tk.Label(root,bg=BG,bd=0,highlightthickness=0,padx=0,pady=0)
        self.view.pack()
        from pad_meter import Meter,PinHint
        self.meter=Meter(root)
        self.pin_hint=PinHint(root)
        from pad_layered import ExitFade
        self.exit_fade=ExitFade(root)
        self.router=win.Router()
        self.gestures=pad_routes.Gesture()
        self.router.meter=True
        self.dial=lr.Dial()
        self.visible=False
        self.busy=False
        self._shortcut=None
        self.editor=None
        self.cfg=session.load() if studio else pf.load()
        studio_words.language(self.cfg.get('language','zh'))
        self.sub_parent=None
        self.bank_key=None
        from pad_mouse import Mouse
        self.mouse=Mouse(self.router)
        self.release_token=None
        self.router.excluded_apps=frozenset(self.cfg.get('excluded_apps',()))
        self.router.pause_fullscreen=self.cfg.get('pause_fullscreen',False)
        self.router.pause_hotkey=self.cfg.get('pause_hotkey',False)
        self.router.keyboard_enabled=self.cfg.get('keyboard_enabled',True)
        self.actions=pad_actions.Engine(self)
        self.router.action_input=True
        self.router.mode_key=self.cfg.get('mode_key','Pause')
        self.router.wheel_rules=self.cfg['wheels']
        self.router.wheel_enabled=self.cfg.get('wheel_enabled',True)
        self.app=''
        self.selected={}
        self.picking=False
        self.choices=list(range(6))
        self.width,self.height=W,H
        self.last_window=None
        self.watch_timer=self.root.after(200,self.watch)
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
        self.view.bind('<MouseWheel>',self.mouse_scroll)
        self.view.bind('<Button-3>',self.right_click)
        root.bind('<Escape>',lambda e:self.cancel())
        root.bind('<FocusOut>',lambda e:root.after(80,self.checkfocus))
        root.protocol('WM_DELETE_WINDOW',self.cancel)
        self.icon=None
        self.poll_timer=self.root.after(25,self.poll)
        def dispose(event):
            if event.widget is not root:return
            for timer in (self.poll_timer,self.watch_timer,self.pending):
                if timer is not None:root.after_cancel(timer)
        root.bind('<Destroy>',dispose,add='+')
    def stop_shortcuts(self):
        self._shortcut=None
        pad_runner.stop(self)
        self.busy=False
        self.actions.reset()
        self.finish_dial()
        self.gestures=pad_routes.Gesture()
    def reset_runtime(self):
        self.hide(reset=True)
        self.stop_shortcuts()
        state=self.mouse.state
        if state.down and state.down[2]!=self.router.generation:state.down=None
        if state.first and state.first[2]!=self.router.generation:state.first=None
        if not state.down:self.mouse.armed=None
    def pause(self):
        self.paused=not self.paused
        self.router.reset(device=False)
        self.apply_inputs()
        self.meter.hide()
        self.sync_pause()
        self.refresh_mode()
        if self.cfg.get('language')=='en':
            self.notice('Paused for this session' if self.paused else 'Manual pause off')
        else:self.notice('本次运行已暂停' if self.paused else '已解除手动暂停')
    def sync_pause(self):
        if not self.editor or not getattr(self,'studio',False):return
        try:
            path=self.editor.dir/'paused'
            if self.paused:path.touch()
            else:path.unlink(missing_ok=True)
        except OSError as e:self.notice(str(e))
    def finish_dial(self):
        self.dial.stop()
        self.router.adjusting=False
        control=self.router.adjuster
        if control:
            self.router.adjuster=None
            control.stop()
    def start_adjuster(self,target,token):
        if (self.paused or self.visible or self.busy or self.is_own(target) or not all(target)
                or self.router.excluded(target) or win.foreground()!=target):return
        if not self.cfg.get('wheel_enabled',True):
            self.notice('请先在滚轮设置中启用滚轮控制')
            return
        self.finish_dial()
        self.meter.hide()
        # Ignore old clicks and Esc presses from before this action.
        for key in (1,2,4,5,6,27):win.u.GetAsyncKeyState(key)
        try:
            self.router.adjuster=pad_adjust.Adjustment(self.root,target,self.router.generation,
                                                      self.cfg,token,win.window_app(target).lower())
            self.router.adjuster.draw()
        except (OSError,ValueError) as err:
            self.finish_dial()
            self.notice(str(err))
    def check_adjuster(self):
        control=self.router.adjuster
        if not control:return
        if (self.paused or self.visible or self.busy
                or not control.valid(win.foreground(),self.router.generation,time.monotonic())
                or self.router.excluded(control.target) or win.adjustment_interrupted()
                or any(win.u.GetAsyncKeyState(v)&1 for v in (1,2,4,5,6))):
            self.finish_dial()
            return
        try:control.draw()
        except (OSError,ValueError) as err:
            self.finish_dial()
            self.notice(str(err))
    def reload_routes(self):
        self.router.routes=pad_routes.routes()
        self.gestures=pad_routes.Gesture()
    def poll(self):
        self.poll_timer=None
        resetting=self.router.reset_serial!=self.router.reset_handled
        if not resetting:self.actions.check()
        if not resetting:self.check_adjuster()
        if not resetting and self.dial.target:
            try:self.dial.tick(win.foreground())
            except (ValueError,OSError) as err:
                self.finish_dial()
                self.notice(str(err))
            self.router.adjusting=bool(self.dial.target)
        if not resetting and self.visible and self.router.menu and win.u.GetForegroundWindow()!=self.router.menu:
            self.checkfocus()
        if not resetting and self.visible and self.release_token is not None and self.mouse.release and not self.picking:
            self.track_direction(*self.root.winfo_pointerxy())
        steps=0
        for _ in range(32):
            try:event,value=self.router.q.get_nowait()
            except queue.Empty:break
            if event=='reset_routes':
                if value<=self.router.reset_handled:continue
                self.router.reset_handled=value
                self.reset_runtime()
                steps=0
                continue
            if self.router.reset_serial!=self.router.reset_handled and event not in ('edit','quit','pause','error','conflict','pause_conflict'):
                continue
            if event=='pause':
                self.pause()
                steps=0
                continue
            if event=='pause_conflict':
                self.notice('Pause shortcut unavailable. Use the tray menu.' if self.cfg.get('language')=='en'
                            else '暂停快捷键已被占用，请使用托盘菜单。')
                continue
            if not self.router.keyboard_enabled and event in ('wheel','action_press','device','show','ring','encoder','direct','mode_key','mode_hold','pad','volume_meter'):continue
            if event=='wheel':
                if self.visible and self.drag is None and value[0]==self.router.generation and win.foreground()[0]==self.router.menu:
                    steps+=value[1]
                continue
            if steps and self.visible:
                self.encoder_cycle(steps)
                steps=0
            if event=='adjust_step':
                control,source,count,when=value
                if control is self.router.adjuster and not self.paused and not self.visible and not self.busy:
                    try:control.apply(source,count,when,self.router)
                    except (ValueError,OSError) as err:
                        self.finish_dial()
                        self.notice(str(err))
            elif event in ('mouse_show','mouse_trigger'):
                target,epoch,when,token=value[:4]
                binding=value[4] if event=='mouse_trigger' else None
                if epoch==self.router.generation and self.mouse.bound and time.monotonic()-when<.6 and target==win.foreground():
                    if self.visible:self.cancel()
                    elif binding:self.open(target,mouse=True,token=token,binding=binding)
                    else:self.open(target,mouse=True,token=token)
            elif event=='mouse_tap':
                target,epoch,when,key,window,x,y=value
                if (epoch==self.router.generation and self.mouse.bound and not self.visible and not self.paused
                        and time.monotonic()-when<.15 and not self.is_own(target) and not self.router.excluded(target)):
                    win.replay_mouse_tap(target,key,window,x,y)
            elif event=='mouse_cancel':
                if self.visible and value==self.router.generation and self.router.mouse_menu:self.cancel()
            elif event=='mouse_release':self.release_mouse(*value)
            elif event=='basic_key':self.basic_key(*value)
            elif event=='mouse_wheel':
                n,epoch=value
                if epoch==self.router.generation and win.foreground()[0]==self.router.menu:self.mouse_cycle(n)
            elif event=='action_press':
                if not self.router.excluded(value[2]):self.actions.press(*value)
            elif event=='cancel_device':
                self.gestures.cancel(value)
                self.actions.cancel_device(value)
            elif event=='action_notice':self.notice(value)
            elif event=='device':
                uid,plan,name,up,target,epoch,when,active=value
                if epoch!=self.router.generation or self.router.excluded(target):
                    self.gestures.cancel(uid)
                    continue
                role=plan['bindings'].get(name,[None])[0]
                if self.practicing(target):
                    self.gestures.cancel(uid)
                    if up and role in tuple(pf.DIGITS) and target==win.foreground():self.editor.physical(role)
                    continue
                if role and role in pf.DIGITS and not active and not up:
                    self.actions.press(uid,role,target,epoch,when)
                for action in self.gestures.feed(*value):pad_routes.dispatch(self,action)
            elif event=='show':self.open(value)
            elif event=='ring':
                action,epoch=value
                if self.visible and epoch==self.router.generation and win.foreground()[0]==self.router.menu:
                    if action==0:
                        self.picking=not self.picking
                        if self.layer not in self.choices:self.layer=self.choices[0]
                        self.sub_parent=None
                        if not self.picking:self.layer=self.selected.get(self.selection_key(),self.choices[0])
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
            elif event=='direct':self.actions.release('kine',value)
            elif event=='mode_key':self.quick_mode(*value)
            elif event=='mode_hold':
                if self.visible and not self.picking and self.drag is None and value==self.router.generation and win.foreground()[0]==self.router.menu:
                    self.toggle()
            elif event=='toggle':self.toggle()
            elif event=='pad':self.pad(value)
            elif event=='cancel':self.cancel()
            elif event=='edit':self.edit()
            elif event=='quit':
                if self.quit():return
            elif event in ('error','conflict'):self.notice(value or 'Ctrl + Alt + 空格被占用，请从托盘打开编辑器。')
        if steps and self.visible:self.encoder_cycle(steps)
        if self.router.reset_serial==self.router.reset_handled:
            for action in self.gestures.tick(time.monotonic()):pad_routes.dispatch(self,action)
        self.poll_timer=self.root.after(16,self.poll)
    def pin_status(self,pinned,anchor=None):
        try:self.pin_hint.flash(pinned,anchor)
        except Exception:
            self.pin_hint.hide()
            self.notice('窗口已置顶' if pinned else '窗口未置顶')
    def notice(self,s):
        s=tr(str(s))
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
    def scale(self):
        return self.draw_scale or pf.scale(self.cfg)
    def fit_scale(self,bounds):
        left,top,right,bottom=bounds
        if self.compact():w=h=404
        else:w,h=W,H-(46 if self.cfg.get('hide_tabs') or len(self.choices)<2 else 0)
        return min(pf.scale(self.cfg),max(1,right-left)/w,max(1,bottom-top)/h)
    def pointer_scale(self,point,bounds):
        scale=self.fit_scale(bounds)
        if not self.compact():return scale
        x,y=point
        l,t,r,b=bounds
        # Keep the pointer near the centre, but stop shrinking at 75%.
        margin=min(x-l,y-t,r-x,b-y)
        return min(scale,max(.75,margin/202))

    def position(self,point,reset=False):
        l,t,r,b=area=win.work_area(*point)
        if not self.picking and self.scale()!=self.fit_scale(area):
            self.draw_scale=self.fit_scale(area)
            self.draw()
        W,H=self.width,self.height
        if not reset:
            try:
                x,y=json.loads(self.posfile.read_text())
                if type(x)==int and type(y)==int and l<=x+W//2<r and t<=y+H//2<b:
                    self.place(x,y,area)
                    return
            except (OSError,ValueError,TypeError):pass
        self.place((l+r-W)//2,(t+b-H)//2,area)
    def grab(self,e):
        if self.release_token is not None:return
        if not self.compact() and e.y<52*self.scale() and e.x<330*self.scale():
            self.drag=(e.x,e.y)
            if self.pending:self.root.after_cancel(self.pending);self.pending=None
    def recenter(self,e):
        if self.release_token is not None:return
        if not self.compact() and e.y<52*self.scale() and e.x<330*self.scale():
            self.grab(e)
            self.position((e.x_root,e.y_root),True)
    def move(self,e):
        if self.drag is None:return
        x,y=self.drag
        bounds=win.work_area(e.x_root,e.y_root)
        if not self.picking and self.fit_scale(bounds)!=self.scale():
            ratio=self.fit_scale(bounds)/self.scale()
            self.drag=(round(x*ratio),round(y*ratio))
            x,y=self.drag
            self.draw_scale=self.fit_scale(bounds)
            self.draw()
        self.place(e.x_root-x,e.y_root-y,bounds)
    def release_drag(self):
        self.drag=None
        self.pending=self.root.after(25000,self.cancel)
        self.pointer=self.root.winfo_pointerxy()
        try:
            tmp=self.posfile.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.xy))
            tmp.replace(self.posfile)
        except OSError:self.notice('窗口位置未能保存')
    def practicing(self,target):
        return bool(getattr(self,'studio',False) and self.editor and
                    target[1]==getattr(self.editor,'pid',None) and (self.editor.dir/'practice').is_file())
    def basic_key(self,target,epoch,kind,code):
        if epoch!=self.router.reset_serial or win.foreground()!=target:return
        if self.practicing(target):
            if kind=='digit':self.editor.physical(code)
            return
        if self.router.keyboard_enabled and not self.router.excluded(target):return
        if kind=='digit':win.digit(code)
        elif kind=='volume':win.volume(code)
        else:
            import pad_devices
            if code in pad_devices.VK:win.replay(target,code,pad_devices.VK[code])
            elif code in (169,170):win.volume(-1 if code==169 else 1)
    def reload_config(self):
        current=session.load()
        self.cfg=current
        studio_words.language(current['language'])
        self.selected.clear()
        self.apply_inputs()
        self.refresh_mode()
    def apply_inputs(self):
        if self.visible:self.cancel()
        self.stop_shortcuts()
        self.router.wheel_enabled=self.cfg.get('wheel_enabled',True)
        self.router.mode_key=self.cfg.get('mode_key','Pause')
        self.router.wheel_rules=self.cfg['wheels']
        self.router.single=self.cfg.get('single',True)
        self.router.excluded_apps=frozenset(self.cfg.get('excluded_apps',()))
        self.router.pause_fullscreen=self.cfg.get('pause_fullscreen',False)
        self.router.pause_hotkey=self.cfg.get('pause_hotkey',False)
        self.router.keyboard_enabled=not self.paused and self.cfg.get('keyboard_enabled',True)
        self.router.down.clear()
        self.router.origins.clear()
        self.router.mode_down.clear()
        self.router.generation+=1
        self.reload_routes()
        self.mouse.configure(dict(self.cfg,mouse_enabled=False) if self.paused else self.cfg)
        self.auto_paused=self.router.excluded(win.foreground())
        self.last_window=None
    def disc_center(self):
        return (202,202) if self.compact() else (290,260 if self.cfg['hide_tabs'] or len(self.choices)<2 else 306)
    def direction(self,x,y):
        # Use a ray from the visible disc centre, even when the pointer leaves Tk.
        import math
        scale=self.scale()
        cx,cy=self.disc_center()
        dx,dy=(x-self.xy[0])/scale-cx,(y-self.xy[1])/scale-cy
        ox,oy=self.release_origin
        # When clamped to an edge the initial pointer may lie over a command.
        # Require deliberate travel before selecting, and keep the visible
        # centre as the cancel target. Never rotate or mirror the layout.
        shift=math.hypot(ox-self.xy[0]-cx*scale,oy-self.xy[1]-cy*scale)
        if shift>202*scale and not getattr(self,'entered_disc',False):
            if dx*dx+dy*dy>202**2:return None
            self.entered_disc=True
        guard=36*scale if shift>80*scale else 12
        if dx*dx+dy*dy<84**2 or (x-ox)**2+(y-oy)**2<guard**2:return None
        keys=pf.ring_keys(self.cfg,getattr(self,'layer',None))
        return keys[math.floor(math.atan2(dx,-dy)*len(keys)/math.tau+.5)%len(keys)]
    def track_direction(self,x,y):
        key=self.direction(x,y)
        if self.rotated and getattr(self,'scroll_pointer',None):
            sx,sy=self.scroll_pointer
            if (x-sx)**2+(y-sy)**2<49:return
            self.scroll_pointer=None
        if key!=self.hover or self.rotated:
            self.hover=key
            self.rotated=False
            self.draw()
    def release_mouse(self,token,x,y,stamp):
        if not self.visible or token is None or self.release_token!=token:return
        self.release_token=None
        if win.foreground()[0]!=self.router.menu:
            self.hide()
            return
        if self.picking or self.drag or not self.mouse.release or time.monotonic()-stamp>.55:
            self.cancel()
            return
        key=self.direction(x,y)
        if key is not None and getattr(self,'rotated',False) and getattr(self,'scroll_pointer',None):
            sx,sy=self.scroll_pointer
            if (x-sx)**2+(y-sy)**2<49:key=self.slot
        if key is None or not model.slot(self.cfg,self.layer,key)[1]:
            self.cancel()
            return
        self.choose(key)
    def right_click(self,event):
        if not self.visible:return
        if self.router.mouse_menu:self.cancel()
        elif not self.picking:self.cycle(1)
    def mouse_scroll(self,event):
        if not self.visible or not self.cfg.get('mouse_enabled',True) or not self.mouse.wheel:return
        if not self.mouse.bound or not self.mouse.hook:self.mouse_cycle(self.mouse.state.steps(event.delta,self.router.generation))
    def encoder_cycle(self,n):
        if not self.cfg.get('wheel_enabled',True):
            win.volume(n)
            return
        action=self.cfg.get('encoder_wheel','select')
        if action=='off':return
        n*=self.cfg.get('encoder_direction',1)
        if action=='page':self.cycle(n)
        else:self.rotate(n)
    def mouse_cycle(self,n):
        if not n or not self.visible or self.drag is not None:return
        mode=self.cfg.get('mouse_wheel','page')
        if mode=='off' or not self.cfg.get('wheel_enabled',True):return
        n*=self.cfg.get('wheel_direction',1)
        if self.picking:
            self.cycle(n)
            return
        if mode=='select':
            if not self.rotated and self.hover in tuple(pf.ring_keys(self.cfg,self.layer)):self.slot=self.hover
            self.rotate(n)
            return
        self.cycle(n)
        x,y=self.root.winfo_pointerxy()
        if getattr(self,'release_token',None) is not None and self.mouse.release:
            self.track_direction(x,y)
            return
        from types import SimpleNamespace
        typ,key=self.locate(SimpleNamespace(x=x-self.xy[0],y=y-self.xy[1]))
        if typ=='slot':
            self.hover=key
            self.draw()
    def is_own(self,target):
        return target[1]==os.getpid() or target[1]==getattr(getattr(self,'editor',None),'pid',None)
    def open(self,target,owner=None,mouse=False,token=None,binding=None):
        win.diag(('invoke',self.visible,self.busy,bool(self.editor),win.foreground()==target))
        if self.visible:self.cancel();return
        if self.busy or not target or self.paused:return
        # The editor owns a draft. Other applications use the saved profile.
        if self.is_own(target):
            if self.editor:self.notice('请切到目标应用再按 Fn，键盘配置可以留在后台。')
            return
        if self.editor and self.editor.grab_current():
            self.notice('请先关闭键盘配置中的弹出对话框。')
            return
        if win.foreground()!=target:return
        origin=target
        if not target[0]:
            # A transient lack of focus must never forward input to the prior app.
            target=win.shell_target() if not target[1] else None
            if not target or win.foreground()!=origin:return
        name=win.window_app(origin)
        if not name or self.router.excluded(origin):return
        if binding and (binding not in self.mouse.extra or binding['app'] not in ('',name.lower())):return
        fixed=binding['ring'] if binding else ''
        row=None
        if not fixed and self.cfg.get('context_rules'):
            window=pad_context.observe(self.cfg,origin,name.lower())
            if window is None or win.foreground()!=origin or self.router.excluded(origin):return
            row=pad_context.match(self.cfg,window)
        self.meter.hide()
        self.finish_dial()
        self.target=target
        self.release_token=token
        self.app=name.lower()
        self.exe=tr('全局默认') if self.app==model.GLOBAL else name
        self.refresh_mode()
        device='mouse' if mouse else 'keyboard'
        group=self.app if self.cfg.get('global_follow',True) and self.app in self.cfg.get('rules',{}) else model.GLOBAL
        self.bank_key=(group,device if group in self.cfg.get('keyboard_rings',{}) else 'shared')
        self.choices,start=pad_context.start_wheel(self.cfg,self.app,device,row,fixed)
        self.layer=(self.choices[0] if group==model.GLOBAL and self.cfg.get('global_follow',True)
                    else self.selected.get(self.selection_key(),self.choices[0]))
        if fixed:
            # A fixed trigger selects a starting wheel without changing the
            # app's normal selection, including after paging with the wheel.
            self.bank_key=(group,'trigger',binding['button'],binding['mods'],binding['app'])
        elif row:
            # No app, domain or title retained when paging a contextual wheel.
            self.bank_key=('context',)
        if start is not None:
            self.layer=start
            self.selected[self.bank_key]=start
        self.sub_parent=None
        self.scroll_pointer=None
        if self.layer not in self.choices:self.layer=self.choices[0]
        self.picking=False
        self.slot='8'
        self.hover=None
        self.rotated=False
        self.pointer=self.root.winfo_pointerxy()
        self.release_origin=self.pointer
        self.entered_disc=False
        bounds=win.work_area(*self.pointer)
        self.draw_scale=self.pointer_scale(self.pointer,bounds) if mouse else self.fit_scale(bounds)
        if getattr(self,'exit_fade',None):self.exit_fade.stop()
        self.visible=True
        self.ready=bool(owner) or (not mouse and self.router.keyboard_enabled)
        self.draw()
        r=self.root
        if mouse:
            x,y=self.pointer
            offset=202 if self.compact() else 260 if self.cfg['hide_tabs'] or len(self.choices)<2 else 306
            self.place(x-self.width//2,y-round(offset*self.scale()),bounds)
        else:self.position(self.pointer)
        r.update_idletasks()
        animate=model.motion_enabled(self.cfg) and getattr(self,"frame",None) is not None
        self.present(win.u.GetAncestor(r.winfo_id(),2),.6 if animate else 1)
        r.deiconify()
        r.update_idletasks()
        hwnd=win.u.GetAncestor(r.winfo_id(),2)
        self.present(hwnd,.6 if animate else 1)
        if animate:self.fade_in(hwnd,self.frame)
        activated=win.u.SetForegroundWindow(hwnd)
        if not activated and win.foreground()==origin:
            src=win.k.GetCurrentThreadId()
            dst=win.u.GetWindowThreadProcessId(target[0],None)
            if dst and dst!=src and win.u.AttachThreadInput(src,dst,True):
                try:
                    if win.foreground()==origin:
                        win.u.BringWindowToTop(C.c_void_p(hwnd))
                        activated=win.u.SetForegroundWindow(hwnd)
                finally:win.u.AttachThreadInput(src,dst,False)
        r.lift()
        r.focus_force()
        self.router.down.clear()
        self.router.owner=owner
        self.router.mouse_menu=mouse
        self.router.open_menu(hwnd)
        if not owner and self.router.keyboard_enabled:self.router.reserve_special()
        self.pending=r.after(25000,self.cancel)
        r.after(180,self.checkfocus)
    def draw(self):
        if not self.visible:return
        if self.picking:
            im=chooser(self.cfg,self.exe,self.choices,self.layer)
        else:
            im=paint(dict(self.cfg,theme=dict(self.cfg['theme'],scale=self.scale()*100),
                _hover=getattr(self,'hover',None),_rings=self.choices,
                _return=getattr(self,'sub_parent',None) is not None,
                _mouse=not self.ready,_release=bool(self.release_token and self.mouse.release),
                macro=pf.is_macro(self.cfg,self.exe.lower())),self.layer,self.slot,self.exe,self.ready,self.rotated)
        self.width,self.height=im.size
        self.frame=im
        if model.motion_enabled(self.cfg) and self.compact() and not self.picking and (self.rotated or self.hover in tuple(pf.ring_keys(self.cfg,self.layer))):
            self.ripple(im,self.slot if self.rotated else self.hover)
        self.view.configure(width=self.width,height=self.height)
        if self.root.winfo_ismapped():
            self.root.update_idletasks()
            self.present(win.u.GetAncestor(self.root.winfo_id(),2))
    def ripple(self,frame,key):
        import math,pad_layered
        keys=pf.ring_keys(self.cfg,self.layer)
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
    def fade_in(self,hwnd,frame):
        started=time.monotonic()
        def step():
            if not self.visible or self.frame is not frame:return
            t=min(1,(time.monotonic()-started)/.09)
            self.present(hwnd,1-.4*(1-t)**3)
            if t<1:self.root.after(14,step)
        self.root.after(14,step)

    def present(self,hwnd,factor=1):
        import pad_layered
        pad_layered.present(hwnd,self.frame,self.cfg['theme']['opacity']*factor)
    def hide(self,*,reset=False):
        self.release_token=None
        self.drag=None
        self.visible=False
        self.router.close_menu(invalidate=not reset)
        if not reset:self.router.down.clear()
        if self.pending:self.root.after_cancel(self.pending);self.pending=None
        self.root.withdraw()
    def cancel(self):
        if not self.visible:return
        active=win.foreground()[1]==os.getpid()
        self.hide()
        if active and self.target:win.u.SetForegroundWindow(self.target[0])
        if active and getattr(self,'exit_fade',None) and model.motion_enabled(self.cfg) and not self.picking:
            self.exit_fade.play(self.frame,self.xy,self.cfg['theme']['opacity'])
    def compact(self):
        return self.cfg.get('compact',False) and not self.picking
    def locate(self,e):
        if self.picking:
            j=(e.y-60)//56
            return ('pick',self.choices[j]) if 0<=j<len(self.choices) and (e.y-60)%56<48 else ('',None)
        x,y=e.x/self.scale(),e.y/self.scale()
        keys=pf.ring_keys(self.cfg,getattr(self,'layer',None))
        if self.compact():return hit(x+88,y+104,keys)
        if (self.cfg['hide_tabs'] or len(self.choices)<2) and y>=52:return hit(x,y+46,keys)
        typ,k=hit(x,y,keys)
        if typ=='layer':return (typ,self.choices[k]) if k<len(self.choices) else ('',None)
        return typ,k
    def motion(self,e):
        if self.release_token is not None and self.mouse.release and not self.picking:return
        self.view.configure(cursor='fleur' if not self.compact() and e.y<52*self.scale() and e.x<330*self.scale() else '')
        previous_rotation=self.rotated
        if previous_rotation:
            x,y=getattr(self,'scroll_pointer',None) or self.pointer
            if abs(e.x_root-x)+abs(e.y_root-y)<7:return
            self.rotated=False;self.scroll_pointer=None
        elif abs(e.x_root-self.pointer[0])+abs(e.y_root-self.pointer[1])<5:return
        typ,key=self.locate(e)
        hover=key if typ=='slot' else None
        if previous_rotation or self.hover!=hover:
            self.hover=hover
            self.draw()
    def click(self,e):
        if not self.visible:return
        if self.release_token is not None:
            if not self.mouse.hold_click or self.mouse.armed!=self.release_token:return
            if win.foreground()[0]!=self.router.menu:return
        if self.drag is not None:
            self.release_drag()
            return
        typ,key=self.locate(e)
        if typ=='slot' and getattr(self,'rotated',False) and getattr(self,'scroll_pointer',None):
            sx,sy=self.scroll_pointer
            if abs(e.x_root-sx)+abs(e.y_root-sy)<7:self.choose(self.slot)
            else:self.choose(key)
        elif typ=='slot':self.pad(key)
        elif typ=='pick':self.pick(key)
        elif typ=='layer':self.switch_layer(key)
        elif typ=='mode':self.toggle()
        elif typ=='edit':self.edit()
        elif typ=='exit':self.cancel()
    def selection_key(self):
        return getattr(self,'bank_key',None) or self.app
    def cycle(self,n):
        anchor=self.layer if self.layer in self.choices else getattr(self,'sub_parent',None)
        idx=self.choices.index(anchor) if anchor in self.choices else 0
        self.switch_layer(self.choices[(idx+n)%len(self.choices)])
    def pick(self,idx):
        self.selected[self.selection_key()]=idx
        self.picking=False
        self.switch_layer(idx)
        self.position(self.pointer)
    def rotate(self,n):
        if not self.visible or self.drag is not None:return
        if getattr(self,'picking',False):self.cycle(n);return
        self.rotated=True
        self.scroll_pointer=self.root.winfo_pointerxy()
        keys=pf.ring_keys(getattr(self,'cfg',{}),getattr(self,'layer',None))
        self.slot=keys[((keys.index(self.slot) if self.slot in keys else 0)+n)%len(keys)]
        self.draw()
    def switch_layer(self,idx,child=False):
        self.scroll_pointer=None
        if child:self.sub_parent=self.layer
        else:
            self.sub_parent=None
            if not self.picking:self.selected[self.selection_key()]=idx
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
        elif key in model.KEYS:self.choose(key)
        elif key=='Enter':self.choose(self.slot)
        elif key=='Home':self.cancel()
        elif key=='.':self.cycle(1)
        elif key in ('-','+'):self.rotate(1 if key=='+' else -1)
    def content_action(self,token,target):
        if not token.startswith(('OD:smart_', 'OD:sys_')):return False
        import pad_content
        pad_content.start(self,target,token[3:])
        return True
    def navigation(self,token,target=None):
        if target is not None and self.content_action(token,target):return True
        if token=='OD:edit':
            self.edit()
            return True
        if token=='OD:mode':
            self.toggle()
            return True
        if token not in ('OD:next_ring','OD:prev_ring','OD:picker') and not token.startswith(('OR:','OW:')):
            return False
        if target is not None:
            self.open(target)
            if not self.visible:return True
        # While a trigger must stay held, the release still cancels the next page.
        if not getattr(getattr(self,'mouse',None),'hold_click',False):self.release_token=None
        if token=='OD:picker':
            self.picking=True
            if self.layer not in self.choices:self.layer=self.choices[0]
            self.draw();self.position(self.pointer)
        elif token in ('OD:next_ring','OD:prev_ring'):
            self.cycle(1 if token=='OD:next_ring' else -1)
        else:
            index=pf.names(self.cfg).index(token[3:])
            self.switch_layer(index,child=token.startswith('OR:') or index not in self.choices)
        return True
    def choose(self,key):
        if not self.visible or win.foreground()[1]!=os.getpid():return
        if key=='5' and getattr(self,'sub_parent',None) is not None:
            self.switch_layer(self.sub_parent);return
        label,shortcut=model.slot(self.cfg,self.layer,key)
        if self.navigation(shortcut):return
        if not shortcut:self.edit();return
        hwnd,pid=self.target
        if not win.u.IsWindow(hwnd):self.cancel();return
        self.busy=True
        token=self._shortcut=object()
        # Capture the visible centre before the wheel closes and focus returns.
        anchor=None
        if shortcut=='OD:pin':
            cx,cy=self.disc_center()
            scale=self.scale()
            anchor=(self.xy[0]+round(cx*scale),self.xy[1]+round(cy*scale))
        self.hide()
        win.u.SetForegroundWindow(hwnd)
        epoch=self.router.generation
        deadline=time.monotonic()+1.1
        def commit():
            if self._shortcut is not token:return
            target=(hwnd,pid)
            if epoch!=self.router.generation or win.foreground()!=target or self.router.excluded(target):
                self.busy=False
                return
            if any(win.u.GetAsyncKeyState(v)&0x8000 for v in (16,17,18,91,92)):
                if time.monotonic()<deadline:
                    self.root.after(25,commit);return
                self.busy=False;self.notice('请先松开修饰键');return
            self.busy=False
            if self.content_action(shortcut,target):return
            if shortcut.startswith('OS:'):
                import pad_web
                if not pad_web.execute(self.cfg,target,shortcut):
                    self.notice(tr('请确认网站识别已开启，并点击对应网页的非输入区域'))
                return
            if shortcut.startswith('OD:dial_'):
                self.start_adjuster(target,shortcut)
                return
            if shortcut.startswith(('OD:','OM:','OX:')):
                pad_runner.run(self,shortcut,target,hint_anchor=anchor)
                return
            if shortcut.startswith('OP:'):
                self.actions.execute(shortcut,target)
                return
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
        if self.visible:self.cancel()
        if self.editor:self.editor.deiconify();self.editor.lift();return
        if getattr(self,'studio',False):
            from pad_studio import Link
            try:
                self.editor=self.panel=Link(self)
                self.sync_pause()
            except OSError as e:
                import pad_updates
                self.notice(str(e))
                if pad_updates.trial_flag():
                    pad_updates.abandon_trial()
                    self.quit()
            return
        import pad_editor
        self.panel=pad_editor.Editor(self)
    def volume_meter(self):
        if not self.visible and self.cfg.get('wheel_enabled',True) and self.cfg.get('meter',True) and hasattr(self,'meter'):
            self.meter.volume()
    def encoder(self,data):
        target,step,epoch,when=data
        if self.visible or time.monotonic()-when>.4 or epoch!=self.router.generation or win.foreground()!=target or self.router.excluded(target):return
        if self.practicing(target):return
        if not self.cfg.get('wheel_enabled',True):
            win.volume(step);return
        app=win.window_app(target).lower()
        dial=getattr(self,'dial',None)
        if dial and dial.target==target and app=='lightroom':
            dial.roll(step)
            return
        action=self.cfg['wheels'].get(app,['音量','音量'])[int(step>0)]
        if action=='音量':
            if win.volume(step):self.volume_meter()
        elif action!='禁用' and not self.busy and not self.is_own(target):win.send(target,action)
    def direct(self,data,layer=None,backup=None):
        key,target,epoch,started=data
        if time.monotonic()-started>10 or self.visible or epoch!=self.router.generation or win.foreground()!=target or self.router.excluded(target):return
        if self.is_own(target):
            if self.editor:self.panel.physical(key)
            return
        app=win.window_app(target).lower()
        if not pf.is_macro(self.cfg,app):
            if not win.digit(key):self.notice('数字输入失败，请检查窗口权限')
            return
        if self.busy:return
        i=pf.macro_layer(self.cfg,app) if layer is None else layer
        label,text=backup or self.cfg['direct'][i][key]
        if text.startswith('OD:dial_'):
            self.start_adjuster(target,text)
            return
        if self.router.adjuster:self.finish_dial()
        if text.startswith('OP:'):
            if text!='OP:voice' and not text.startswith('OP:L'):self.actions.execute(text,target)
            return
        if text.startswith(('OR:','OW:','OD:','OX:','OM:')):
            if not self.navigation(text,target):pad_runner.run(self,text,target)
            return
        steps=pf.sequence(text)
        if not steps:
            self.notice(f'{pf.names(self.cfg)[i]} · {key} 未分配')
            return
        self.busy=True
        token=self._shortcut=object()
        def advance():
            if self._shortcut is not token:return
            if epoch!=self.router.generation or self.visible or win.foreground()!=target or not pf.is_macro(self.cfg,app) or self.router.excluded(target):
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
            if self.is_own(target) or self.visible:return
            if target==self.last_window and not self.router.pause_fullscreen:return
            kind=win.window_class(target[0])
            if kind in ('Shell_TrayWnd','Shell_SecondaryTrayWnd','NotifyIconOverflowWindow','#32768'):return
            blocked=self.router.excluded(target)
            changed=blocked!=self.auto_paused
            if changed:
                self.auto_paused=blocked
                if blocked:
                    self.router.cancel_active_keys()
                    self.stop_shortcuts()
            if not changed and target==self.last_window:return
            name=win.window_app(target,kind).lower()
            self.last_window=target if name else None
            if name!=self.app or changed:
                self.app=name
                self.refresh_mode()
        finally:self.watch_timer=self.root.after(300,self.watch)
    def app_label(self):
        return tr('全局默认') if self.app==model.GLOBAL else self.app
    def refresh_mode(self):
        if self.icon:
            self.icon.icon=self.mode_image()
            mode=tr('宏模式' if pf.is_macro(self.cfg,self.app) else '数字模式')
            if not self.cfg.get('keyboard_enabled',True):mode=tr('控制中心')
            if self.paused or self.auto_paused or self.app in self.cfg.get('excluded_apps',()):
                mode='Paused' if self.cfg.get('language')=='en' else '已暂停'
            self.icon.title='OrbitPad  ·  '+mode+('  ·  '+self.app_label()[:24] if self.cfg.get('global_follow',True) else '')
            self.icon.update_menu()
    def quick_mode(self,target,epoch,name,when):
        if self.visible or self.busy or self.router.generation!=epoch or self.router.mode_key!=name or self.is_own(target):return
        if time.monotonic()-when>.6 or not target[0] or target[1]==os.getpid() or win.foreground()!=target:return
        app=win.window_app(target).lower()
        if not app or win.foreground()!=target:return
        self.app=app
        self.toggle()
    def toggle(self):
        if self.visible:self.cancel()
        if self.paused or self.auto_paused:return
        if not self.cfg.get('keyboard_enabled',True):return
        if self.app in self.cfg.get('excluded_apps',()):return
        if self.editor:
            self.editor.lift()
            self.notice('请在键盘配置中选择模式，保存并应用后生效')
            return
        draft=pf.copy.deepcopy(self.cfg)
        app=getattr(self,'app','')
        try:
            pf.set_mode(draft,app,not pf.is_macro(draft,app))
            self.cfg=session.persist(draft)
            self.actions.reset()
        except (OSError,ValueError) as e:self.notice(str(e));return
        self.refresh_mode()
        self.notice((app+' · ' if self.cfg['follow'] else '')+('宏模式 · 1–9 执行快捷键' if pf.is_macro(self.cfg,app) else '数字模式 · 1–9 输入数字'))
    def mode_image(self):
        with Image.open(Path(__file__).with_name('kine.ico')) as icon:
            size=win.u.GetSystemMetrics(49)
            im=icon.ico.getimage((size,size)).convert("RGBA") if (size,size) in icon.ico.sizes() else icon.resize((size,size),Image.Resampling.LANCZOS)
        if self.paused or self.auto_paused:
            ImageDraw.Draw(im).ellipse((size*2//3,size*2//3,size-1,size-1),fill='#ff838e',outline='#171a21')
        elif pf.is_macro(self.cfg,self.app):
            ImageDraw.Draw(im).ellipse((size*2//3,size*2//3,size-1,size-1),fill='#ffca83',outline='#171a21',width=1)
        return im
    def tray(self):
        im=self.mode_image()
        def cb(op):
            return lambda icon,item:self.router.q.put((op,None))
        item=pystray.MenuItem
        self.icon=pystray.Icon('OrbitPad',im,'OrbitPad',pystray.Menu(
            item(lambda item:tr('控制中心'),cb('edit'),default=True),
            item(lambda item:('Pause shortcuts' if self.cfg.get('language')=='en' else '暂停快捷操作'),
                 cb('pause'),checked=lambda item:self.paused),
            item(lambda item:tr('宏模式')+(' · '+self.app_label()[:22] if self.cfg['follow'] else ''),
                 cb('toggle'),checked=lambda item:pf.is_macro(self.cfg,self.app),
                 visible=lambda item:not (self.paused or self.auto_paused) and self.cfg.get('keyboard_enabled',True) and self.app not in self.cfg.get('excluded_apps',())),
            item(lambda item:tr('退出 OrbitPad'),cb('quit'))))
        self.refresh_mode()
        threading.Thread(target=self.icon.run,daemon=True).start()
    def quit(self):
        if getattr(self,"via_busy",False):return
        if getattr(self,'studio',False) and self.editor:
            self.editor.request_close()
            return
        pad_runner.stop(self)
        self.actions.reset()
        if getattr(self,"exit_fade",None):self.exit_fade.close()
        self.meter.close()
        self.pin_hint.close()
        self.finish_dial()
        self.router.close_menu()
        self.router.stop.set()
        if self.icon:self.icon.stop()
        self.root.destroy()
        return True

if __name__=='__main__':
    if sys.argv[1:]==['--check-https']:
        # Offline packaging smoke test, before data directories and input hooks.
        import ssl
        try:ctx=ssl.create_default_context()
        except Exception:sys.exit(1)
        sys.exit(0 if ctx.check_hostname and ctx.verify_mode==ssl.CERT_REQUIRED else 1)
    if '--studio' in sys.argv:
        import studio_window
        sys.exit(studio_window.main())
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
    center=Center(root,studio=True)
    center.tray()
    center.router.start()
    center.mouse.configure(center.cfg)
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
