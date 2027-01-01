"""Device-neutral actions and reusable macro data. No platform imports."""
import copy
import os
import re
import uuid
from pathlib import PureWindowsPath
from urllib.parse import urlsplit

# ID, label, display shortcut, icon tag. Built-in actions never depend on remote code.
GROUPS = {
    '常用操作': [
        ('copy','复制','Ctrl+C','copy'), ('paste','粘贴','Ctrl+V','paste'),
        ('cut','剪切','Ctrl+X','cut'), ('undo','撤销','Ctrl+Z','undo'),
        ('redo','重做','Ctrl+Y','redo'), ('select','全选','Ctrl+A','select'),
        ('find','查找','Ctrl+F','search'), ('replace','替换','Ctrl+H','replace'),
        ('save','保存','Ctrl+S','save'), ('save_as','另存为','Ctrl+Shift+S','save'),
        ('print','打印','Ctrl+P','print'), ('plain','纯文本粘贴','Ctrl+Shift+V','paste'),
        ('clip','剪贴板历史','Win+V','clipboard'), ('emoji','表情与符号','Win+.','smile')],
    '窗口与桌面': [
        ('left','左侧贴靠','Win+Left','left'), ('right','右侧贴靠','Win+Right','right'),
        ('maximize','最大化','Win+Up','maximize'), ('restore','还原窗口','Win+Down','minimize'),
        ('minimize','最小化窗口','@min','minimize'), ('pin','切换窗口置顶','@pin','pin'),
        ('desktop','显示桌面','Win+D','desktop'), ('view','任务视图','Win+Tab','windows'),
        ('workspace','新建桌面','Win+Ctrl+D','plus'), ('prev_desk','上一桌面','Win+Ctrl+Left','left'),
        ('next_desk','下一桌面','Win+Ctrl+Right','right'), ('layouts','贴靠布局','Win+Z','grid')],
    '系统与媒体': [
        ('capture','区域截图','Win+Shift+S','capture'), ('screen','全屏截图','Print','camera'),
        ('window','窗口截图','Alt+Print','window'), ('record','开始或停止录屏','Win+Alt+R','video'),
        ('settings','系统设置','Win+I','settings'), ('tasks','任务管理器','Ctrl+Shift+Esc','list'),
        ('search','系统搜索','Win+S','search'), ('quick','快速设置','Win+A','sliders'),
        ('vol_up','增大音量','VolumeUp','volume'), ('vol_down','减小音量','VolumeDown','volume'),
        ('mute','静音切换','Mute','mute'), ('play','播放或暂停','MediaPlay','play'),
        ('prev','上一曲','MediaPrev','prev'), ('next','下一曲','MediaNext','next')],
    '文件管理': [
        ('explorer','文件资源管理器','Win+E','folder'), ('folder','新建文件夹','Ctrl+Shift+N','folder'),
        ('rename','重命名','F2','edit'), ('properties','属性','Alt+Enter','info'),
        ('path','复制路径','Ctrl+Shift+C','link'), ('up','上级目录','Alt+Up','up'),
        ('address','地址栏','Alt+D','search'), ('refresh','刷新','F5','refresh')],
    '浏览器': [
        ('tab','新标签页','Ctrl+T','plus'), ('close_tab','关闭标签','Ctrl+W','close'),
        ('reopen','恢复标签','Ctrl+Shift+T','undo'), ('tab_prev','上一标签','Ctrl+Shift+Tab','left'),
        ('tab_next','下一标签','Ctrl+Tab','right'), ('history','历史记录','Ctrl+H','clock'),
        ('back','后退','Alt+Left','left'), ('forward','前进','Alt+Right','right'),
        ('reload','强制刷新','Ctrl+Shift+R','refresh'), ('bookmark','收藏页面','Ctrl+D','star'),
        ('downloads','下载记录','Ctrl+J','download'), ('top','回到顶部','Home','up'),
        ('bottom','跳到底部','End','down'), ('zoom_in','放大','Ctrl+=','zoom'),
        ('zoom_out','缩小','Ctrl+-','zoom'), ('zoom_reset','重置缩放','Ctrl+0','focus')],
    '文字与办公': [
        ('date','插入日期','@date','calendar'), ('time','插入时间','@time','clock'),
        ('datetime','插入日期时间','@datetime','calendar'),
        ('bold','加粗','Ctrl+B','bold'), ('italic','斜体','Ctrl+I','italic'),
        ('underline','下划线','Ctrl+U','underline'), ('hyperlink','添加链接','Ctrl+K','link'),
        ('line_home','行首','Home','left'), ('line_end','行尾','End','right')],
    '开发工具': [
        ('command','命令面板','Ctrl+Shift+P','terminal'), ('open','快速打开','Ctrl+P','folder'),
        ('global_find','全局搜索','Ctrl+Shift+F','search'), ('sidebar','切换侧栏','Ctrl+B','panel'),
        ('format','格式化代码','Shift+Alt+F','code'), ('comment','切换注释','Ctrl+/','code'),
        ('debug','调试','F5','play'), ('tools','开发者工具','F12','terminal')],
    'OrbitPad': [
        ('dial_volume','调节音量','@dial_volume','volume'), ('dial_zoom','调节缩放','@dial_zoom','zoom'),
        ('next_ring','下一圆盘','@next','right'), ('prev_ring','上一圆盘','@prev','left'),
        ('picker','圆盘列表','@list','list'), ('edit','控制中心','@edit','settings'),
        ('mode','切换输入模式','@mode','swap')]
}
import pad_smart
# Interactive tools are single user actions. Never queue them as macro steps.
for prefix, entries, icon in [('smart_',pad_smart.ACTIONS,'text'), ('sys_',pad_smart.SYSTEM,'settings')]:
    GROUPS['OrbitPad'].extend((prefix+k,names[0],'@'+prefix+k,icon) for k,names in entries.items())
BUILTINS={'OD:'+key:(title,shortcut,icon,group) for group,rows in GROUPS.items()
          for key,title,shortcut,icon in rows}
MAX_ADJUSTERS=12
DIAL_USER='OD:dial_user_'
DIAL_VOLUME='OD:dial_volume'
DIAL_ZOOM='OD:dial_zoom'
TYPES={'text':'输入文本','url':'打开网址','file':'打开文件或文件夹','app':'启动程序'}
TYPE_ICON={'text':'text','url':'globe','file':'folder','app':'apps','delay':'clock','key':'keyboard','builtin':'bolt'}
EXTENDED={'Win':91,'Esc':27,'Enter':13,'Print':44,'VolumeUp':175,'VolumeDown':174,
          'Mute':173,'MediaPlay':179,'MediaNext':176,'MediaPrev':177,'Delete':46,'Backspace':8}

def builtin_keys(token):
    import pad_profiles as pf
    shortcut=BUILTINS[token][1]
    if shortcut.startswith('@'):return []
    table={**pf.VK,**pf.MOD,**EXTENDED}
    return [table[part] for part in shortcut.split('+')]

def new_id():
    return uuid.uuid4().hex[:16]

def name_of(text, limit=12):
    if not isinstance(text,str) or not text.strip() or len(text.strip())>limit or not text.isprintable():
        raise ValueError(f'名称应为 1–{limit} 个可见字符')
    return text.strip()

def validate_payload(kind,value):
    if not isinstance(kind,str):raise ValueError('不支持此动作类型')
    if kind=='delay':
        if type(value) is not int or not 10<=value<=60000:raise ValueError('等待时间需为 10–60000 毫秒')
        return value
    if not isinstance(value,str) or not value.strip() or len(value)>2048 or not value.isprintable():
        raise ValueError('动作内容不能为空，请使用不超过 2048 字的单行文本')
    if kind=='text':return value
    v=value.strip()
    if kind=='key':
        import pad_profiles as pf
        seq=pf.sequence(v)
        if len(seq)!=1 or '@' in v:raise ValueError('该步骤只接受一个快捷键')
        return seq[0]
    if kind=='builtin':
        if v not in BUILTINS or BUILTINS[v][3]=='OrbitPad':raise ValueError('此动作无法用于宏')
    elif kind=='url':
        try:
            parts=urlsplit(v)
            _=parts.port
        except ValueError:
            raise ValueError('请输入有效的 HTTP 或 HTTPS 网址') from None
        if (parts.scheme not in ('http','https') or not parts.hostname or parts.username is not None
                or any(c.isspace() or c in '"<>\\' for c in v)):
            raise ValueError('请输入不含登录凭据的完整 HTTP 或 HTTPS 网址')
    elif kind in ('file','app'):
        path=PureWindowsPath(v)
        if (not path.is_absolute() or not re.fullmatch('[a-zA-Z]:',path.drive)
                or any(c in v[2:] for c in '"<>|?*:')
                or any(part.endswith(('.', ' ')) or PureWindowsPath(part).is_reserved()
                       for part in path.parts[1:])):
            raise ValueError('请选择本机的绝对路径')
        ext=path.suffix.lower()
        if kind=='app' and ext!='.exe':raise ValueError('请选择本机 .exe 应用程序')
        if kind=='file' and ext in ('.exe','.msi','.lnk','.cmd','.bat','.js','.vbs','.ps1','.com','.hta','.url','.scr','.reg','.pif','.wsf',
                                     '.jar','.py','.pyw','.wsh','.jse','.vbe','.psm1','.psc1','.cpl','.msix','.appx','.msc','.scf','.inf','.ahk','.sh'):
            raise ValueError('请使用普通文档或文件夹。启动程序请单独选择应用')
    else:raise ValueError('不支持此动作类型')
    return v

def validate_macro(entry):
    if not isinstance(entry,dict):raise ValueError('宏格式无效')
    name_of(entry.get('name'))
    if not isinstance(entry.get('app',''),str):raise ValueError('宏的应用名称无效')
    if entry.get('app'):
        import pad_profiles as pf
        if pf.app_id(entry['app'])!=entry['app']:raise ValueError('宏的应用名称无效')
    steps=entry.get('steps')
    if not isinstance(steps,list) or not 1<=len(steps)<=50:raise ValueError('每个宏应有 1–50 个步骤')
    for step in steps:
        if not isinstance(step,dict) or set(step)!={'type','value'}:raise ValueError('宏步骤不完整')
        step['value']=validate_payload(step['type'],step['value'])
    return entry

def adjust_action(value):
    import pad_profiles as pf
    if not isinstance(value,str):
        raise ValueError('请使用单个快捷键、音量或禁用')
    try:
        key=pf.wheel_key(value)
    except ValueError:
        raise ValueError('请使用单个快捷键、音量或禁用') from None
    if key in ('Ctrl+Alt+Shift+Space','Ctrl+W','Ctrl+Shift+W','Ctrl+F4','Ctrl+Q','Ctrl+Shift+Q'):
        raise ValueError('该组合为系统或菜单保留')
    return key

def adjusters(cfg):
    items=cfg.get('adjusters',{})
    if not isinstance(items,dict):raise ValueError('动作库格式无效')
    if len(items)>MAX_ADJUSTERS:raise ValueError('最多可添加 12 个自定义调节器')
    result={}
    names={'调节音量','调节缩放','adjust volume','adjust zoom'}
    for ident,row in items.items():
        if (not isinstance(ident,str) or not re.fullmatch('[a-zA-Z0-9_-]{1,40}',ident)
                or not isinstance(row,dict) or set(row)!={'name','up','down'}):
            raise ValueError('动作标识无效')
        name=name_of(row['name'])
        if name.casefold() in names:raise ValueError('调节器名称已存在')
        names.add(name.casefold())
        up,down=adjust_action(row['up']),adjust_action(row['down'])
        if up==down=='禁用':raise ValueError('请至少设置一个滚动方向')
        result[ident]=dict(name=name,up=up,down=down)
    return result

def set_adjuster(cfg,ident,name,up,down):
    import studio_schema as model
    rows=cfg.get('adjusters',{})
    updated=adjusters({'adjusters':{**rows,ident:dict(name=name,up=up,down=down)}})
    if ident in rows:
        model.update_label(cfg,DIAL_USER+ident,rows[ident]['name'],updated[ident]['name'])
    cfg['adjusters']=updated

def remove_adjuster(cfg,ident):
    import studio_schema as model
    if next(model.references(cfg,DIAL_USER+ident),None):
        raise ValueError('请先移除调节器的所有绑定')
    del cfg['adjusters'][ident]
    if not cfg['adjusters']:cfg.pop('adjusters')

def validate(cfg):
    if not isinstance(cfg,dict):raise ValueError('动作库格式无效')
    if 'adjusters' in cfg:cfg['adjusters']=adjusters(cfg)
    for group in ('custom_actions','macros'):
        items=cfg.get(group,{})
        if not isinstance(items,dict) or len(items)>500:raise ValueError('动作库格式无效或数量超出限制')
        for ident,entry in items.items():
            if not isinstance(ident,str) or not re.fullmatch('[a-zA-Z0-9_-]{1,40}',ident) or not isinstance(entry,dict):
                raise ValueError('动作标识无效')
            if group=='macros':validate_macro(entry)
            else:
                name_of(entry.get('name'))
                if not isinstance(entry.get('type'),str) or entry['type'] not in TYPES:raise ValueError('自定义动作类型无效')
                entry['value']=validate_payload(entry['type'],entry.get('value'))
    return cfg

def tokens(cfg):
    import pad_profiles as pf
    values={key:row[0] for key,row in BUILTINS.items()}
    values.update({DIAL_USER+key:row['name'] for key,row in adjusters(cfg).items()})
    for prefix,section in [('OM:','macros'),('OX:','custom_actions')]:
        values.update({prefix+k:v['name'] for k,v in cfg.get(section,{}).items()})
    for title in pf.names(cfg):
        values['OR:'+title]='子圆盘 · '+title
        values['OW:'+title]='切换 · '+title
    return values

def describe(cfg,token):
    if token.startswith('OS:'):
        from pad_web import ACTIONS
        return ACTIONS[token][2]
    if not token:return '未分配'
    if token.startswith(DIAL_USER):return cfg.get('adjusters',{}).get(token[len(DIAL_USER):],{}).get('name','失效引用')
    if token in BUILTINS:
        name,shortcut,_,_=BUILTINS[token]
        return name if shortcut.startswith('@') else shortcut
    if token.startswith(('OM:','OX:','OR:','OW:')):
        return tokens(cfg).get(token,'失效引用')
    if token.startswith('OP:'):
        import pad_actions
        return pad_actions.catalog(cfg,True).get(token,'内置动作')
    if token.startswith('LR:'):
        from pad_lightroom import hint
        return hint(token)
    return token

def icon_for(label,token):
    if token.startswith('OS:'):
        from pad_web import ACTIONS
        return ACTIONS[token][3]
    if token in BUILTINS:return BUILTINS[token][2]
    if token.startswith(DIAL_USER):return 'sliders'
    if token.startswith(('OR:','OW:','OP:L')):return 'layers'
    if token.startswith('OM:'):return 'bolt'
    if token.startswith('OX:'):return 'launch'
    if token.startswith('OP:P'):return 'spark'
    if token=='OP:voice':return 'mic'
    for k,title in [('置顶','pin'),('复制','copy'),('粘贴','paste'),('撤销','undo'),('重做','redo'),('搜索','search'),('查找','search'),('对话','message'),('截图','capture'),('选择模型','layers'),('思考','brain'),('推理','brain'),('设置','settings'),('调试','play'),('滚轮','mouse'),('文件夹','folder'),('文件','file'),('侧栏','panel'),('面板','panel'),('待处理','list'),('技能','spark'),('编辑','edit'),('放大','zoom'),('上','up'),('下','down'),('下载','download'),('加粗','bold'),('下划线','underline'),('斜体','italic')]:
        if k in label:return title
    return 'command' if token else 'plus'
