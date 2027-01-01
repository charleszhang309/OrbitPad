"""OrbitPad desktop profiles. No firmware access. One chord per slot."""
from pathlib import Path
import json,os,copy,sys
ROOT=Path(__file__).resolve().parents[1]
if getattr(sys,'frozen',False):
    ROOT=Path(os.environ['LOCALAPPDATA'])/('KINEBridge03' if '--legacy-data' in sys.argv else 'OrbitPad')
CONFIG=ROOT/'data'/'pad.json'
RING='89632147'
KEYS=RING+'50/*'
LAYERS=('Codex','编辑','浏览器','VS Code','工作区','自定义')
ACCENTS=('#6be6cc','#a8b9ff','#ffc47b','#77ccff','#ecacff','#f5df82')
APPS={'codex':0,'chatgpt':0,'notepad':1,'winword':1,'chrome':2,'msedge':2,'firefox':2,'brave':2,'code':3,'explorer':4}
DEFS=[
'新建对话:Ctrl+N|置顶 2:Alt+2|待处理:Ctrl+Alt+A|推理强度:Ctrl+Shift+M|选择模型:Alt+M|审查面板:Ctrl+Shift+G|文件搜索:Ctrl+P|置顶 1:Alt+1|搜索 ChatGPT:Ctrl+Shift+P|切换侧栏:Ctrl+B|项目选择:Ctrl+Alt+Shift+O|对话查找:Ctrl+F',
'全选:Ctrl+A|复制:Ctrl+C|粘贴:Ctrl+V|重做:Ctrl+Y|保存:Ctrl+S|撤销:Ctrl+Z|剪切:Ctrl+X|查找:Ctrl+F|替换:Ctrl+H|纯文本粘贴:Ctrl+Shift+V|行首:Home|行尾:End',
'新标签页:Ctrl+T|下一标签:Ctrl+Tab|前进:Alt+Right|放大:Ctrl+=|刷新:Ctrl+R|缩小:Ctrl+-|后退:Alt+Left|上一标签:Ctrl+Shift+Tab|地址栏:Ctrl+L|恢复标签:Ctrl+Shift+T|页面查找:Ctrl+F|书签:Ctrl+D',
'快速打开:Ctrl+P|下一标签:Ctrl+Tab|侧边栏:Ctrl+B|转到行:Ctrl+G|保存:Ctrl+S|全局搜索:Ctrl+Shift+F|编辑器组:Ctrl+1|上一标签:Ctrl+Shift+Tab|命令面板:Ctrl+Shift+P|问题列表:Ctrl+Shift+M|注释:Ctrl+/|符号搜索:Ctrl+Shift+O',
'上级目录:Alt+Up|下一标签:Ctrl+Tab|前进:Alt+Right|新建窗口:Ctrl+N|选择路径:Alt+D|详细信息:Alt+Shift+P|后退:Alt+Left|上一标签:Ctrl+Shift+Tab|搜索:Ctrl+F|新标签页:Ctrl+T|地址栏:Ctrl+L|刷新:F5',
'|'.join(['未分配:']*12)]
VK={c:ord(c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'}
VK.update({'Tab':9,'Space':32,'Home':36,'End':35,'Left':37,'Up':38,'Right':39,'Down':40,'PageUp':33,'PageDown':34,'/':191,'-':189,'=':187,',':188,'.':190,'[':219,']':221})
VK.update({f'F{i}':111+i for i in range(1,25)})
MOD={'Ctrl':17,'Alt':18,'Shift':16}
def chord(s):
    if not s.strip():return '',[]
    parts=[a.strip().title() for a in s.split('+')]
    mods,key=parts[:-1],parts[-1]
    key={'Pageup':'PageUp','Pagedown':'PageDown'}.get(key,key)
    if key not in VK or any(m not in MOD for m in mods) or len(set(mods))!=len(mods):
        raise ValueError('快捷键格式无效，例如 Ctrl+Shift+P')
    if not mods and (len(key)==1 or key in ('Tab','Space')):raise ValueError('字符键需配合 Ctrl、Alt 或 Shift')
    mods=[m for m in MOD if m in mods]
    text='+'.join(mods+[key])
    if text in ('Ctrl+Alt+Space','Alt+F4','Alt+Tab'):raise ValueError('该组合为系统或菜单保留')
    return text,[MOD[m] for m in mods]+[VK[key]]
def defaults():
    return dict(auto=True,layer=0,layers=[dict(zip(KEYS,[x.split(':') for x in row.split('|')])) for row in DEFS])
def valid_color(value):
    import re
    return isinstance(value,str) and bool(re.fullmatch(r'#[0-9a-fA-F]{6}',value))

MODE_KEYS=('Pause','Scroll','Print','Off')
def validate(cfg):
    if not isinstance(cfg,dict):raise ValueError('配置无效')
    if any(type(cfg.get(k,False)) is not bool for k in ('pause_fullscreen','pause_hotkey')):
        raise ValueError('暂停开关配置无效 / Invalid pause setting')
    if 'excluded_apps' in cfg:
        cfg['excluded_apps']=exclusions(cfg['excluded_apps'])
    for section in ('rules','wheel_style','wheels','icons','via','theme','app_labels','layer_taps','extras','keyboard_rings'):
        if section in cfg and not isinstance(cfg[section],dict):raise ValueError('配置无效')
    for section in ('icons','via'):
        if any(not isinstance(row,dict) for row in cfg.get(section,{}).values()):raise ValueError('配置无效')
    for icons in cfg.get('icons',{}).values():
        if any(not isinstance(data,str) or len(data)>40000 for data in icons.values()):raise ValueError('图标格式无效')
    for section in ('titles','layers','direct','packs'):
        if section in cfg and not isinstance(cfg[section],list):raise ValueError('配置无效')
    if any(not isinstance(item,dict) or not isinstance(item.get('profiles'),list)
           or not isinstance(item.get('id'),str) or not isinstance(item.get('name'),str)
           or type(item.get('version')) is not int or not valid_color(item.get('color'))
           or any(not isinstance(r,dict) or not isinstance(r.get('title'),str)
                  or not isinstance(r.get('keys'),dict) for r in item['profiles'])
           for item in cfg.get('packs',[])):raise ValueError('配置包无效')
    for flag in ('compact','hide_tabs','meter','single','desktop_macro','keyboard_enabled','mouse_enabled','mouse_release','mouse_hold_click'):
        if flag in cfg and type(cfg[flag]) is not bool:raise ValueError('输入开关配置无效')
    from pad_mouse import validate_mouse
    validate_mouse(cfg)
    if cfg.get('mode_key','Pause') not in MODE_KEYS:raise ValueError('模式切换键无效')
    for app,pair in cfg.setdefault('wheels',{}).items():
        if app!=app_id(app) or len(pair)!=2:raise ValueError('滚轮配置无效')
        cfg['wheels'][app]=[wheel_key(x) for x in pair]
    cfg.setdefault('icons',{})
    theme=cfg.setdefault('theme',{})
    for field,default,options in [('scale',100,(75,85,100,110,125)),('opacity',100,(65,75,85,95,100)),('count',8,(4,6,8,10,12)),('color','自动',('自动',*ACCENTS))]:
        if field=='color' and valid_color(theme.get(field)):continue
        if theme.setdefault(field,default) not in options:raise ValueError('圆盘外观配置无效')
    cfg.setdefault('compact',False)
    cfg.setdefault('hide_tabs',False)
    cfg.setdefault('packs',[])
    cfg.setdefault('extras',{})
    cfg.setdefault('titles',[])
    import pad_actions,pad_catalog,studio_schema
    additional=pad_catalog.tokens(cfg)
    wheel_actions=pad_actions.catalog(cfg,False)|additional
    import pad_web
    wheel_actions.update(pad_web.ACTIONS)
    direct_actions=pad_actions.catalog(cfg,True)|additional
    taps=cfg.get('layer_taps',{})
    for ident,(name,action) in list(taps.items()):
        title,_,key=ident.rpartition('|')
        if title not in names(cfg) or key not in DIGITS or not cfg['direct'][names(cfg).index(title)][key][1].startswith('OP:L'):
            del taps[ident]
        elif action.startswith(('OP:','OD:','OM:','OX:','OW:','OR:')):
            if action not in wheel_actions:raise ValueError('组合键的原动作已失效')
        else:sequence(action)
    total=len(names(cfg))
    if not isinstance(cfg['auto'],bool) or cfg['layer'] not in range(total) or len(cfg['layers'])!=total:raise ValueError('配置无效')
    for layer in cfg['layers']:
        if not set(KEYS)<=set(layer)<=set(studio_schema.KEYS):raise ValueError('按键配置不完整')
        for k in layer:
            label,s=layer[k]
            if not label.strip() or len(label)>12:raise ValueError('按键名称请使用 1–12 个字符')
            from pad_lightroom import ACTIONS
            layer[k]=[label.strip(),s if s in ACTIONS or s in wheel_actions else chord(s)[0]]
    cfg.setdefault('follow',False)
    rules=cfg.setdefault('rules',{})
    if not isinstance(cfg['follow'],bool) or not isinstance(rules,dict):raise ValueError('自动模式配置无效')
    for name,pair in rules.items():
        if name!=app_id(name) or not name or len(pair)!=2 or type(pair[0])!=bool or type(pair[1])!=int or pair[1] not in range(total):
            raise ValueError('应用规则无效')
    cfg.setdefault('macro',False)
    if not isinstance(cfg['macro'],bool):raise ValueError('模式无效')
    if 'direct' not in cfg:
        cfg['direct']=[{k:list(row[k]) for k in DIGITS} for row in cfg['layers']]
        for row in cfg['direct']:
            for k in DIGITS:
                try:sequence(row[k][1])
                except ValueError:row[k]=['未分配','']
    if len(cfg['direct'])!=total:raise ValueError('宏配置不完整')
    for i,row in enumerate(cfg['direct']):
        if set(row)!=set(DIGITS):raise ValueError('宏键位不完整')
        for k in DIGITS:
            label,text=row[k]
            try:
                if not 1<=len(label.strip())<=12:raise ValueError('名称需 1–12 个字符')
                if text.startswith('OP:') and text not in direct_actions:raise ValueError('动作或目标层已移除，请重新分配')
                row[k]=[label.strip(),text if text in direct_actions else ' > '.join(sequence(text))]
            except ValueError as e:raise ValueError(f'{names(cfg)[i]} 键 {k} · {e}') from e
    studio_schema.validate(cfg)
    return cfg
def load():
    cfg=validate(json.loads(CONFIG.read_text(encoding='utf8'))) if CONFIG.exists() else first_run()
    if cfg['layers'][0]['5']==['命令菜单','Ctrl+Shift+P']:
        cfg['layers'][0]['5'][0]='搜索 ChatGPT'
    return cfg
def save(cfg):
    cfg=validate(copy.deepcopy(cfg))
    CONFIG.parent.mkdir(parents=True,exist_ok=True)
    p=CONFIG.with_suffix('.tmp')
    p.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf8')
    p.replace(CONFIG)
    return cfg
def layer_for(cfg,exe):
    if (cfg.get('follow') or cfg.get('auto')) and exe in cfg['rules']:return cfg['rules'][exe][1]
    return APPS.get(exe,cfg['layer']) if cfg['auto'] else cfg['layer']






DIGITS='123456789'
DIRECT=dict(zip(('F14','F15','F16','F17','F18','F21','F22','F23','F24'),DIGITS))

def sequence(text):
    if not text.strip():return []
    parts=text.split('>')
    if len(parts)>6 or not all(x.strip() for x in parts):
        raise ValueError('每个宏可设置 1–6 步，使用 > 分隔')
    result=[]
    for part in parts:
        action,delay=step(part)
        result.append(action if delay==180 else f'{action}@{delay}')
    if any(x.split('@')[0].split('+')[-1] in (*DIRECT,'F13','F19','F20') for x in result):
        raise ValueError('F13–F24 已由 KINE 使用')
    return result

def macro_layer(cfg,exe):
    if cfg.get('follow') or cfg.get('auto'):
        group=exe if exe in cfg['rules'] else '__global__'
        order=cfg.get('keyboard_rings',{}).get(group)
        if order:return names(cfg).index(order[0])
        if group=='__global__' and cfg.get('global_ring'):return names(cfg).index(cfg['global_ring'])
    if cfg.get('follow'):return cfg['rules'].get(exe,[False,5])[1]
    return cfg['rules'].get(exe,[False,APPS.get(exe,5)])[1] if cfg['auto'] else cfg['layer']

def app_id(value):
    name=value.strip().lower().removesuffix('.exe')
    if not name or len(name)>128 or any(ch in name for ch in r'\/:*?"<>|'):raise ValueError('请输入程序名，例如 chrome.exe')
    return name

def exclusions(values):
    if not isinstance(values,list) or len(values)>256:
        raise ValueError('应用排除列表无效 / Invalid app exclusions (max 256)')
    result=set()
    for value in values:
        if not isinstance(value,str) or not value.isprintable():
            raise ValueError('请输入程序名，例如 chrome.exe')
        name=app_id(value)
        if name=='__global__' or name.endswith(('.exe','.',' ')):
            raise ValueError('请输入程序名，例如 chrome.exe')
        result.add(name)
    return sorted(result)

def preset():
    groups={0:'codex chatgpt',2:'chrome msedge firefox brave opera opera_gx vivaldi arc zen waterfox browser360 360chrome 360se qqbrowser',3:'code'}
    out={name:[True,i] for i,apps in groups.items() for name in apps.split()}
    out['code - insiders']=[True,3]
    return out

def is_macro(cfg,exe):
    if not cfg.get('keyboard_enabled',True) or exe in cfg.get('excluded_apps',()):return False
    if not cfg.get('follow'):return cfg['macro']
    if exe=='__global__':return cfg.get('desktop_macro',False)
    return cfg['rules'].get(exe,[False,5])[0]

def set_mode(cfg,exe,enabled):
    if cfg.get('follow'):
        name=app_id(exe)
        if name=='__global__':
            cfg['desktop_macro']=bool(enabled)
            return
        default=names(cfg).index(cfg['global_ring']) if cfg.get('global_ring') else APPS.get(name,5)
        idx=cfg['rules'].get(name,[False,default])[1]
        cfg['rules'][name]=[bool(enabled),idx]
    else:cfg['macro']=bool(enabled)



def catalog():
    return [json.loads(Path(__file__).with_name('kine-'+ident+'.json').read_text(encoding='utf8')) for ident in ('adobe','office')]

def names(cfg):
    return LAYERS+tuple(cfg.get('titles',[]))

PROJECT_TITLE='项目导航'
def project_keys():
    return {'7':['独立对话','Ctrl+Alt+O'],'8':['打开文件夹','Ctrl+O'],'9':['侧边对话','Ctrl+Alt+S'],
            '4':['后退','Ctrl+['],'5':['底部面板','Ctrl+J'],'6':['前进','Ctrl+]'],
            '1':['复制目录','Ctrl+Shift+C'],'2':['复制链接','Ctrl+Alt+L'],'3':['复制会话路径','Ctrl+Alt+Shift+C'],
            '0':['快捷键','Ctrl+/'],'/':['设置','Ctrl+,'],'*':['恢复标签页','Ctrl+Shift+T']}

def add_project_ring(cfg):
    # Keep user assignments on subsequent installs.
    if PROJECT_TITLE in names(cfg):
        idx=names(cfg).index(PROJECT_TITLE)
        if not all(idx in rings(cfg,app) for app in ('codex','chatgpt')):
            raise ValueError('已有同名圆盘，保留现有配置')
        return cfg
    targets={app:rings(cfg,app) for app in ('codex','chatgpt')}
    if any(len(ids)>=6 for ids in targets.values()):raise ValueError('应用圆盘已满')
    idx=add_ring(cfg,'codex',PROJECT_TITLE)
    cfg['layers'][idx]=project_keys()
    cfg['direct'][idx]={k:list(cfg['layers'][idx][k]) for k in DIGITS}
    for app,ids in targets.items():cfg['extras'][app]=ids[1:]+[idx]
    return validate(cfg)

def original(cfg,i,direct=False):
    import studio_schema as model
    import pad_web
    site=model.style(cfg,i).get('web_preset')
    if site in pad_web.PRESETS and not direct:return pad_web.layout(site)
    template=model.style(cfg,i).get('template')
    if template in model.TEMPLATES:return model.template(None if direct else template)
    if names(cfg)[i]==PROJECT_TITLE:return project_keys()
    from pad_lightroom import ROWS,layout
    if names(cfg)[i] in ROWS:return layout(names(cfg)[i])
    if i<6:return defaults()['layers'][i]
    for pack in cfg['packs']:
        for row in pack['profiles']:
            if row['title']==names(cfg)[i]:return copy.deepcopy(row['keys'])
    return defaults()['layers'][5]

def install(cfg,pack,verified=False):
    if not verified and pack not in catalog():raise ValueError('仅支持与内置目录一致的配置包')
    if any(x['id']==pack['id'] for x in cfg['packs']):return
    cfg['packs'].append(copy.deepcopy(pack))
    for row in pack['profiles']:
        if row['title'] in names(cfg):raise ValueError('圆盘重名')
        cfg['titles'].append(row['title'])
        i=len(cfg['layers'])
        cfg['layers'].append(copy.deepcopy(row['keys']))
        cfg['direct'].append({k:list(row['keys'][k]) for k in DIGITS})
        for app in row['apps']:
            if app not in cfg['rules'] or app in cfg.get('implicit_apps',[]):
                cfg['rules'].setdefault(app,[False,i])[1]=i
                if app in cfg.get('implicit_apps',[]):cfg['implicit_apps'].remove(app)
            elif cfg.get('global_ring'):
                import studio_schema as model
                current=model.app_wheels(cfg,app)
                if len(current)<6 and i not in current:cfg['extras'][app]=current[1:]+[i]
    validate(cfg)

def remove_pack(cfg,pack):
    pack=next(item for item in cfg["packs"] if item["id"]==pack["id"])
    removed={r['title'] for r in pack['profiles']}
    if any(row['ring'] in removed for row in cfg.get('context_rules',())):
        raise ValueError('请先移除引用此圆盘的窗口或网站规则')
    prev=names(cfg)
    import studio_schema as model
    linked={a:ids[:] for a,ids in cfg['extras'].items()}
    cfg['packs']=[p for p in cfg['packs'] if p['id']!=pack['id']]
    cfg['titles']=[x for x in cfg['titles'] if x not in {r['title'] for r in pack['profiles']}]
    current=names(cfg)
    for title in set(prev)-set(current):
        cfg['icons'].pop(title,None)
        cfg.get('wheel_style',{}).pop(title,None)
        for app,group in list(cfg.get('keyboard_rings',{}).items()):
            if title in group:group.remove(title)
            if not group:cfg['keyboard_rings'].pop(app)
        if cfg.get('global_ring')==title:raise ValueError('请先为全局默认选择其他圆盘')
    remap={prev.index(title):i for i,title in enumerate(current)}
    for key in ('layers','direct'):cfg[key]=[cfg[key][i] for i in remap]
    cfg['layer']=remap.get(cfg['layer'],0)
    cfg['extras']={a:[remap[i] for i in ids if i in remap] for a,ids in cfg['extras'].items()}
    rules={}
    for app,(enabled,idx) in cfg['rules'].items():
        if idx in remap:rules[app]=[enabled,remap[idx]]
        else:
            ids=[remap[i] for i in linked.get(app,[]) if i in remap]
            if not ids:ids=[current.index(n) for n in cfg.get('keyboard_rings',{}).get(app,[])]
            if ids:
                rules[app]=[enabled,ids[0]]
                cfg['extras'][app]=ids[1:]
                if app in APPS and ids==[APPS[app]] and not enabled:
                    cfg.setdefault('implicit_apps',[]).append(app)
            else:
                cfg.get('app_labels',{}).pop(app,None)
                cfg['extras'].pop(app,None)
    cfg['rules']=rules
    validate(cfg)

def rings(cfg,exe,device='mouse'):
    if cfg.get('global_ring'):
        from studio_schema import active_wheels
        return active_wheels(cfg,exe,device)
    first=layer_for(cfg,exe)
    extras=cfg.get('extras',{}).get(exe,[1] if first in (0,2,3) or first>=6 else [])
    return list(dict.fromkeys([first]+[i for i in extras if 0<=i<len(names(cfg))]))[:6]


def add_ring(cfg,exe,title,source=None):
    name=app_id(exe)
    title=title.strip()
    if not title or len(title)>14 or title in names(cfg) or any(title==r['title'] for pack in catalog() for r in pack['profiles']):
        raise ValueError('请使用不重复的 1–14 字名称')
    current=rings(cfg,name)
    if len(current)>=6:raise ValueError('每个程序最多关联六个圆盘')
    i=len(cfg['layers'])
    if source is not None:cfg['icons'][title]=copy.deepcopy(cfg['icons'].get(names(cfg)[source],{}))
    cfg['titles'].append(title)
    cfg['layers'].append(copy.deepcopy(cfg['layers'][source]) if source is not None else defaults()['layers'][5])
    cfg['direct'].append(copy.deepcopy(cfg['direct'][source]) if source is not None else {k:['未分配',''] for k in DIGITS})
    cfg['extras'][name]=current[1:]+[i]
    return i


def step(text):
    action,sep,value=text.strip().partition('@')
    if not action.strip() or (sep and (not value.isdecimal() or not 20<=int(value)<=5000)):
        raise ValueError('每步延迟范围是 20–5000 毫秒')
    return chord(action)[0],int(value) if sep else 180


def wheel_key(action):
    if action in ('音量','禁用','[',']'):return action
    key=chord(action)[0]
    if not key or key.split('+')[-1] in (*DIRECT,'F13','F19','F20'):raise ValueError('请填写可用快捷键、音量或禁用')
    return key

def ring_keys(cfg,index=None):
    from studio_schema import wheel_keys
    return wheel_keys(cfg,index)

def scale(cfg):
    return cfg.get('theme',{}).get('scale',100)/100


def first_run():
    # Keep numeric input until a macro rule is explicitly enabled.
    cfg=validate(dict(defaults(),follow=False,rules={a:[False,i] for a,(_,i) in preset().items()}))
    return add_project_ring(cfg)
