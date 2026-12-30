"""Pinned public JSON only. No actual keyboard required or accessed."""
import hashlib,urllib.request
from test_devices import Path,json,FakeUSB,d,v,tempfile,patch,pf,endpoint
def simulate(f,p):
    h=FakeUSB()
    keys=p['keys']
    if f in ('numpad.json','base.json'):
        for i,role in d.recommend(p).items():
            h.state['0,'+d.pos(keys[i])]=next(k for k,v in d.LABEL.items() if v==('Num' if role=='启动' else role))
    link=d.Link(h)
    before=link.read(p)
    base={a[2:]:v for a,v in before['map'].items() if a.startswith('0,')}
    roles=d.recommend(p,base)
    if len(keys)>32:
        assert not roles
        ids=sorted([i for i,k in enumerate(keys) if k['x']>=16],key=lambda i:keys[i]['y'])
        assert len(ids)>=10
        roles=dict(zip(ids,['启动',*'789456123']))
    wheel=next(iter(p['encoders']),None)
    if wheel and len(roles)>10:roles=dict(list(roles.items())[:10])
    plan=d.compile_plan(p,roles,before,2,wheel)
    if f in ('numpad.json','base.json'):assert set(plan['native'])==set(d.NAV.values())
    d.transfer(link,p,endpoint(),before,plan)
    changed={a for a,b in link.read(p)['map'].items() if b!=before['map'][a]}
    assert changed==set(plan['changes'])
    allowed={'0,'+d.pos(keys[i]) for i in roles}|{f'0,{wheel},{i}' for i in range(2)}
    assert changed<=allowed
    d.transfer(link,p,endpoint(),restore=True)
    assert link.read(p)==before
    print(f"{p['name']}  keys={len(keys)}  encoders={len(p['encoders'])}  changed={len(changed)}  checked={len(before['map'])}  restored=OK")
if __name__=='__main__':
    cache=Path('simulation/via-fixtures')
    cache.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp,patch.object(pf,'CONFIG',Path(tmp)/'pad.json'):
        for f,(url,sha) in json.loads(Path(__file__).with_name('via_sources.json').read_text()).items():
            file=cache/f
            if not file.exists():
                with urllib.request.urlopen(url,timeout=15) as source:raw=source.read(1500001)
            else:raw=file.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError(f)
            if not file.exists():file.write_bytes(raw)
            simulate(f,v.parse(raw))
