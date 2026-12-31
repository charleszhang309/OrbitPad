"""Per-device raw event routing. Timing state belongs to a device, never to a shared VK."""
import json,time
import pad_devices as dev

def routes():
    result={};conflicts=set()
    for file in dev.folder().glob('*.json'):
        try:
            entry=json.loads(file.read_text('utf8'))
            if not entry['active'] or entry['device']!=file.stem:continue
            for path in entry['paths']:
                if path in result:conflicts.add(path)
                result[path]=(file.stem,entry['plan'])
        except (ValueError,KeyError,TypeError,OSError):continue
    return {k:v for k,v in result.items() if k not in conflicts}

class Gesture:
    def __init__(self):
        self.down={}
        self.pending={}
    def cancel(self,uid):
        self.pending.pop(uid,None)
        for key in list(self.down):
            if key[0]==uid:self.down.pop(key)
    def tick(self,now):
        ready=[]
        for uid,(due,action) in list(self.pending.items()):
            if now>=due:
                del self.pending[uid]
                ready.append(action)
        for key,(start,action,mode) in list(self.down.items()):
            if mode==2 and now-start>=.48:
                ready.append(action)
                self.down[key]=(start,action,-1)
        return ready
    def feed(self,uid,plan,name,up,target,epoch,now,active):
        ready=self.tick(now)
        key=uid,name
        if not up:
            if key in self.down:return ready
            if name in plan['bindings']:role,code=plan['bindings'][name]
            elif name in plan['native'] and active:role,code=name,None
            else:return ready
            action=(uid,role,code,target,epoch,now)
            mode=plan['gesture'] if role=='启动' and not active else 0
            if mode==1 and uid in self.pending:
                _,prev=self.pending.pop(uid)
                if prev[3:5]==action[3:5]:mode=0
            self.down[key]=(now,action,mode)
            return ready
        if key not in self.down:return ready
        start,action,mode=self.down.pop(key)
        if mode<0 or action[3:5]!=(target,epoch):return ready
        if active and now-start>=.48 and action[1] in ('+','Enter'):
            action=(uid,'*' if action[1]=='+' else '0',*action[2:])
        if mode==0:ready.append(action)
        else:
            fallback=(uid,'还原',*action[2:])
            if mode==1:self.pending[uid]=(now+.32,fallback)
            else:ready.append(fallback)
        return ready

def dispatch(center,action):
    import pad_win as win
    import pad_profiles as pf
    uid,role,code,target,epoch,started=action
    r=center.router
    if epoch!=r.generation or target!=win.foreground():return
    if not center.visible and r.excluded(target):return
    if role in ('顺时针','逆时针') and not getattr(center,'cfg',{}).get('wheel_enabled',True):
        if code in (169,170):win.volume(-1 if code==169 else 1)
        elif code in dev.VK:win.replay(target,code,dev.VK[code])
        return
    if center.visible:
        if r.owner!=uid or target[0]!=r.menu:return
        if role=='启动':center.cancel()
        elif role in ('/','*','0'):r.q.put(('ring',({'/':-1,'*':1,'0':0}[role],epoch)))
        elif role in ('顺时针','逆时针'):center.encoder_cycle(1 if role=='顺时针' else -1)
        else:center.pad(role)
    elif role=='启动':center.open(target,uid)
    elif role in ('顺时针','逆时针'):
        center.encoder((target,-1 if role=='顺时针' else 1,epoch,started))
    elif role in pf.DIGITS and pf.is_macro(center.cfg,win.window_app(target).lower()):
        center.actions.release(uid,(role,target,epoch,started))
    elif code in dev.VK:
        if not win.replay(target,code,dev.VK[code]):center.notice('原键未发送，请检查修饰键或窗口权限')
