"""Run with the development venv + lupa. No Windows input or actual catalog."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0,str(Path(__file__).parent/'source'))
import pad_lightroom as lr
import pad_profiles as pf
from lupa.lua51 import LuaRuntime
cfg=lr.install(pf,pf.validate(pf.defaults()))
assert len(cfg['layers'])==10
for name in lr.ROWS:
    assert lr.layout(name)==pf.original(cfg,pf.names(cfg).index(name))
with TemporaryDirectory() as d:
    folder=Path(d)
    dial=lr.Dial(folder)
    lua=LuaRuntime()
    g=lua.globals()
    g.folder=folder.as_posix()
    lua.execute("""
    _PLUGIN={path=folder}
    value=0 writes=0 pid=1 count=1 module='develop'
    sdk={pcall=pcall,currentTime=function() return 800 end,
        getCurrentModuleName=function() return module end,
        getTargetPhoto=function() return {localIdentifier=pid} end,
        getTargetPhotos=function() return count==1 and {1} or {1,2} end,
        activeCatalog=function() return sdk end,
        getValue=function() return value end,
        getRange=function() return -5,5 end,
        setValue=function(k,v) value=v writes=writes+1 end,
        showBezel=function() end, child=function(a,b) return a..'/'..b end,
        sleep=coroutine.yield, startAsyncTask=function(f) pump=coroutine.wrap(f) end}
    function import() return sdk end
    """)
    lua.execute((Path(__file__).parent/'KINEBridge.lrplugin/Init.lua').read_text())
    g.pump()
    def run():
        g.pump()
        dial.tick(1)
    def roll(step):
        dial.roll(step)
        dial.tick(1)
        run()
    dial.start(1,'Exposure')
    run()
    assert g.writes==0 and dial.token!='0'
    roll(-1)
    assert g.value==0.1
    run()
    assert g.writes==1
    roll(1)
    assert g.value==0
    g.value=4.99
    roll(-1)
    assert g.value==5
    g.pid=2
    try:roll(1)
    except ValueError:dial.stop()
    assert g.writes==3 and not dial.target
    for count,module in [(2,'develop'),(1,'library')]:
        g.count,g.module=count,module
        dial.start(1,'Exposure')
        try:run()
        except ValueError:dial.stop()
        else:raise AssertionError()
    g.module='develop'
    dial.start(1,'Exposure')
    run()
    dial.roll(-1)
    dial.tick(2)
    run()
    assert not dial.target and g.writes==3
    print('SIMULATED Lua 5.1 + Python PASS: profiles, read-only arm, +0.10/-0.10 EV, replay, clamp, photo change, multi-selection, module and focus guards')
