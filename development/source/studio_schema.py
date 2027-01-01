"""Persistent wheel model. Stable internal names keep old configs and plug-ins usable."""
from __future__ import annotations

import copy
import json
import math
import re
from pathlib import Path
import pad_catalog as cat
import pad_profiles as pf

GLOBAL = '__global__'
EXTRA = 'abcd'
COUNTS = {4: '8624', 6: '893217', 8: pf.RING, 10: '8a9632b147', 12: '8a96c32b14d7'}
KEYS = pf.KEYS + EXTRA
FINISHES={'midnight':'午夜蓝','graphite':'石墨灰','plum':'暮紫','lagoon':'深海绿'}
def motion_enabled(cfg):
    return cfg.get('animations',True) and not cfg.get('theme',{}).get('reduce_motion',False)

def transparency(cfg):
    # Legacy compact windows used 95.3% opacity. Full windows were opaque.
    return cfg.get('theme',{}).get('transparency',5 if cfg.get('compact') else 0)

DEFAULT_SLOT = ['未分配','']
DEVICE_DEFAULTS = {'mouse_enabled':True, 'mouse_button':2, 'mouse_gesture':'hold',
    'keyboard_enabled':False, 'compact':True, 'single':True, 'follow':True}
TEMPLATES = {
    'AI 文本助手':'smart_translate smart_summary smart_polish smart_explain smart_ask smart_points smart_select smart_clip copy'.split(),
    'Codex 开发助手':'smart_review smart_debug smart_comment smart_refactor smart_explain smart_ask smart_select smart_clip copy'.split(),
    '剪贴板工具箱':'smart_trim smart_spaces smart_join smart_blank smart_upper smart_lower smart_unique smart_json smart_clip'.split(),
    'Windows 效率工具':'sys_center sys_next sys_sound sys_mixer sys_downloads sys_home sys_prev pin settings'.split(),
    '阅读与研究':'smart_points smart_summary smart_search smart_translate smart_explain smart_ask smart_select smart_clip copy'.split(),
    '跨平台编辑':['copy','paste','plain','select','save','cut','undo','redo','find'],
    '跨平台浏览':['tab','tab_next','forward','zoom_in','refresh','zoom_out','back','tab_prev','address'],
    '常用操作':['copy','paste','redo','capture','save','select','undo','cut','find'],
    '窗口管理':['maximize','next_desk','right','minimize','restore','desktop','left','prev_desk','view'],
    '文件管理':['explorer','folder','forward','properties','rename','refresh','back','path','address'],
    '网页浏览':['tab','tab_next','forward','zoom_in','reload','zoom_out','back','tab_prev','reopen'],
    '编程开发':['open','tab_next','global_find','comment','debug','format','sidebar','tab_prev','command'],
    '办公编辑':['bold','italic','underline','hyperlink','save','print','undo','redo','select'],
    '媒体控制':['vol_up','next','play','mute','vol_down','window','prev','record','quick'],
}
def wheel_keys(cfg,index=None):
    n=cfg.get('theme',{}).get('count',8)
    if index is not None and cfg.get('wheel_style'):
        n=style(cfg,index).get('count',n)
    return COUNTS[n]

def title(cfg,index):
    name=pf.names(cfg)[index]
    return cfg.get('wheel_style',{}).get(name,{}).get('label',name)

def style(cfg,index,edit=False):
    key=pf.names(cfg)[index]
    if edit:return cfg.setdefault('wheel_style',{}).setdefault(key,{})
    return cfg.get('wheel_style',{}).get(key,{})

def accent(cfg,index):
    value=style(cfg,index).get('accent') or cfg['theme']['color']
    return value if pf.valid_color(value) else pf.ACCENTS[index%len(pf.ACCENTS)]

def slot(cfg,index,key):
    return cfg['layers'][index].get(key,DEFAULT_SLOT)

def template(name):
    keys={k:DEFAULT_SLOT.copy() for k in pf.KEYS}
    if name in TEMPLATES:
        for k,code in zip(pf.RING+'5',TEMPLATES[name]):
            token='OD:'+code
            keys[k]=[cat.BUILTINS[token][0],token]
    return keys

def template_doc(name):
    if name not in TEMPLATES:raise ValueError('文件不是可用的圆盘')
    return dict(format='orbitpad-wheel-1',name=name,slots=template(name),
                style={'template':name,'count':8},icons={})

def new_name(cfg,desired):
    reserved=set(pf.names(cfg)) | {title(cfg,i) for i in range(len(cfg['layers']))}
    reserved.update(row['title'] for pack in pf.catalog() for row in pack['profiles'])
    name=desired[:48].rstrip();n=1
    while name in reserved:
        n+=1
        suffix=f' {n}'
        name=desired[:48-len(suffix)].rstrip()+suffix
    return name

def migrate(cfg, fresh=False):
    """Only add missing fields. Never change an existing binding, theme or custom name."""
    if cfg.get('schema_version',0)>4:raise ValueError('配置来自较新的 OrbitPad，请先更新')
    if fresh:
        cfg.update(DEVICE_DEFAULTS)
    if not cfg.get('global_ring'):
        manual=not fresh and not cfg.get('auto') and not cfg.get('follow')
        original={app:pf.rings(cfg,app) for app in cfg['extras'] if app!=GLOBAL and app not in cfg['rules']}
        previous=pf.rings(cfg,GLOBAL) if manual else None
        name=new_name(cfg,'常用操作')
        cfg['global_ring']=pf.names(cfg)[previous[0]] if manual else name
        cfg['titles'].append(name)
        cfg.setdefault('wheel_style',{})[name]={'template':'常用操作'}
        cfg['layers'].append(template('常用操作'))
        cfg['direct'].append({k:DEFAULT_SLOT.copy() for k in pf.DIGITS})
        cfg['extras'][GLOBAL]=previous[1:] if manual else []
        for app,ids in original.items():
            cfg['rules'][app]=[False,ids[0]]
            cfg['extras'][app]=ids[1:]
        # Keep the legacy implicit profiles for Explorer and Notepad.
        if not fresh:
            for app,i in pf.APPS.items():
                if cfg.get('auto') and app not in cfg['rules']:
                    cfg['rules'][app]=[False,i]
                    cfg.setdefault('implicit_apps',[]).append(app)
    for key in ('wheel_style','keyboard_rings','macros','custom_actions','app_labels'):
        cfg.setdefault(key,{})
    cfg.setdefault('keyboard_enabled',True)
    cfg.setdefault('mouse_enabled',bool(cfg.get('mouse_button',0)))
    cfg.setdefault('wheel_enabled',True)
    cfg.setdefault('wheel_direction',1)
    cfg.setdefault('encoder_direction',1)
    cfg.setdefault('mouse_wheel','page')
    cfg.setdefault('encoder_wheel','select')
    cfg.setdefault('palette','dark')
    cfg.setdefault('language','zh')
    cfg.setdefault('animations',True)
    cfg.setdefault('global_follow',bool(cfg.get('auto') or cfg.get('follow')))
    cfg['schema_version']=4
    return cfg

def global_index(cfg):
    return pf.names(cfg).index(cfg['global_ring'])

def app_wheels(cfg,app,device='mouse'):
    """List an application's own wheels even when automatic switching is paused."""
    if app not in cfg['rules']:app=GLOBAL
    if device=='keyboard' and app in cfg.get('keyboard_rings',{}):
        return [pf.names(cfg).index(name) for name in cfg['keyboard_rings'][app]]
    first=global_index(cfg) if app==GLOBAL else cfg['rules'][app][1]
    default=[1] if app!=GLOBAL and (first in (0,2,3) or first>=6) else []
    return list(dict.fromkeys([first]+cfg['extras'].get(app,default)))[:6]

def active_wheels(cfg,app,device='mouse'):
    group=app if cfg.get('global_follow',True) else GLOBAL
    return app_wheels(cfg,group,device)

def set_wheels(cfg,app,indices,device='mouse'):
    ids=list(dict.fromkeys(indices))
    if not ids or len(ids)>6:raise ValueError('每个应用需保留 1–6 个圆盘')
    if device=='keyboard':
        cfg['keyboard_rings'][app]=[pf.names(cfg)[i] for i in ids]
    else:
        if app==GLOBAL:cfg['global_ring']=pf.names(cfg)[ids[0]]
        else:
            cfg['rules'][app]=[cfg['rules'].get(app,[False])[0],ids[0]]
            if app in cfg.get('implicit_apps',[]):cfg['implicit_apps'].remove(app)
        cfg['extras'][app]=ids[1:]

def add_app(cfg,name,index=None):
    app=pf.app_id(name)
    if app==GLOBAL or app in cfg['rules']:raise ValueError('这个应用已经在列表中')
    cfg['rules'][app]=[False,global_index(cfg) if index is None else index]
    cfg['extras'][app]=[]
    return app

def remove_app(cfg,app):
    if app==GLOBAL:raise ValueError('不能删除全局默认')
    if any(row['app']==app for row in cfg.get('context_rules',())):
        raise ValueError('请先移除引用此应用的窗口或网站规则')
    if any(row['app']==app for row in cfg.get('mouse_triggers',[])):
        raise ValueError('请先移除引用此应用的鼠标触发器')
    if app in cfg.get('implicit_apps',[]):cfg['implicit_apps'].remove(app)
    for section in ('rules','extras','keyboard_rings','app_labels'):
        cfg.get(section,{}).pop(app,None)

def add_wheel(cfg,app,name,source=None,preset=None,device='mouse'):
    ids=app_wheels(cfg,app,device)
    if len(ids)>=6:raise ValueError('当前应用已关联六个圆盘，请先取消不需要的关联')
    name=cat.name_of(name,48)
    if new_name(cfg,name)!=name:raise ValueError('已有同名圆盘，请换个名称')
    index=len(cfg['layers'])
    cfg['titles'].append(name)
    if source is not None:
        src=pf.names(cfg)[source]
        cfg['layers'].append(copy.deepcopy(cfg['layers'][source]))
        cfg['direct'].append(copy.deepcopy(cfg['direct'][source]))
        for key in ('icons','wheel_style'):
            if src in cfg[key]:cfg[key][name]=copy.deepcopy(cfg[key][src])
        cfg['wheel_style'].get(name,{}).pop('label',None)
        cfg['wheel_style'].get(name,{}).pop('gallery',None)
        for k in pf.DIGITS:
            ident=src+'|'+k
            if ident in cfg.get('layer_taps',{}):
                cfg['layer_taps'][name+'|'+k]=copy.deepcopy(cfg['layer_taps'][ident])
    else:
        cfg['layers'].append(template(preset))
        if preset in TEMPLATES:cfg['wheel_style'][name]={'template':preset}
        cfg['direct'].append({k:DEFAULT_SLOT.copy() for k in pf.DIGITS})
    set_wheels(cfg,app,ids+[index],device)
    return index

def rename(cfg,index,new):
    name=cat.name_of(new,48)
    if name==title(cfg,index):return
    if name==pf.names(cfg)[index]:
        style(cfg,index,True).pop('label',None)
        return
    if new_name(cfg,name)!=name:
        raise ValueError('已有同名圆盘')
    style(cfg,index,True)['label']=name

def references(cfg,code):
    for section in ('layers','direct'):
        for i,layer in enumerate(cfg[section]):
            for k,pair in layer.items():
                if pair[1]==code:yield (section,i,k,pair)
    for ident,pair in cfg.get('layer_taps',{}).items():
        name,_,key=ident.rpartition('|')
        if pair[1]==code:yield ('layer_taps',pf.names(cfg).index(name),key,pair)

def users(cfg,index):
    return [app for app in [GLOBAL,*cfg['rules']] if index in app_wheels(cfg,app)
        or index in app_wheels(cfg,app,'keyboard')]

def update_label(cfg,token,old,new):
    for _,_,_,pair in references(cfg,token):
        if pair[0]==old:pair[0]=new

def assign(cfg,index,key,pair,direct=False):
    name,code=pair
    if direct:
        import pad_actions
        pad_actions.assign(cfg,'direct',index,key,name,code)
    else:
        old=cfg['layers'][index].get(key)
        cfg['layers'][index][key]=[name,code]
        try:validate_children(cfg)
        except ValueError:
            if old is None:cfg['layers'][index].pop(key)
            else:cfg['layers'][index][key]=old
            raise

def get_piece(cfg,index,key):
    name=pf.names(cfg)[index]
    return copy.deepcopy((slot(cfg,index,key),cfg['icons'].get(name,{}).get(key),
                          style(cfg,index).get('colors',{}).get(key),
                          style(cfg,index).get('macSymbols',{}).get(key)))

def put_piece(cfg,index,key,piece):
    label,pic,color,*symbols=copy.deepcopy(piece)
    assign(cfg,index,key,label)
    name=pf.names(cfg)[index]
    icons=cfg['icons'].setdefault(name,{})
    colors=style(cfg,index,True).setdefault('colors',{})
    mac=style(cfg,index,True).get('macSymbols',{})
    if symbols and symbols[0]:style(cfg,index,True)['macSymbols']=mac
    for d,v in ((icons,pic),(colors,color),(mac,symbols[0] if symbols else None)):
        if v:d[key]=v
        else:d.pop(key,None)

def swap(cfg,index,k1,k2):
    a,b=get_piece(cfg,index,k1),get_piece(cfg,index,k2)
    put_piece(cfg,index,k1,b)
    put_piece(cfg,index,k2,a)

def validate_children(cfg):
    names=pf.names(cfg)
    edges={names[i]:[pair[1][3:] for pair in layer.values() if pair[1].startswith('OR:')]
           for i,layer in enumerate(cfg['layers'])}
    for parent,children in edges.items():
        for dest in children:
            if dest not in edges:raise ValueError('找不到子圆盘 '+dest)
            if dest==parent or edges[dest]:raise ValueError('子圆盘只支持两级，不能循环或继续嵌套')

def validate(cfg):
    import pad_context
    pad_context.validate(cfg)
    cat.validate(cfg)
    validate_children(cfg)
    for row in cfg.get('mouse_triggers',[]):
        if row['app'] and row['app'] not in cfg.get('rules',{}):
            raise ValueError('触发器关联的应用不存在')
        if row['ring'] and row['ring'] not in pf.names(cfg):
            raise ValueError('触发器关联的圆盘不存在')
    theme=cfg.get('theme',{})
    level=theme.get('transparency',0)
    if type(level) is not int or not 0<=level<=100:raise ValueError('背景透明度须为 0–100%')
    if theme.get('finish','midnight') not in tuple(FINISHES):raise ValueError('圆盘主题无效')
    if type(theme.get('reduce_motion',False)) is not bool:raise ValueError('设置开关无效')
    if not cfg.get('schema_version'):return
    names=pf.names(cfg)
    if cfg['schema_version']!=4 or cfg['global_ring'] not in names or len(set(names))!=len(names):
        raise ValueError('圆盘目录不完整或重名')
    if any(not isinstance(n,str) or not n.strip() or len(n)>48 for n in names):raise ValueError('圆盘名称无效')
    for opt in ('wheel_enabled','global_follow','animations'):
        if not isinstance(cfg.get(opt),bool):raise ValueError('设置开关无效')
    if cfg.get('palette') not in ('system','light','dark') or cfg.get('language') not in ('zh','en'):
        raise ValueError('主题或语言无效')
    for key in ('mouse_wheel','encoder_wheel'):
        if cfg.get(key) not in ('select','page','off'):raise ValueError('滚轮动作无效')
    if any(cfg.get(k) not in (-1,1) for k in ('wheel_direction','encoder_direction')):
        raise ValueError('滚轮方向无效')
    for k,v in cfg['wheel_style'].items():
        if isinstance(v,dict) and 'web_preset' in v:
            import pad_web
            if not isinstance(v['web_preset'],str) or v['web_preset'] not in pad_web.PRESETS:
                raise ValueError('外观无效')
        if not isinstance(v,dict) or v.get('count',8) not in COUNTS:raise ValueError('扇区数量无效')
        if 'label' in v:cat.name_of(v['label'],48)
        if 'gallery' in v:
            meta=v['gallery']
            if (not isinstance(meta,dict) or set(meta)!={'group','name','version'}
                    or type(meta['version']) is not int or meta['version']<1):
                raise ValueError('模板信息无效')
            cat.name_of(meta['group'],20)
            cat.name_of(meta['name'],48)
        if 'macSymbols' in v:validate_symbols(v['macSymbols'])
        if 'extensions' in v:validate_extensions(v['extensions'])
        if 'template' in v and v['template'] not in TEMPLATES:raise ValueError('外观无效')
        if 'accent' in v and not pf.valid_color(v['accent']):raise ValueError('圆盘颜色无效')
        if any(not pf.valid_color(c) for c in v.get('colors',{}).values()):raise ValueError('扇区颜色无效')
    labels=[title(cfg,i) for i in range(len(names))]
    if len(set(labels))!=len(labels):raise ValueError('已有同名圆盘')
    implicit=cfg.get('implicit_apps',[])
    if not isinstance(implicit,list) or any(app not in pf.APPS for app in implicit):raise ValueError('应用规则无效')
    for ids in cfg['extras'].values():
        if not isinstance(ids,list) or any(type(i) is not int or i not in range(len(names)) for i in ids):
            raise ValueError('圆盘关联无效')
    for group in cfg['keyboard_rings'].values():
        if not isinstance(group,list) or not 1<=len(group)<=6 or any(i not in names for i in group):
            raise ValueError('键盘圆盘关联无效')
    if cfg.get('app_labels') and any(not isinstance(v,str) or len(v)>64 for v in cfg['app_labels'].values()):
        raise ValueError('应用显示名称无效')

def remove_wheel(cfg,index):
    """Remove a detached user wheel by identity and repair numeric references."""
    name=pf.names(cfg)[index]
    if any(row['ring']==name for row in cfg.get('context_rules',())):
        raise ValueError('请先移除引用此圆盘的窗口或网站规则')
    if any(row['ring']==name for row in cfg.get('mouse_triggers',[])):
        raise ValueError('请先移除引用此圆盘的鼠标触发器')
    if index<6 or name in [row['title'] for pack in cfg['packs'] for row in pack['profiles']]:
        raise ValueError('内置或插件圆盘只能取消关联')
    if users(cfg,index):raise ValueError('请先从各应用和键盘布局中取消关联')
    if any(next(references(cfg,p+name),None) for p in ('OR:','OW:','OP:L')):
        raise ValueError('仍有动作指向这个圆盘')
    del cfg['titles'][index-6]
    for key in ('layers','direct'):del cfg[key][index]
    for key in ('icons','wheel_style'):cfg[key].pop(name,None)
    for key in list(cfg.get('layer_taps',{})):
        if key.rpartition('|')[0]==name:del cfg['layer_taps'][key]
    cfg['layer']=0 if cfg['layer']==index else cfg['layer']-int(cfg['layer']>index)
    for row in cfg['rules'].values():row[1]-=int(row[1]>index)
    for app,ids in cfg['extras'].items():cfg['extras'][app]=[i-int(i>index) for i in ids if i!=index]

# Shared with the Mac action catalog. Raw Windows chords are never translated.
SHARED=frozenset('OD:'+code for code in (
    'copy paste cut undo redo select find save print plain line_home line_end bold italic underline '
    'minimize tab tab_next tab_prev address refresh reopen back forward bookmark zoom_in zoom_out '
    'history downloads up properties folder prev_ring next_ring edit').split())
PUBLIC_STYLE={'count','accent','colors','template'}
LOCAL_PREFIX=('OS:','OP:','OM:','OX:','OR:','OW:','LR:','OD:dial_')

def validate_symbols(symbols):
    if not isinstance(symbols,dict) or not set(symbols)<=set(KEYS) or any(
            not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9.]{1,70}',v) for v in symbols.values()):
        raise ValueError('图标格式无效')

def validate_extensions(data):
    # Only a bounded, namespaced envelope survives locally. Never interpret it.
    if not isinstance(data,dict) or any(not isinstance(k,str) or not re.fullmatch(
            r'[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)+',k) for k in data):
        raise ValueError('扩展格式无效')
    try:
        if len(json.dumps(data,allow_nan=False).encode())>16384:raise ValueError
    except (ValueError,TypeError,RecursionError):
        raise ValueError('扩展格式无效') from None

def public_wheel(cfg,index,*,include_extensions=False):
    """Export only display fields and portable actions, including hidden slots."""
    slots=copy.deepcopy(cfg['layers'][index])
    for _,token in slots.values():
        if token.startswith(LOCAL_PREFIX):
            raise ValueError('此圆盘含本地动作，请使用设置中的完整备份')
        if token not in cat.BUILTINS:pf.sequence(token)
    fmt=style(cfg,index)
    doc=dict(format='orbitpad-wheel-1',name=title(cfg,index),slots=slots,
             style=copy.deepcopy({k:v for k,v in fmt.items() if k in PUBLIC_STYLE}),
             icons=copy.deepcopy(cfg['icons'].get(pf.names(cfg)[index],{})))
    # Older readers reject unfamiliar template names even when they support inert IDs.
    preset=doc['style'].get('template')
    if any(code.startswith(('smart_','sys_')) for code in TEMPLATES.get(preset,())):
        doc['style'].pop('template')
    doc['style'].setdefault('count',len(wheel_keys(cfg,index)))
    if fmt.get('macSymbols'):
        validate_symbols(fmt['macSymbols'])
        doc['macSymbols']=copy.deepcopy(fmt['macSymbols'])
    if include_extensions and fmt.get('extensions'):
        validate_extensions(fmt['extensions'])
        doc['extensions']=copy.deepcopy(fmt['extensions'])
    return doc

def share_copy(cfg,index):
    """Generate an anonymous copy from catalog IDs, never from user labels."""
    visible=wheel_keys(cfg,index)+'5'
    slots={key:DEFAULT_SLOT.copy() for key in KEYS}
    omitted=[]
    for key,(_,token) in cfg['layers'][index].items():
        if not token:continue
        if key not in visible or token not in SHARED:
            omitted.append(key)
            continue
        slots[key]=[cat.BUILTINS[token][0],token]
    if not any(token for _,token in slots.values()):raise ValueError('当前圆盘没有可分享的共享动作')
    colors={k:v for k,v in style(cfg,index).get('colors',{}).items() if k in visible}
    return dict(format='orbitpad-wheel-1',name='OrbitPad',slots=slots,icons={},
                style=dict(count=len(visible)-1,accent=accent(cfg,index),colors=colors)),omitted

def prepare_wheel(cfg,app,doc):
    """Build and validate a detached draft. Unknown builtin IDs stay inert."""
    if not isinstance(doc,dict) or doc.get('format')!='orbitpad-wheel-1':raise ValueError('文件不是可用的圆盘')
    name=cat.name_of(doc.get('name'),48)
    slots=doc.get('slots')
    if not isinstance(slots,dict) or not set(pf.KEYS)<=set(slots)<=set(KEYS):raise ValueError('圆盘动作不完整')
    slots=copy.deepcopy(slots)
    disabled=[]
    for key,pair in slots.items():
        if not isinstance(pair,list) or len(pair)!=2 or not isinstance(pair[1],str):
            raise ValueError('圆盘动作无效')
        pair[0]=cat.name_of(pair[0])
        token=pair[1]
        if token.startswith(LOCAL_PREFIX):raise ValueError('此圆盘含本地动作，请使用设置中的完整备份')
        if token not in cat.BUILTINS:
            if re.fullmatch(r'OD:[A-Za-z0-9_.-]{1,64}',token):
                disabled.append(key)
                pair[1]=''
            else:pf.sequence(token)
    fmt=doc.get('style',{})
    icons=doc.get('icons',{})
    if not isinstance(fmt,dict) or set(fmt)-PUBLIC_STYLE-{'label'}:raise ValueError('外观无效')
    colors=fmt.get('colors',{})
    if (type(fmt.get('count',8)) is not int or not isinstance(colors,dict)
            or not set(colors)<=set(KEYS) or not isinstance(fmt.get('template',''),str)):
        raise ValueError('外观无效')
    if not isinstance(icons,dict) or not set(icons)<=set(KEYS):raise ValueError('图标格式无效')
    from pad_icons import thumb
    for data in icons.values():
        if not isinstance(data,str) or len(data)>40000 or not thumb(data,64):raise ValueError('图标格式无效')
    draft=copy.deepcopy(cfg)
    stable=new_name(draft,name)
    idx=add_wheel(draft,app,stable)
    draft['layers'][idx]=slots
    draft['wheel_style'][stable]={k:copy.deepcopy(v) for k,v in fmt.items() if k!='label'}
    for key in ('macSymbols','extensions'):
        if key in doc:draft['wheel_style'][stable][key]=copy.deepcopy(doc[key])
    draft['icons'][stable]=copy.deepcopy(icons)
    pf.validate(draft)
    return draft,idx,disabled

def import_wheel(cfg,app,doc):
    draft,idx,_=prepare_wheel(cfg,app,doc)
    cfg.update(draft)
    return idx

def read_doc(path,limit=1024*1024):
    path=Path(path)
    if path.stat().st_size>limit:raise ValueError('配置文件过大')
    return json.loads(path.read_text('utf-8-sig'))

def export_doc(path,obj):
    path=Path(path)
    if path.resolve()==pf.CONFIG.resolve():raise ValueError('请选择其他文件名，不能直接覆盖当前配置')
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
