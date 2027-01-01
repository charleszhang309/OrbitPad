"""Application management / Windows & sites. One-shot preview, no activity feed."""
import os
from html import escape
from PySide6.QtWidgets import QCompleter
from studio_ui import (
    Qt, QTimer, Combo, Form, IconBox, Switch, add, btn, card, col, confirm,
    clear, field, lab, line, muted, pf, row, scroll, setting, title, tr,
)
import pad_context as ctx
import studio_schema as model

MODES = {'contains':'标题包含', 'title':'标题完全匹配', 'class':'窗口类名',
         'host':'仅此域名', 'domain':'域名及子域名'}
ALL = 'Chrome + Edge'


def wheel(cfg, name):
    return tr(model.title(cfg, pf.names(cfg).index(name)))


def detail(text, size=13, tint='muted', bold=False):
    # Long unbroken titles or domains must not push the controls out of view.
    item = lab(text, size, tint, bold, wrap=True, translate=False)
    item.setMinimumWidth(1)
    return item


def edit_rule(w, site, index=None, *, sample=None):
    cfg = w.cfg
    rows = list(cfg.get('context_rules', ()))
    old = rows[index] if index is not None else {}
    d = Form(w, '网站规则' if site else '窗口规则', 520)
    content = col(gap=9)
    if site:
        app = Combo([('', ALL), ('chrome','Google Chrome'), ('msedge','Microsoft Edge')],
                    old.get('app', sample.app if sample else ''))
        process = app.currentData
        if not cfg.get('site_matching'):
            add(content, muted('网站识别已关闭。可先创建规则，再打开网站识别。'))
    else:
        app = field(old.get('app', sample.app if sample else ''), '输入进程名，例如 chrome.exe')
        names = sorted((set(w.paths) | set(cfg['rules'])) - {ctx.GLOBAL})
        suggestions = QCompleter([a+'.exe' for a in names], d)
        suggestions.setCaseSensitivity(Qt.CaseInsensitive)
        app.setCompleter(suggestions)
        process = app.text
    modes = ctx.SITES if site else ctx.WINDOWS
    mode = Combo([(k, MODES[k]) for k in modes], old.get('mode', modes[0]))
    value = field(old.get('value', sample.host if site and sample else ''))
    # Never insert a captured document title into the rule without a deliberate choice.
    def change_mode():
        key = mode.currentData()
        if site:
            value.setPlaceholderText('github.com')
        else:
            value.setPlaceholderText('Chrome_WidgetWin_1' if key == 'class' else tr('填写标题中的关键词'))
            if sample:
                value.setText({'title':sample.title, 'class':sample.kind}.get(key, ''))
    change_mode()
    mode.currentIndexChanged.connect(change_mode)
    rings = [(s, wheel(cfg, s)) for s in pf.names(cfg)]
    initial = pf.names(cfg)[w.idx]
    if sample:
        hit = ctx.match(cfg, sample)
        initial = hit['ring'] if hit else pf.names(cfg)[model.active_wheels(cfg, sample.app)[0]]
    ring = Combo(rings, old.get('ring', initial))
    add(content, lab('浏览器' if site else '应用进程'), app, lab('匹配条件'),
        add(row(), (mode, 2), (value, 3)))
    if sample and not site:
        sample_text = detail(sample.title)
        sample_text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        def use_selection():
            if sample_text.hasSelectedText():
                mode.setCurrentIndex(0)
                value.setText(sample_text.selectedText())
        add(content, sample_text, btn('使用选中的标题片段', use_selection, 'text-cursor', 'small'))
    add(content, lab('打开圆盘'), ring,
        muted('只填写域名，不含路径。优先匹配列表上方的规则。' if site else
              '不区分大小写。标题可能含私人信息，建议只保留稳定的关键词。'))
    wrap = scroll(content)
    wrap.setMinimumHeight(min(content.sizeHint().height()+8,
                              max(180, d.maximumHeight()-202)))
    add(d.body, wrap)
    updated = []
    def check():
        item = ctx.rule(process(), mode.currentData(), value.text(), ring.currentData(), old.get('enabled', True))
        candidate = rows.copy()
        if old:
            candidate[index] = item
        else:
            candidate.append(item)
        ctx.validate(dict(cfg, context_rules=candidate))
        updated[:] = candidate
    d.validate = check
    try:
        if d.exec():
            w.change(lambda: cfg.update(context_rules=updated))
    finally:
        d.deleteLater()


def presets(w):
    import pad_web
    d = Form(w,'网站圆盘',480)
    add(d.body,muted('添加独立圆盘和精确域名规则。已有规则和浏览器默认盘保持不变。'))
    selection = []
    for host,(name,_,actions) in pad_web.PRESETS.items():
        switch=Switch(False)
        switch.setEnabled(not pad_web.covered(w.cfg,host))
        switch.setAccessibleName(tr(name))
        selection.append((host,switch))
        state='' if switch.isEnabled() else '  ·  '+tr('已有规则')
        add(d.body,setting(tr(name)+'  ·  '+host+state, switch,
                           '  /  '.join(tr(a[0]) for a in actions[:8])))
    add(d.body,muted('请开启网站识别并保存。单字母操作前请先点网页空白处或播放器。'))
    def check():
        if not any(s.isChecked() for _,s in selection):
            raise ValueError('请选择网站')
    d.validate=check
    if not any(s.isEnabled() for _,s in selection):
        d.footer.layout().itemAt(1).widget().hide()
        d.validate=None
        d.ok.setText(tr('关闭'))
    def apply():
        for host,s in selection:
            if s.isChecked():pad_web.install(w.cfg,host)
    if d.exec() and d.validate:w.change(apply)
    d.deleteLater()


def group(w, site):
    cfg = w.cfg
    rows = cfg.get('context_rules', [])
    ids = [i for i, r in enumerate(rows) if (r['mode'] in ctx.SITES) == site]
    name = '网站规则' if site else '窗口规则'
    b = btn('添加网站' if site else '添加窗口', lambda: edit_rule(w,site), 'plus', 'small')
    b.setEnabled(len(rows) < ctx.LIMIT)
    group_box = add(card(15, 10), add(row(), IconBox('globe' if site else 'app-window', 31),
                                      title(name), lab(str(len(ids)),13,'muted'), 1,
                                      btn('网站圆盘',lambda:presets(w),'disc','small') if site else None,b))
    if not ids:
        example = ('例如，访问 github.com 时打开「编程开发」圆盘。' if site else
                   '例如，标题包含「预算」的 Excel 窗口打开「办公编辑」圆盘。')
        add(group_box, muted(example))
    def move(i, offset):
        j = ids[ids.index(i) + offset]
        def swap():
            rows[i], rows[j] = rows[j], rows[i]
        w.change(swap)
    def remove(i):
        if confirm(w, '移除规则', '圆盘和动作会保留。', '移除'):
            w.change(lambda: rows.pop(i))
    for n, i in enumerate(ids):
        r = rows[i]
        enabled = Switch(r['enabled'], lambda v,i=i: w.change(lambda: rows[i].update(enabled=v)))
        enabled.setAccessibleName(tr('启用规则'))
        up = btn('', lambda i=i: move(i,-1), 'arrow-up','ghost','上移',30)
        down = btn('', lambda i=i: move(i,1), 'arrow-down','ghost','下移',30)
        up.setEnabled(n > 0)
        down.setEnabled(n+1 < len(ids))
        scope = r['app']+'.exe' if r['app'] else ALL
        details = scope+'   ·   '+tr(MODES[r['mode']])
        if r['app'] in cfg.get('excluded_apps', ()):
            details += '   ·   '+tr('已暂停')
        text = detail(r['value'],14,'text',True)
        text.setToolTip('<span>'+escape(r['value'])+'</span>')
        text.setMaximumHeight(45)
        arrow = IconBox('arrow-right', 22,'muted','',16)
        add(group_box,line(),add(row(gap=6), enabled,
             (add(col((6,0,0,0),3),text,detail(details,12)),5),
             arrow,(detail(wheel(cfg,r['ring']),14,'accent',True),3),
             up,down,btn('',lambda i=i:edit_rule(w,site,i),'pencil','ghost','编辑规则',30),
             btn('',lambda i=i:remove(i),'trash-2','ghost','移除规则',30)))
    return group_box


def probe(w):
    """Explicit countdown lets the user choose a foreground window, including subwindows."""
    import pad_win as win
    target = win.foreground()
    if not target[0] or target[1] == os.getpid():
        return None, '请在倒计时结束前切到目标窗口'
    app = win.window_app(target).lower()
    if not app or app == ctx.GLOBAL:
        return None, '桌面使用全局默认圆盘'
    if win.excluded(target, w.cfg.get('excluded_apps', ()), w.cfg.get('pause_fullscreen', False)):
        return None, '此窗口已暂停，未读取标题或网站'
    sample = ctx.observe(w.cfg, target, app, preview=True)
    if not sample:
        return None, '窗口已切换，请重试'
    return sample, ''


def preview_text(cfg, sample):
    hit = ctx.match(cfg, sample)
    if hit:
        source = tr(MODES[hit['mode']])+'  ·  '+hit['value']
        result = wheel(cfg, hit['ring'])
    else:
        follows = cfg.get('global_follow', True) and sample.app in cfg['rules']
        source = tr('应用规则' if follows else '全局默认')
        primary = model.active_wheels(cfg,sample.app)[0]
        result = tr(model.title(cfg,primary))
        if cfg.get('keyboard_enabled'):
            other = model.active_wheels(cfg,sample.app,'keyboard')[0]
            if primary != other:
                result = tr('鼠标')+' · '+result+'  /  '+tr('键盘')+' · '+tr(model.title(cfg,other))
    if not sample.host and sample.app in ctx.BROWSERS and cfg.get('site_matching'):
        source = tr('未获得域名')+'  ·  '+source
    return source+'  →  '+result


def panel(w, tabs):
    cfg = w.cfg
    body = col(gap=12)
    def follow(v):
        w.change(lambda: cfg.update(global_follow=v))
    add(body, add(row(),tabs,1,lab('跟随前台应用',14,'text',True),Switch(cfg['global_follow'],follow)))
    records = col((0,0,5,0),12)
    capture = btn('识别窗口',symbol='scan',kind='primary')
    output = col(gap=8)
    output.hide()
    timer = QTimer(capture)
    timer.setTimerType(Qt.PreciseTimer)
    timer.setInterval(1000)
    expires = QTimer(output)
    expires.setSingleShot(True)
    def dismiss():
        expires.stop()
        clear(output.layout())
        output.hide()
    expires.timeout.connect(dismiss)
    left = 0
    def tick():
        nonlocal left
        if not capture.isVisible():
            timer.stop()
            capture.setText(tr('识别窗口'))
            return
        left -= 1
        if left:
            capture.setText(tr('切到目标窗口')+'  '+str(left))
            return
        timer.stop()
        capture.setText(tr('识别窗口'))
        sample, error = probe(w)
        if not sample:
            add(output, muted(error))
        else:
            label = sample.app+'.exe'+('   ·   '+sample.host if sample.host else '')
            summary=add(col(gap=4),detail(label,14,'text',True),detail(preview_text(cfg,sample),12))
            actions=add(row(),(summary,1),
                        btn('添加窗口',lambda:edit_rule(w,False,sample=sample),kind='small'))
            if sample.host:
                add(actions,btn('添加网站',lambda:edit_rule(w,True,sample=sample),kind='small'))
            add(actions,btn('',dismiss,'x','ghost','清除预览',30))
            caption=detail(sample.title)
            caption.setMaximumHeight(60)
            add(output,line(),actions,caption)
        output.show()
        expires.start(60000)
    timer.timeout.connect(tick)
    def start():
        nonlocal left
        dismiss()
        if timer.isActive():
            timer.stop()
            capture.setText(tr('识别窗口'))
            return
        left = 4
        tick()
        timer.start()
    capture.clicked.connect(start)
    site_switch = Switch(cfg.get('site_matching',False),lambda v:w.change(lambda:cfg.update(site_matching=v)))
    site_switch.setAccessibleName(tr('网站识别'))
    intro = add(card(16,11),
        setting('匹配预览',capture,'点击后在 3 秒内切到目标窗口，返回这里查看草稿匹配的默认圆盘。'),
        output, line(), setting('网站识别', site_switch,
        '仅在开盘或主动预览时读取 Chrome、Edge 地址栏以提取域名。窗口标题和网址不记入历史。'))
    add(records,intro,muted('网站 → 窗口 → 应用 → 全局默认。同组从上到下匹配。固定触发器优先，键盘模式不变。'
                           if cfg['global_follow'] else '跟随前台应用已关闭，当前使用全局默认。'),
        group(w,True),group(w,False),1)
    add(body,scroll(records))
    return body
