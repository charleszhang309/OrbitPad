"""Action identifiers are data, never executable commands."""
import threading,time,subprocess,os
import pad_profiles as pf
import pad_win as win
from pad_composer import perform

DEFAULTS={'1':['分析问题','请分析当前问题，列出可能原因和判断依据，先不要修改。'],
          '2':['继续执行','请按照刚才确认的方案继续执行，完成后汇报结果。'],
          '3':['检查结果','请复查刚才的修改，运行相关测试，说明剩余风险。']}
BUILTINS={'voice':'按住听写','capture':'区域截图','paste':'粘贴','sky':'启动 Skydive',
          'prev':'上一对话','next':'下一对话','new':'新建对话','skill':'技能菜单'}
KEYS={'prev':[17,18,37],'next':[17,18,39],'new':[17,78],'paste':[17,86],'capture':[91,16,83]}
def setup(cfg):
    from copy import deepcopy
    prompts=cfg.setdefault('prompts',deepcopy(DEFAULTS))
    if not isinstance(prompts,dict) or len(prompts)>50:raise ValueError('最多 50 条提示词')
    for k,p in prompts.items():
        if not k.isdecimal() or not isinstance(p,list) or len(p)!=2 or not all(isinstance(v,str) and v.strip() and v.isprintable() for v in p) or len(p[0])>12 or len(p[1])>2000:
            raise ValueError('提示词需要 1–12 字名称和 1–2000 字单行正文')
    dynamic=cfg.get('dynamic_prompts',[])
    if not isinstance(dynamic,list) or any(not isinstance(i,str) or i not in prompts for i in dynamic):
        raise ValueError('提示词变量设置无效')
    return prompts

def catalog(cfg,direct):
    items={'OP:P'+k:v[0] for k,v in setup(cfg).items()}
    items.update({'OP:'+k:v for k,v in BUILTINS.items() if direct or k!='voice'})
    if direct:items.update({'OP:L'+name:'切层 · '+name for name in pf.names(cfg)})
    return items

def assign(cfg,section,index,key,name,code):
    row=cfg[section][index]
    if section=='direct':
        ident=pf.names(cfg)[index]+'|'+key
        saved=cfg.setdefault('layer_taps',{})
        if code.startswith('OP:L'):
            if not row[key][1].startswith('OP:L'):
                if row[key][1]=='OP:voice':raise ValueError('听写需要按住，请先选择其他功能键')
                saved[ident]=list(row[key])
        else:saved.pop(ident,None)
    row[key]=[name,code]

def assistant(cfg):
    titles=catalog(cfg,True)
    layout={'7':'prev','8':'new','9':'next','4':'P1','5':'voice','6':'P2','1':'capture','2':'P3','3':'skill'}
    if not all('OP:'+v in titles for v in layout.values()):raise ValueError('默认提示词已移除，请手动分配动作')
    if cfg.get('schema_version'):
        import studio_schema as model
        if 'AI 助手' in pf.names(cfg):raise ValueError('已有同名圆盘')
        for app in ('codex','chatgpt'):
            if app not in cfg['rules']:model.add_app(cfg,app,0)
        other=model.app_wheels(cfg,'chatgpt')
        if len(other)>=6:raise ValueError('ChatGPT 圆盘已满，请先移除一个关联')
        i=model.add_wheel(cfg,'codex','AI 助手')
        model.set_wheels(cfg,'chatgpt',other+[i])
    else:
        other=pf.rings(cfg,'chatgpt')
        if len(other)>=6:raise ValueError('ChatGPT 圆盘已满，请先移除一个关联')
        i=pf.add_ring(cfg,'codex','AI 助手')
        cfg['extras']['chatgpt']=other[1:]+[i]
    for k,v in layout.items():
        row=[titles['OP:'+v],'OP:'+v]
        cfg['direct'][i][k]=row.copy()
        cfg['layers'][i][k]=row.copy() if v!='voice' else ['粘贴','OP:paste']
    # Key 2 is reserved for unlocking when used as a layer modifier.
    cfg['direct'][i]['8']=cfg['direct'][i]['2'].copy()
    cfg['direct'][i]['2']=['新建对话','OP:new']
    if cfg.get('schema_version'):
        cfg['direct'][i]['3']=[BUILTINS['sky'],'OP:sky']
        cfg['direct'][i]['2']=['解锁返回','']
    return i

class Engine:
    def __init__(self,center):
        self.c=center
        self.pressed={}
        self.holds={}
        self.locked={}
        self.taps={}
        self.window=None
        self.worker=None
        self.voice_vk=None
        self.voice=None
        self.cancel=threading.Event()
    def reset(self):
        self.cancel.set()
        self.voice=None
        self.pressed.clear()
        self.holds.clear()
        self.locked.clear()
        self.taps.clear()
        self.window=None
    def cancel_device(self,uid):
        if self.voice and self.voice[0]==uid:
            self.cancel.set()
            self.voice=None
        for table in (self.holds,self.locked,self.taps):
            table.pop(uid,None)
        for key in list(self.pressed):
            if key[0]==uid:self.pressed.pop(key,None)
    def flush(self,uid):
        key,_,data,layer=self.taps.pop(uid)
        backup=self.c.cfg.get('layer_taps',{}).get(pf.names(self.c.cfg)[layer]+'|'+key)
        if backup and backup[1]:self.c.direct(data,layer,backup)
    def check(self):
        if self.voice and self.voice_vk and time.monotonic()-self.voice_since>.25 and not win.u.GetAsyncKeyState(self.voice_vk)&0x8000:
            self.cancel.set()
            self.voice=None
        if self.window and self.window!=(win.foreground(),self.c.router.generation):self.reset()
        for uid,(_,when,_,_) in list(self.taps.items()):
            if time.monotonic()-when>.35:self.flush(uid)
    def notify(self,msg):self.c.router.q.put(('action_notice',msg))
    def execute(self,action,target,token=None):
        if win.foreground()!=target:return
        code=action[3:]
        if code.startswith('P') and code[1:] in self.c.cfg.get('dynamic_prompts',[]):
            import pad_content
            pad_content.start(self.c,target,'prompt',self.c.cfg['prompts'][code[1:]][1])
            return
        if code not in ('paste','capture') and not win.codex_app(target[1]):
            self.notify('此动作仅用于 Codex 桌面端')
            return
        if self.worker and self.worker.is_alive():
            self.notify('上一条输入或听写尚未结束')
            return
        if code in KEYS:
            if not win.send_keys(target,KEYS[code]):self.notify('快捷键未执行，请松开修饰键')
        elif code=='sky':
            try:subprocess.Popen([os.path.join(os.environ['WINDIR'],'explorer.exe'),r'shell:AppsFolder\OpenAI.Codex_2p2nqsd0c76g0!Skydive'])
            except OSError:self.notify('未找到 Skydive')
        elif code=='voice' or code=='skill' or code.startswith('P'):
            if code=='voice' and token is None:return
            text=None if code=='voice' else '$' if code=='skill' else self.c.cfg['prompts'][code[1:]][1]
            self.cancel=threading.Event()
            self.voice=token if text is None else None
            if self.voice:
                uid,key=token
                keys=pf.DIRECT if uid=='kine' else {k:v[0] for ident,plan in self.c.router.routes.values() if ident==uid for k,v in plan['bindings'].items()}
                self.voice_vk=next((111+int(k[1:]) for k,v in keys.items() if v==key),None)
                self.voice_since=time.monotonic()
            self.window=target,self.c.router.generation
            self.worker=threading.Thread(target=perform,args=(target,text,self.cancel,self.notify),daemon=False)
            self.worker.start()
    def press(self,uid,key,target,epoch,now):
        token=uid,key
        if token in self.pressed or self.c.visible or self.c.busy or target[1]==os.getpid():return
        if target[1]==getattr(getattr(self.c,'editor',None),'pid',None):return
        if target!=win.foreground() or epoch!=self.c.router.generation:return
        app=win.window_app(target).lower()
        cfg=self.c.cfg
        if not pf.is_macro(cfg,app):return
        self.window=target,epoch
        base=pf.macro_layer(cfg,app)
        action=cfg['direct'][base][key][1]
        if uid in self.taps and (self.taps[uid][0]!=key or now-self.taps[uid][1]>.35):self.flush(uid)
        if action.startswith('OP:L'):
            idx=pf.names(cfg).index(action[4:])
            self.holds[uid]=[key,idx,now,False]
            self.pressed[token]=(None,action)
            return
        if uid in self.holds:
            self.holds[uid][3]=True
            self.taps.pop(uid,None)
        layer=self.holds[uid][1] if uid in self.holds else self.locked.get(uid,base)
        action=cfg['direct'][layer][key][1]
        self.pressed[token]=(layer,action)
        if action=='OP:voice':self.execute(action,target,token)
    def release(self,uid,data,when=None):
        key,target,epoch,started=data
        token=uid,key
        if token==self.voice:self.cancel.set();self.voice=None
        pair=self.pressed.pop(token,None)
        if not pair:
            self.c.direct(data)
            return
        layer,action=pair
        if target!=win.foreground() or epoch!=self.c.router.generation:
            self.reset()
            return
        if layer is None:
            held=self.holds.get(uid)
            if not held or held[0]!=key:return
            del self.holds[uid]
            now=time.monotonic() if when is None else when
            if held[3] or now-held[2]>.4:
                self.taps.pop(uid,None)
                return
            if uid in self.locked and self.locked[uid]==held[1]:
                self.locked.pop(uid);self.notify('已返回基础层')
            elif uid in self.taps and self.taps[uid][0]==key and now-self.taps[uid][1]<=.35:
                self.locked[uid]=held[1]
                self.taps.pop(uid)
                self.notify('已锁定 · '+pf.names(self.c.cfg)[held[1]])
            else:self.taps[uid]=(key,now,data,pf.macro_layer(self.c.cfg,win.window_app(target).lower()))
        elif action!='OP:voice':self.c.direct(data,layer)
