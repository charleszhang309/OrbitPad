local tasks = import 'LrTasks'
local app = import 'LrApplication'
local view = import 'LrApplicationView'
local dev = import 'LrDevelopController'
local file = import 'LrFileUtils'
local path = import 'LrPathUtils'
local date = import 'LrDate'
local dialogs = import 'LrDialogs'
local function item(name) return path.child(_PLUGIN.path, name) end
local function put(name, value)
    local f = assert(io.open(item(name), 'w'))
    f:write(value)
    f:close()
end
local function read()
    local f = io.open(item('request'), 'r')
    if not f then return end
    local line = f:read('*l')
    f:close()
    return line
end
local params = {Exposure=0.1, Contrast=2, Highlights=2, Shadows=2, Whites=2,
    Blacks=2, Temperature=50, Tint=1, Clarity=2, Vibrance=2}
local armed
local function photo()
    if view.getCurrentModuleName() ~= 'develop' then return end
    local cat = app.activeCatalog()
    local p = cat:getTargetPhoto()
    if p and #cat:getTargetPhotos() == 1 then return p.localIdentifier end
end
local function handle(id, key, count, token, stamp)
    local now = date.currentTime()
    if not params[key] or not count or math.abs(count)>12 then return 'invalid' end
    if count==0 then
        armed = nil
        if view.getCurrentModuleName() ~= 'develop' then return 'develop' end
        local p = photo()
        if not p then return 'single' end
        local v = dev.getValue(key)
        if type(v)~='number' then return 'unsupported' end
        armed = {pid=p, key=key, token=id, stamp=now}
        return 'ready '..v..' '..string.format('%.4f',now)
    end
    if not armed or token~=armed.token or key~=armed.key or not stamp
        or now-stamp>1.5 or now<stamp-0.1 then return 'expired' end
    if armed.pid~=photo() then armed=nil return 'changed' end
    local lo,hi = dev.getRange(key)
    local v = dev.getValue(key)
    if type(lo)~='number' or type(hi)~='number' or type(v)~='number' then return 'unsupported' end
    local unit = key=='Temperature' and lo<=0 and 2 or params[key]
    local nextValue = math.min(hi,math.max(lo,v+count*unit))
    if armed.pid~=photo() or read()~=armed.line then return 'changed' end
    if nextValue~=v then dev.setValue(key,nextValue) end
    local actual = dev.getValue(key)
    armed.stamp = now
    return 'ok '..actual..' '..string.format('%.4f',now)
end
local run = {}
KINE_run = run
tasks.startAsyncTask(function()
    local last = read()
    put('online', tostring(date.currentTime()))
    while KINE_run==run do
        local ok,err=tasks.pcall(function()
            local line = read()
            if line and line~=last then
                last=line
                local id,key,n,token,stamp=line:match('^(%x+) (%a+) (%-?%d+) (%x+) ([%d%.]+)$')
                if id then
                    if armed then armed.line=line end
                    local good,msg=tasks.pcall(handle,id,key,tonumber(n),token,tonumber(stamp))
                    if not good then armed=nil put('error.log',tostring(msg)) msg='error' end
                    put('response',id..' '..msg)
                    local value=msg:match('^%a+ ([%d%.%-]+)')
                    if value then dialogs.showBezel('KINE  '..key..'   '..value,1) end
                end
            end
            if armed and (date.currentTime()-armed.stamp>16 or armed.pid~=photo()) then
                put('ended',armed.token)
                armed=nil
            end
        end)
        if not ok then armed=nil put('error.log',tostring(err)) end
        tasks.sleep(armed and 0.04 or 0.2)
    end
end)
