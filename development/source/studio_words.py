"""Application strings. Never mutate action IDs, stored user labels or payloads."""
import re
from functools import lru_cache
from studio_actions_en import EN as ACTIONS
from studio_input_en import EN as INPUT
from studio_via_en import EN as DEVICES
from studio_ui_en import EN as UI
LANG='zh'
EN=ACTIONS | INPUT | DEVICES | UI

def language(code):
    global LANG
    LANG=code

def compile_pattern(template):
    pieces=re.split(r'(\{\w+\})',template)
    if not any(p.strip() for p in pieces[::2]):return None
    return re.compile(''.join('(?P<'+p[1:-1]+'>.+?)' if i%2 else re.escape(p) for i,p in enumerate(pieces)))

TEMPLATES=[(compile_pattern(k),v) for k,v in EN.items() if '{' in k and '}' in k]

def tr(text):
    if LANG!='en' or not isinstance(text,str):return text
    if text in EN:return EN[text]
    if not re.search('[\u3400-\u9fff]',text):return text
    if len(text)<550:
        for pattern,fmt in TEMPLATES:
            m=pattern.fullmatch(text) if pattern else None
            if m:
                try:return fmt.format(**{k:EN.get(value,value) for k,value in m.groupdict().items()})
                except (IndexError,KeyError,ValueError):continue
    return text
