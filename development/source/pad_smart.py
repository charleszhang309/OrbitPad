"""Local smart text. No platform access, persistence, interpolation of input or evaluation."""
import json
import re
from datetime import datetime
from pathlib import PureWindowsPath
from urllib.parse import quote, unquote, urlsplit

LIMIT = 32768
VARIABLES = ('selection', 'clipboard', 'date', 'time', 'datetime', 'app', 'window', 'filename', 'filepath')
FIELD = re.compile(r'\{(' + '|'.join(VARIABLES) + r')\}')
ACTIONS = {
    'select': ('处理选中文字', 'Selection tools'),
    'clip': ('处理剪贴板', 'Clipboard tools'),
    'translate': ('翻译选区', 'Translate selection'),
    'summary': ('总结选区', 'Summarize selection'),
    'polish': ('润色选区', 'Polish selection'),
    'explain': ('解释选区', 'Explain selection'),
    'ask': ('针对选区提问', 'Ask about selection'),
    'review': ('审查代码', 'Review code'),
    'debug': ('分析报错', 'Analyze error'),
    'comment': ('生成注释', 'Add comments'),
    'refactor': ('重构建议', 'Suggest refactoring'),
    'points': ('提取要点', 'Extract key points'),
    'search': ('搜索选区', 'Search selection'),
    'trim': ('去除首尾空格', 'Trim whitespace'),
    'spaces': ('合并多余空格', 'Collapse spaces'),
    'join': ('合并换行', 'Join lines'),
    'blank': ('删除空白行', 'Remove blank lines'),
    'upper': ('转换为大写', 'Uppercase'),
    'lower': ('转换为小写', 'Lowercase'),
    'unique': ('每行去重', 'Remove duplicate lines'),
    'sort': ('按行排序', 'Sort lines'),
    'stats': ('文本统计', 'Text statistics'),
    'encode': ('URL 编码', 'URL encode'),
    'decode': ('URL 解码', 'URL decode'),
    'json': ('格式化 JSON', 'Format JSON'),
    'compact': ('压缩 JSON', 'Compact JSON'),
    'domain': ('提取域名', 'Extract domain'),
    'basename': ('提取文件名', 'Extract filename'),
    'parent': ('提取目录', 'Extract directory'),
}
SYSTEM = {
    'prev': ('移到上一显示器', 'Move to previous monitor'),
    'next': ('移到下一显示器', 'Move to next monitor'),
    'center': ('窗口居中', 'Center window'),
    'title': ('复制窗口标题', 'Copy window title'),
    'program': ('复制程序路径', 'Copy program path'),
    'location': ('程序所在目录', 'Program folder'),
    'home': ('打开用户目录', 'Home folder'),
    'downloads': ('打开下载目录', 'Downloads folder'),
    'mixer': ('音量混合器', 'Volume mixer'),
    'sound': ('声音输出设置', 'Sound settings'),
    'network': ('网络设置', 'Network settings'),
    'bluetooth': ('蓝牙设置', 'Bluetooth settings'),
    'lock': ('锁定电脑', 'Lock computer'),
    'filename': ('复制文件名', 'Copy filename'),
    'directory': ('复制所在目录', 'Copy parent folder'),
    'terminal': ('在此打开终端', 'Open terminal here'),
}
PROMPTS = {
    'translate': ('请翻译成简体中文，保留原有格式。', 'Translate into English, preserving formatting.'),
    'summary': ('请简要总结以下内容。', 'Summarize this text.'),
    'polish': ('请润色以下内容，保留原意。', 'Polish this text without changing its meaning.'),
    'explain': ('请用通俗的语言解释以下内容。', 'Explain this in plain language.'),
    'ask': ('我的问题：', 'My question: '),
    'review': ('请审查以下代码，列出问题和修改建议。', 'Review this code for issues and suggest fixes.'),
    'debug': ('请分析以下错误的原因和排查步骤。', 'Explain the error and suggest diagnostic steps.'),
    'comment': ('请为以下代码添加注释，保持逻辑不变。', 'Comment this code without changing its behavior.'),
    'refactor': ('请给出保持行为不变的重构建议。', 'Suggest refactoring without changing behavior.'),
    'points': ('请提取要点，区分事实和观点。', 'Extract key points and separate facts from opinions.'),
}


SELECTION = frozenset((*PROMPTS,'select','search'))


def bounded(value):
    if not isinstance(value, str) or len(value) > LIMIT or not value.strip() or '\0' in value:
        raise ValueError('text')
    value.encode('utf-8')
    return value


def render(template, read, now=None):
    """Fetch only requested variables, exactly once and never recursively."""
    stamp = now or datetime.now()
    values = {k: stamp.strftime(f) for k, f in
              [('date', '%Y-%m-%d'), ('time', '%H:%M:%S'), ('datetime', '%Y-%m-%d %H:%M:%S')]}
    size = len(template)
    def replace(match):
        nonlocal size
        key = match[1]
        if key not in values:
            values[key] = bounded(read(key))
        size += len(values[key]) - len(match[0])
        if size > LIMIT:
            raise ValueError('size')
        return values[key]
    return bounded(FIELD.sub(replace, template))


def json_text(text, compact):
    # Preserve number spelling, duplicate keys and strings (including escapes).
    def reject(_):
        raise ValueError('json')
    json.loads(text, parse_constant=reject, parse_float=str, parse_int=str)
    parts = []
    depth = size = 0
    prev = ''
    for item in re.findall(r'"(?:[^"\\]|\\.)*"|[^\s"{}\[\],:]+|[{}\[\],:]', text):
        if item in (']', '}'):
            depth -= 1
        if not compact:
            if (prev in ('[', '{', ',') and item not in (']', '}')) or (
                    item in (']', '}') and prev not in ('[', '{')):
                parts.append('\n' + '  ' * depth)
                size += 1 + depth * 2
            elif prev == ':':
                parts.append(' ')
                size += 1
        parts.append(item)
        size += len(item)
        if size > LIMIT:
            raise ValueError('size')
        if item in ('[', '{'):
            depth += 1
        prev = item
    return ''.join(parts)


def recommend(text):
    value = bounded(text).strip()
    if value.startswith(('{', '[')):
        try:
            json_text(value, True)
            return 'json', 'compact'
        except (ValueError, RecursionError):
            pass
    try:
        url = urlsplit(value)
        if url.scheme in ('https', 'http') and url.hostname:
            return 'domain', 'decode'
    except ValueError:
        pass
    if '\n' not in value and PureWindowsPath(value).is_absolute():
        return 'basename', 'parent'
    if re.search(r'(?m)^\s*(?:def |class |import |function |const |#include |SELECT )', value):
        return 'review', 'explain'
    if '\n' in value:
        return 'unique', 'sort'
    return ('translate', 'explain') if value.isascii() else ('summary', 'polish')


def transform(key, text, english=False):
    value = bounded(text)
    if key in PROMPTS:
        return bounded(PROMPTS[key][int(english)] + '\n\n' + value)
    if key in ('select', 'clip', 'search'):
        return value
    lines = value.splitlines()
    if key == 'stats':
        fmt = 'Characters {}   Lines {}   Words {}' if english else '字符 {}   行 {}   空白分词 {}'
        return fmt.format(len(value), len(lines), len(value.split()))
    if key == 'decode' and re.search(r'%(?![0-9a-fA-F]{2})', value):
        raise ValueError('url')
    if key == 'domain' and urlsplit(value.strip()).scheme not in ('http','https'):
        raise ValueError('url')
    operation = {
        'trim': value.strip, 'upper': value.upper, 'lower': value.lower,
        'spaces': lambda: re.sub(r'[ \t]+', ' ', value),
        'join': lambda: ' '.join(line.strip() for line in lines if line.strip()),
        'blank': lambda: '\n'.join(line for line in lines if line.strip()),
        'unique': lambda: '\n'.join(dict.fromkeys(lines)),
        'sort': lambda: '\n'.join(sorted(lines)),
        'encode': lambda: quote(value, safe=''), 'decode': lambda: unquote(value, errors='strict'),
        'json': lambda: json_text(value, False), 'compact': lambda: json_text(value, True),
        'domain': lambda: urlsplit(value.strip()).hostname,
        'basename': lambda: PureWindowsPath(value.strip().strip('"')).name,
        'parent': lambda: str(PureWindowsPath(value.strip().strip('"')).parent),
    }
    return bounded(operation[key]())
