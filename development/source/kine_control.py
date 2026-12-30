"""Local controls for the installed KINE status service."""
import json,sys,subprocess,time
from kine_event import DATA,BASE
from lights import LABELS

def online():
    beat=DATA/'heartbeat'
    return beat.exists() and time.time()-beat.stat().st_mtime<7

def main(action):
    flag=DATA/'paused'
    if action=='pause':
        flag.touch()
        for _ in range(50):
            if not online():break
            time.sleep(.15)
    elif action=='resume':
        flag.unlink(missing_ok=True)
        if not online():
            subprocess.Popen([str(BASE/'env/Scripts/pythonw.exe'),'-E','-s',str(BASE/'bin/kine_service.py')],
                cwd=BASE,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP)
            time.sleep(1)
    elif action!='status':raise SystemExit('status | pause | resume')
    if flag.exists():
        print('正在停止' if online() else '已暂停，Hook 将忽略事件')
    elif not online():print('等待下次 Codex 事件启动')
    else:
        s=json.loads((DATA/'status.json').read_text())
        print('USB 已识别' if s['connected'] else '等待指定 USB 设备')
        print('写灯已暂停，请查看日志' if s['blocked'] else LABELS.get(s['applied'],'暂无读回'))
        print('活动会话',s['active'])
if __name__=='__main__':main(sys.argv[1])
