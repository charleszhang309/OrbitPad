"""Codex status observer. No approval responses, prompt logging, or HID access."""
import hashlib,json,os,sys,time
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
DATA=BASE/'data'
EVENTS=('UserPromptSubmit','PreToolUse','PermissionRequest','PostToolUse','Stop','Interrupt','SessionEnd')
def clean(p):
    name=p.get('hook_event_name')
    sid=p.get('session_id')
    if name not in EVENTS or not isinstance(sid,str) or not sid or p.get('agent_id'):
        return None
    def token(s):
        return hashlib.sha256(s.encode()).hexdigest()[:20] if isinstance(s,str) and s else ''
    question=str(p.get('tool_name','')).lower().endswith(('request_user_input_async','request_user_input'))
    return dict(event=name,session=token(sid),turn=token(p.get('turn_id')),question=question,
                failed=name=='Stop' and p.get('status') in ('failed','error'),at=time.time())

def submit(row):
    if not row or (DATA/'paused').exists(): return
    folder=DATA/'inbox'
    tmp=folder/f'{time.time_ns()}-{os.getpid()}.tmp'
    tmp.write_text(json.dumps(row),encoding='utf8')
    tmp.replace(tmp.with_suffix('.json'))
    beat=DATA/'heartbeat'
    if not beat.exists() or time.time()-beat.stat().st_mtime>6:
        import subprocess
        with open(os.devnull,'r+b') as null:
            subprocess.Popen([str(BASE/'env/Scripts/pythonw.exe'),'-E','-s',str(BASE/'bin/kine_service.py')],
                cwd=BASE,stdin=null,stdout=null,stderr=null,close_fds=True,
                creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP)

if __name__=='__main__':
    try:
        payload=sys.stdin.buffer.read()
        submit(clean(json.loads(payload.decode('utf-8-sig'))))
    except Exception:
        pass
    print('{}')
