"""Compile a default VIA layout into a bounded set of base-layer changes."""
import hashlib,json,os,time
from pathlib import Path
import pad_profiles as pf

GESTURES=('单击替换','双击打开','长按打开')
NAV={84:'/',85:'*',86:'-',87:'+',88:'Enter',98:'0'}
VK={**{i:65+i-4 for i in range(4,30)},**dict(zip(range(30,40),map(ord,'1234567890'))),
    **dict(zip(range(40,45),(13,27,8,9,32))),**{i:i+54 for i in range(58,70)},
    83:144,84:111,85:106,86:109,87:107,88:13,98:96,99:110,**{i:i+8 for i in range(89,98)}}
LABEL={**NAV,83:'Num',99:'.',**{i:str(i-88) for i in range(89,98)}}
ROLES=['启动','-','+','Enter','/','*','0',*pf.DIGITS]

def pos(k):
    return k['label'].split(' ')[0].strip()

def recommend(p,base=None):
    keys=p['keys']
    ids=[i for i,k in enumerate(keys) if k['switch']]
    if not ids:raise ValueError('没有可用按键')
    if base is not None:
        ids=[i for i in ids if base[pos(keys[i])] in VK]
    if not ids:return {}
    # Never assume which part of a large board belongs to the user.
    if len(keys)>32:return {}
    ids.sort(key=lambda i:(keys[i]['y'],keys[i]['x']))
    if base is not None:
        numeric={i:LABEL[base[pos(keys[i])]] for i in ids if base[pos(keys[i])] in LABEL}
        if sum(r in pf.DIGITS for r in numeric.values())>=5:
            out={}
            for i,r in numeric.items():
                if r!='.' and r not in out.values():out[i]='启动' if r=='Num' else r
            if '启动' not in out.values():out[ids[0]]='启动'
            return out
    if len(ids)==21 and base is None and p['rows']==6 and p['cols']==4:
        return dict(zip(ids[4:],['启动','/','*','-','7','8','9','+','4','5','6','1','2','3','Enter','0']))
    if len(ids)==17 and base is None:
        return dict(zip(ids,['启动','/','*','-','7','8','9','+','4','5','6','1','2','3','Enter','0']))
    if len(ids)<=9:
        return dict(zip(ids,['启动','+','Enter','-','*','/','0','1','2']))
    return dict(zip(ids,['启动',*'789456123','-','+']))

def compile_plan(p,roles,snap,gesture=0,wheel=None,layer=0):
    if gesture not in range(3) or not 0<=layer<snap['layers']:raise ValueError('触发方式或层无效')
    if list(roles.values()).count('启动')!=1:raise ValueError('请选择一个启动键')
    if len(set(roles.values()))!=len(roles):raise ValueError('功能重复')
    used=set(snap['map'].values())
    pool=iter(i for i in range(104,116) if i not in used)
    changes={};bindings={};native={}
    def bind(addr,role):
        code=next(pool,None)
        if code is None:raise ValueError('可用 F13–F24 不足，请减少选区或关闭旋钮接管')
        changes[addr]=code
        bindings['F'+str(code-91)]=[role,snap['map'][addr]]
    for i,role in sorted(roles.items()):
        if i<0 or i>=len(p['keys']) or role not in ROLES:raise ValueError('无效选区')
        k=p['keys'][i]
        if not k['switch']:raise ValueError('该位置只有旋钮')
        addr=f'{layer},'+pos(k)
        old=snap['map'][addr]
        if old not in VK:raise ValueError(f'{pos(k)} 是特殊键或层键，请换键')
        if NAV.get(old)==role:
            if sum(v==old for a,v in snap['map'].items() if a.startswith(f'{layer},'))!=1:
                raise ValueError('同层存在相同导航键，请缩小选区')
            native[role]=role
        else:bind(addr,role)
    if wheel is not None:
        if wheel not in p['encoders']:raise ValueError('旋钮不存在')
        for d in range(2):
            addr=f'{layer},{wheel},{d}'
            if snap['map'][addr] not in (0,0xA9,0xAA,*VK):
                raise ValueError('旋钮有特殊绑定，请保留原旋钮')
            bind(addr,['逆时针','顺时针'][d])
    return dict(changes=changes,bindings=bindings,native=native,gesture=gesture,layer=layer,
                roles={str(i):r for i,r in roles.items()},wheel=wheel)

def fingerprint(path):
    if isinstance(path,bytes):path=path.decode('utf8')
    return hashlib.sha256(path.lower().encode()).hexdigest()

def container(path):
    import ctypes as c,uuid
    if isinstance(path,bytes):path=path.decode('utf8')
    instance=path[4:].split('#{')[0].replace('#','\\')
    api=c.WinDLL('cfgmgr32')
    node=c.c_uint()
    if api.CM_Locate_DevNodeW(c.byref(node),instance,0):return
    key=c.create_string_buffer(uuid.UUID('8c7ed206-3f8a-4827-b3ab-ae9e1faefc6c').bytes_le+b'\x02\0\0\0')
    buf=c.create_string_buffer(16);size=c.c_uint(16);kind=c.c_uint()
    if api.CM_Get_DevNode_PropertyW(node,key,c.byref(kind),buf,c.byref(size),0)==0 and kind.value==13 and any(buf.raw):
        return buf.raw

def endpoints(p):
    import hid
    if not p['vid'] or not p['pid']:return []
    rows=hid.enumerate(p['vid'],p['pid'])
    def matches(page,usage):
        return [d for d in rows if (d.get('usage_page'),d.get('usage'))==(page,usage)]
    via=matches(0xff60,0x61)
    keyboards=matches(1,6)
    found=[]
    for d in via:
        cid=container(d['path'])
        if not cid or sum(container(r['path'])==cid for r in via)!=1:continue
        paths=[fingerprint(r['path']) for r in keyboards if container(r['path'])==cid]
        if paths:found.append(dict(id=fingerprint(d['path']),path=d['path'],paths=paths))
    return found

class Link:
    def __init__(self,h):self.h=h
    def request(self,*args):
        prefix=bytes(args)
        if self.h.write(b'\0'+prefix.ljust(32,b'\0'))!=33:raise IOError('VIA 发送失败')
        reply=bytes(self.h.read(32,700))
        if len(reply)!=32 or not reply.startswith(prefix):raise IOError('VIA 应答不匹配或超时')
        return reply
    def at(self,addr,code=None):
        l,r,c=addr.split(',')
        cmd=20 if r.startswith('e') else 4
        args=[int(l),int(r.lstrip('e')),int(c)]
        if code is not None:self.request(cmd+1,*args,code>>8,code&255)
        value=int.from_bytes(self.request(cmd,*args)[4:6],'big')
        if code is not None and code!=value:raise IOError('键位读回失败 '+addr)
        return value
    def read(self,p):
        version=int.from_bytes(self.request(1)[1:3],'big')
        if version not in (12,13):raise ValueError('仅支持标准 VIA 协议 12 / 13')
        n=self.request(17)[1]
        if not 1<=n<=16 or n*p['rows']*p['cols']>4096:raise ValueError('矩阵或层数过大')
        coords=[f'{r},{c}' for r in range(p['rows']) for c in range(p['cols'])]
        coords.extend(f'{e},{d}' for e in p['encoders'] for d in range(2))
        return dict(version=version,layers=n,map={a:self.at(a) for l in range(n) for x in coords for a in [f'{l},{x}']})

def folder():return pf.CONFIG.parent/'devices'
def atomic(file,data):
    file.parent.mkdir(parents=True,exist_ok=True)
    tmp=file.with_suffix('.tmp')
    with tmp.open('w',encoding='utf8') as f:
        json.dump(data,f,ensure_ascii=False)
        f.flush();os.fsync(f.fileno())
    tmp.replace(file)

def transfer(link,p,endpoint,snap=None,plan=None,restore=False):
    uid=endpoint['id']
    file=folder()/(uid+'.json')
    if restore:
        record=json.loads(file.read_text('utf8'))
        if record['device']!=uid or record['layout']!=p:raise ValueError('需要原设备及原布局')
        snap,plan=record['before'],record['plan']
    elif file.exists():raise ValueError('该设备已有配置，请先恢复再更改')
    checked=compile_plan(p,{int(i):r for i,r in plan['roles'].items()},snap,
                         plan['gesture'],plan['wheel'],plan['layer'])
    if checked!=plan:raise ValueError('键位计划不一致，已停止')
    old=snap['map'];new=old|plan['changes']
    now=link.read(p)
    if now!=dict(snap,map=now['map']) or set(now['map'])!=set(old) or any(
        v!=old[a] and (not restore or v!=new[a]) for a,v in now['map'].items()):
        raise ValueError('键位与预览或备份不符，已停止')
    if not restore:
        record=dict(device=uid,paths=endpoint['paths'],layout=p,before=snap,plan=plan,active=False)
        atomic(folder()/'backups'/f'{uid}-{time.time_ns()}.json',record)
        atomic(file,record)
    goal=old if restore else new
    touched=[]
    try:
        for a in plan['changes']:
            if now['map'][a]==goal[a]:continue
            if link.at(a)!=now['map'][a]:raise IOError('键位已改变')
            touched.append(a)
            link.at(a,goal[a])
        if link.read(p)!=dict(snap,map=goal):raise IOError('全量校验失败')
        if restore:file.unlink()
        else:atomic(file,dict(record,active=True))
    except Exception as err:
        try:
            for a in reversed(touched):
                if link.at(a)==goal[a]:link.at(a,now['map'][a])
            if link.read(p)!=now:raise IOError()
            if not restore:file.unlink()
        except Exception:
            raise IOError('恢复未完成，请重连原设备并使用「恢复」') from err
        raise IOError('操作失败，已校验回退 · '+str(err)) from err

def operate(p,uid,**kwargs):
    import hid
    endpoint=next((d for d in endpoints(p) if d['id']==uid),None)
    if not endpoint:raise ValueError('找不到唯一设备，请重新连接并刷新')
    if (p['vid'],p['pid'])==(0x36b0,0x3124):raise ValueError('KINE 已使用专用配置，通用向导不会覆盖')
    h=hid.device()
    h.open_path(endpoint['path'])
    try:
        link=Link(h)
        if not kwargs:return link.read(p)
        transfer(link,p,endpoint,**kwargs)
    finally:h.close()
