"""On-demand wheel selection. Window data lives only for one lookup."""
from dataclasses import dataclass
import re
import unicodedata

import pad_profiles as pf

BROWSERS = ('chrome', 'msedge')
SITES = ('host', 'domain')
WINDOWS = ('contains', 'title', 'class')
LIMIT = 128
GLOBAL = '__global__'
_MARKS = str.maketrans('', '', '\u200b\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069')


def clean_title(text):
    # Edge, among others, inserts invisible marks into its title suffix.
    return text.translate(_MARKS).strip()


@dataclass(frozen=True, repr=False)
class Window:
    app: str
    title: str = ''
    kind: str = ''
    host: str = ''


def domain(value):
    """Normalize a bare DNS name. A rule never contains a port, URL or path."""
    bad = '请只填写域名，例如 github.com'
    if not value or len(value) > 253 or any(ch in value for ch in '/\\@?#:%'):
        raise ValueError(bad)
    text = unicodedata.normalize('NFC', value.lower()).removesuffix('.')
    try:
        key = text.encode('idna').decode('ascii')
        # Refuse lossy mappings (for example ß -> ss). ASCII punycode can
        # still be entered verbatim when the displayed spelling is ambiguous.
        if not text.isascii() and key.encode('ascii').decode('idna') != text:
            raise ValueError(bad)
    except UnicodeError:
        raise ValueError(bad) from None
    parts = key.split('.')
    if (len(parts) < 2 or len(key) > 253
            or any(not re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', s) for s in parts)):
        raise ValueError(bad)
    return key


def address_host(value):
    # Chromium may omit the scheme in the displayed address.
    if not isinstance(value, str) or not value or len(value) > 8192 or '\\' in value:
        return ''
    if not value.isprintable() or value[0].isspace():
        return ''
    # Do not send a complete URL through a caching parser (e.g. urlsplit).
    origin = re.split(r'[/#?]', re.sub('(?i)^https?://', '', value), maxsplit=1)[0]
    host, sep, port = origin.partition(':')
    if sep and (not re.fullmatch('[0-9]{1,5}', port) or not 0 < int(port) <= 65535):
        return ''
    try:
        return domain(host)
    except (ValueError, UnicodeError):
        return ''


def rule(app, mode, value, ring, enabled=True):
    if (not all(isinstance(s, str) for s in (app, mode, value, ring))
            or mode not in SITES + WINDOWS or type(enabled) is not bool):
        raise ValueError('窗口或网站规则无效')
    app = pf.app_id(app) if app.strip() else ''
    if (app == GLOBAL or not app.isprintable() or app.endswith(('.exe', ' ', '.'))
            or (mode in WINDOWS and not app) or (mode in SITES and app and app not in BROWSERS)):
        raise ValueError('请检查匹配程序，网站仅支持 Chrome 和 Edge')
    value = clean_title(value) if mode in ('title','contains') else value.strip()
    if mode in SITES:
        value = domain(value)
    elif not value or not value.isprintable() or len(value) > 256:
        raise ValueError('请填写 1–256 个字符的单行条件')
    return dict(app=app, mode=mode, value=value, ring=ring, enabled=enabled)


def validate(cfg):
    rules = cfg.get('context_rules', [])
    if (type(cfg.get('site_matching', False)) is not bool
            or not isinstance(rules, list) or len(rules) > LIMIT):
        raise ValueError('窗口和网站规则合计最多 128 条')
    seen = set()
    for row in rules:
        if (not isinstance(row, dict) or set(row) != {'app', 'mode', 'value', 'ring', 'enabled'}
                or rule(**row) != row):
            raise ValueError('窗口或网站规则无效')
        if row['ring'] not in pf.names(cfg):
            raise ValueError('请先移除引用此圆盘的窗口或网站规则')
        key = row['app'], row['mode'], row['value'].casefold()
        if key in seen:
            raise ValueError('已有相同的匹配条件，请编辑原规则')
        seen.add(key)


def candidates(cfg, app):
    if (not app or app == GLOBAL or not cfg.get('global_follow', True)
            or app in cfg.get('excluded_apps', ())):
        return []
    sites, windows = [], []
    for row in cfg.get('context_rules', ()):
        if not row['enabled'] or row['app'] not in ('', app):
            continue
        if row['mode'] in SITES:
            if app in BROWSERS and cfg.get('site_matching'):
                sites.append(row)
        else:
            windows.append(row)
    return sites + windows


def preset_host_matches(expected, actual):
    # Chromium can omit www in the displayed address. Keep custom host rules exact.
    return expected == actual or (expected == 'www.bilibili.com' and actual == 'bilibili.com')


def match(cfg, window):
    """First enabled rule per tier wins. No fallback to text claiming to be a URL."""
    title = clean_title(window.title).casefold()
    fallback = None
    for row in candidates(cfg, window.app):
        mode, key = row['mode'], row['value'].casefold()
        if mode not in SITES and fallback:
            return fallback
        if mode in SITES:
            hit = window.host == key or (mode == 'domain' and window.host.endswith('.' + key))
            if (not hit and not fallback and preset_host_matches(key, window.host)
                    and cfg.get('wheel_style',{}).get(row['ring'],{}).get('web_preset') == key):
                fallback = row
        elif mode == 'class':
            hit = window.kind.casefold() == key
        elif mode == 'title':
            hit = title == key
        else:
            hit = key in title
        if hit:
            return row
    return fallback


def observe(cfg, target, app, *, preview=False):
    """Read only the fields in scope. Preview is a single explicit user request."""
    import pad_win as win
    fields = {r['mode'] for r in candidates(cfg, app)}
    if not preview and not fields:
        return Window(app)
    if win.foreground() != target:
        return None
    if not app or app == GLOBAL or win.excluded(target, cfg.get('excluded_apps', ()), cfg.get('pause_fullscreen', False)):
        return Window(app)
    hwnd = target[0]
    title = win.window_title(hwnd) if preview or fields.intersection(('contains', 'title')) else ''
    kind = win.window_class(hwnd) if preview or 'class' in fields else ''
    host = ''
    if app in BROWSERS and cfg.get('site_matching') and (preview or fields.intersection(SITES)):
        from pad_sites import current_host
        host = current_host(target, timeout=.6 if preview else .10)
        if title and win.window_title(hwnd) != title:
            return None
    if win.foreground() != target:
        return None
    return Window(app, clean_title(title), kind, host)


def start_wheel(cfg, app, device, row=None, fixed=''):
    """Pick a transient starting wheel, preserving the device's normal paging order."""
    ids = pf.rings(cfg, app, device)
    name = fixed or (row['ring'] if row else '')
    if not name:
        return ids, None
    index = pf.names(cfg).index(name)
    if index not in ids:
        ids = [index, *ids[:5]]
    return ids, index
