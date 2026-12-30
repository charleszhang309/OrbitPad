"""Windows single-writer service for the verified USB status LED."""
import ctypes,json,os,time
from pathlib import Path
from kine_event import DATA,EVENTS
import hardware as hw
from coexist import check_controller
from lights import changes

PIN=os.environ.get('ORBITPAD_LED_DEVICE','')
BASELINE={1:(98,),2:(5,),3:(2,),4:(101,255)}

class Sessions:
    def __init__(self):
        self.active={}
        self.finished={}
        self.flash=None
    def accept(self,r,now):
        sid,t,e,at=r['session'],r['turn'],r['event'],r['at']
        if not sid or e not in EVENTS or not 0<=now-at<=30:return
        if t and (sid,t) in self.finished:return
        old=self.active.get(sid)
        if old and (at<old[2] or (old[0] and t and t!=old[0] and e!='UserPromptSubmit')):return
        if e in ('Stop','Interrupt','SessionEnd'):
            self.active.pop(sid,None)
            if t:self.finished[sid,t]=now
            if e=='Stop' and old and not self.active:
                self.flash=('error' if r.get('failed') else 'done',at+5)
            return
        if old and old[0] and old[0]!=t and t:self.finished[sid,old[0]]=now
        # Async question tools return before the human replies.
        if r.get('question') or (old and old[1]=='question' and e!='UserPromptSubmit'):
            state='question'
        else:
            state='waiting' if e=='PermissionRequest' else 'running'
        self.active[sid]=(t or (old and old[0]) or '',state,at)
        self.flash=None
    def state(self,now):
        self.active={k:v for k,v in self.active.items() if now-v[2]<1800}
        self.finished={k:v for k,v in self.finished.items() if now-v<120}
        if any(x[1] in ('waiting','question') for x in self.active.values()):return 'waiting'
        if self.active:return 'running'
        if self.flash and now<self.flash[1]:return self.flash[0]
        return 'idle'

def audit(kind,**fields):
    file=DATA/'activity.jsonl'
    if file.exists() and file.stat().st_size>512000:file.replace(DATA/'previous.jsonl')
    with file.open('a',encoding='utf8') as f:
        print(json.dumps(dict(at=time.time(),kind=kind,**fields)),file=f)

def target():
    xs=[x for x in hw.enum() if (x['vendor_id'],x['product_id'],x['usage_page'],x['usage'])==(hw.VID,hw.PID,0xff60,0x61)]
    if len(xs)!=1:return
    x=xs[0]
    if (hw.ident(x['path']),x['interface_number'],x['product_string'],x['release_number'])==(PIN,1,'LK-KINE',2):
        return x['path']

def snapshot(d):
    if hw.exchange(d,[1])[1:3]!=b'\x00\x0c':raise ValueError('version')
    return {i:tuple(hw.exchange(d,[8,2,i])[3:3+len(v)]) for i,v in BASELINE.items()}

def apply(path,state,prior):
    import hid
    check_controller(path,resident=True)
    d=hid.device()
    d.open_path(path)
    try:
        current=snapshot(d)
        if current!=BASELINE and current!=prior:raise ValueError('external change')
        if state=='restore':
            values=BASELINE
        else:
            values={**BASELINE,**changes(current,state)[0]}
        count=0
        for i in (4,1,2):
            v=values[i]
            if current[i]==v:continue
            check_controller(path,resident=True)
            if state!='restore' and (DATA/'paused').exists():raise InterruptedError()
            hw.exchange(d,[7,2,i,*v])
            count+=1
            if tuple(hw.exchange(d,[8,2,i])[3:3+len(v)])!=v:raise IOError('readback')
        if snapshot(d)!=values:raise IOError('final verification')
        audit('verified',state=state,values=values,changes=count)
        return values
    finally:d.close()

def supervisor():
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.restype=ctypes.c_void_p
    mutex=k.CreateMutexW(None,False,'Local\\KINEBridge03Status-'+os.environ['USERNAME'])
    if not mutex or ctypes.get_last_error()==183:return
    sessions=Sessions()
    beat=DATA/'heartbeat'
    status=DATA/'status.json'
    prior=None
    if status.exists():
        try:
            prev=json.loads(status.read_text())
            if prev['applied'] in ('running','waiting','done','idle','error'):
                prior={**BASELINE,**changes({},prev['applied'])[0]}
        except (ValueError,KeyError):pass
    connected=False
    applied=None
    blocked=False
    last=scan=pulse=0
    audit('start',pid=os.getpid())
    try:
        while not (DATA/'paused').exists():
            now=time.time()
            for f in sorted((DATA/'inbox').glob('*.json')):
                try:
                    r=json.loads(f.read_text())
                    sessions.accept(r,time.time())
                    audit('event',name=r['event'],question=bool(r.get('question')))
                except (OSError,ValueError,KeyError,TypeError):pass
                finally:f.unlink(missing_ok=True)
            wanted=sessions.state(now)
            if now>=scan:
                try:path=target()
                except OSError:path=None
                scan=now+2
                if not path:
                    connected=False
                    applied=None
                elif not connected:
                    connected=True
                    blocked=False
            if connected and not blocked and applied!=wanted and now-last>=.8:
                try:
                    if target()!=path:raise IOError('changed path')
                    prior=apply(path,wanted,prior)
                    applied=wanted
                except Exception as exc:
                    blocked=True
                    audit('paused-write',reason=str(exc)[:150])
                last=time.time()
                pulse=0
            if now>=pulse:
                temp=status.with_suffix('.tmp')
                temp.write_text(json.dumps(dict(pid=os.getpid(),connected=connected,blocked=blocked,
                    wanted=wanted,applied=applied,active=len(sessions.active),at=time.time())))
                temp.replace(status)
                beat.touch()
                pulse=now+2
            time.sleep(.12)
    finally:
        try:
            if not blocked and connected and prior and target()==path:apply(path,'restore',prior)
        finally:
            beat.unlink(missing_ok=True)
            audit('stop')

if __name__=='__main__':supervisor()
