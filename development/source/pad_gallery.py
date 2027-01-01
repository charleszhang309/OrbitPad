"""Read-only template catalog. No downloaded code, links, or app associations."""
from copy import deepcopy
import pad_profiles as pf
import pad_store
import studio_schema as model

GROUPS={
    '跨平台':('跨平台编辑','跨平台浏览'),
    '效率':('常用操作','窗口管理','文件管理','媒体控制'),
    '上下文操作':('AI 文本助手','Codex 开发助手','剪贴板工具箱','Windows 效率工具','阅读与研究'),
    '应用':('网页浏览','编程开发','办公编辑'),
}
SOURCES={'office':'Office','adobe':'Adobe'}


def bundled():
    return [dict(group=group,name=name,version=1,doc=model.template_doc(name))
            for group,names in GROUPS.items() for name in names]


def online():
    """Only consume the two official pack families, after digest verification."""
    entries=[]
    for item in pad_store.index():
        source=item['id']
        if source not in SOURCES:continue
        pack=pad_store.download(item)
        if not pf.valid_color(pack['color']):raise ValueError('圆盘颜色无效')
        for profile in pack['profiles']:
            name=model.cat.name_of(profile['title'],20)
            slots=deepcopy(profile['keys'])
            for label,key in slots.values():
                model.cat.name_of(label)
                pf.chord(key)
            doc=dict(format='orbitpad-wheel-1',name=name,slots=slots,icons={},
                     style=dict(count=8,accent=pack['color']))
            entries.append(dict(group=SOURCES[source],name=name,version=item['version'],doc=doc))
    if not entries:raise ValueError('未找到在线模板')
    return entries


def identity(entry):
    return entry['group'],entry['name']


def installed(cfg,app):
    result=[]
    for idx in model.app_wheels(cfg,app):
        fmt=model.style(cfg,idx)
        meta=fmt.get('gallery')
        if not meta and fmt.get('template'):
            meta=next(({k:r[k] for k in ('group','name','version')} for r in bundled()
                       if r['name']==fmt['template']),None)
        if meta:result.append(dict(meta,index=idx))
    return result


def update_for(inst,entries):
    return next((r for r in entries if identity(r)==identity(inst)
                 and r['version']>inst['version']),None)


def install(cfg,app,entry,previous=None):
    """Update only this binding. The old wheel and every other binding survive."""
    ids=model.app_wheels(cfg,app)
    if previous is not None:
        old=next((r for r in installed(cfg,app) if r['index']==previous),None)
        if not old or not update_for(old,[entry]):raise ValueError('没有可用更新')
    # Prepare independently even when all six positions are occupied.
    base=deepcopy(cfg)
    model.set_wheels(base,app,ids[:1])
    draft,i,disabled=model.prepare_wheel(base,app,entry['doc'])
    if disabled:raise ValueError('圆盘动作无效')
    model.style(draft,i,True)['gallery']={k:entry[k] for k in ('group','name','version')}
    if previous is None:ids.append(i)
    else:ids[ids.index(previous)]=i
    model.set_wheels(draft,app,ids)
    pf.validate(draft)
    return draft,i
