"""Curated wheel-only web shortcuts. Never accept arbitrary keys from a profile."""
import pad_context as ctx
import pad_profiles as pf

# Clockwise from the top, then the centre.
PRESETS = {
    'chatgpt.com': ('ChatGPT 网页版', '#66DDB6', (
        ('新建对话','Ctrl+Shift+O','message'), ('上传文件','Ctrl+U','file'),
        ('搜索对话','Ctrl+K','search'), ('页面查找','Ctrl+F','search'),
        ('推理强度','Ctrl+Shift+M','brain'), ('缩小','Ctrl+-','zoom'),
        ('切换侧栏','Ctrl+Shift+S','panel'), ('放大','Ctrl+=','zoom'),
        ('快捷键列表','Ctrl+/','keyboard'))),
    'github.com': ('GitHub', '#BAABFF', (
        ('搜索 GitHub','/','search'), ('查找文件','T','folder'),
        ('前进','Alt+Right','right'), ('永久链接','Y','link'),
        ('快捷键列表','Shift+/','keyboard'), ('行级追溯','B','list'),
        ('后退','Alt+Left','left'), ('页面查找','Ctrl+F','search'),
        ('网页编辑器','.','code'))),
    'www.bilibili.com': ('哔哩哔哩', '#FF91B4', (
        ('提高音量','Up','volume'), ('播放或暂停','Space','play'),
        ('快进','Right','right'), ('全屏','F','maximize'),
        ('降低音量','Down','volume'), ('静音切换','M','mute'),
        ('快退','Left','left'), ('弹幕开关','D','message'),
        ('播放或暂停','Space','play'))),
}


def token(host, key):
    return 'OS:'+host+':'+key


ACTIONS = {token(host,key):(host,*action)
           for host,(_,_,actions) in PRESETS.items()
           for key,action in zip(pf.RING+'5',actions,strict=True)}


def layout(host):
    layer = {k:['未分配',''] for k in pf.KEYS}
    for key in pf.RING+'5':
        code = token(host,key)
        layer[key] = [ACTIONS[code][1],code]
    return layer


def covered(cfg, host):
    return any(r['mode'] in ctx.SITES and (r['value']==host or
               (r['mode']=='domain' and host.endswith('.'+r['value'])))
               for r in cfg.get('context_rules', ()))


def install(cfg, host):
    import studio_schema as model
    title, accent, _ = PRESETS[host]
    rules = cfg.get('context_rules', [])
    if covered(cfg,host):
        raise ValueError('已有覆盖此网站的规则，请先检查现有规则')
    if len(rules)>=ctx.LIMIT:
        raise ValueError('窗口和网站规则合计最多 128 条')
    name = model.new_name(cfg,title)
    cfg['titles'].append(name)
    cfg['layers'].append(layout(host))
    cfg['direct'].append({k:model.DEFAULT_SLOT.copy() for k in pf.DIGITS})
    cfg['wheel_style'][name] = dict(count=8,accent=accent,web_preset=host)
    cfg.setdefault('context_rules',[]).append(ctx.rule('','host',host,name))
    return name


def execute(cfg, target, code):
    import pad_win as win
    from pad_sites import current_host
    host, _, shortcut, _ = ACTIONS[code]
    if (not cfg.get('site_matching') or win.foreground()!=target
            or win.window_app(target).lower() not in ctx.BROWSERS):
        return False
    # Single letters and playback keys must not land in a text editor.
    if not ctx.preset_host_matches(host, current_host(target, .16, page_only=host!='chatgpt.com')):
        return False
    keys = [{**pf.MOD, **pf.VK}[part] for part in shortcut.split('+')]
    return win.send_keys(target,keys)
