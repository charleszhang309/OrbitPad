from functools import lru_cache
import math,os
from PIL import Image,ImageDraw,ImageFont,ImageChops
from pad_profiles import *
import pad_catalog as catalog_actions
from studio_words import tr
import studio_schema as model

@lru_cache(1)
def atlas():
    import zipfile
    with zipfile.ZipFile(Path(__file__).with_name('glyphs.dat')) as file:
        return {key:file.read(key) for key in file.namelist()},json.loads(file.read('aliases.json'))

@lru_cache(192)
def glyph(name,tone):
    import io
    try:
        data,aliases=atlas()
        name=aliases.get(name,name)
        if name not in data:name='command'
        with Image.open(io.BytesIO(data[name])) as mask:
            result=Image.new('RGBA',mask.size,tone)
            result.putalpha(mask.getchannel('A'))
            return result
    except (OSError,KeyError,ValueError):return None
W,H=580,632
CX,CY=290,306
S=3
BG='#101421'
PANEL='#232b3d'
TEXT='#f2f6ff'
SUB='#acb8cf'
@lru_cache(64)
def font(n,bold):
    base=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'
    for normal,heavy in [('msyh.ttc','msyhbd.ttc'),('segoeui.ttf','segoeuib.ttf'),('arial.ttf','arialbd.ttf')]:
        path=base/(heavy if bold else normal)
        if path.is_file():
            try:return ImageFont.truetype(str(path),n*S)
            except OSError:pass
    return ImageFont.load_default(size=n*S)
def hit(x,y,keys=RING):
    if 55<=y<=92 and 19<=x<559:return ('layer',int((x-19)//90))
    if 12<=y<=46 and 333<=x<=445:return ('mode',None)
    if 11<y<49 and x>=528:return ('exit',None)
    if 11<y<49 and 456<=x<528:return ('edit',None)
    if 519<=y<=570 and 20<=x<560:return ('slot','0/*'[int((x-20)//180)])
    dx,dy=x-CX,y-CY
    r=math.hypot(dx,dy)
    if r<=79:return ('slot','5')
    if 84<=r<=200:
        a=(math.degrees(math.atan2(dy,dx))+90)%360
        arc=360/len(keys)
        if abs((a+arc/2)%arc-arc/2)<arc/2-.7:return ('slot',keys[round(a/arc)%len(keys)])
    return ('',None)
def paint(cfg,idx,key,exe,ready=True,rotated=False):
    im=Image.new('RGBA',(W*S,H*S),BG)
    g=ImageDraw.Draw(im)
    col=model.accent(cfg,idx) if 'theme' in cfg else ACCENTS[idx%len(ACCENTS)]
    colors=model.style(cfg,idx).get('colors',{})
    keyboard=cfg.get('keyboard_enabled',True)
    from PIL.ImageColor import getrgb
    def contrast(c):
        r,g,b=getrgb(c)
        return .2126*r+.7152*g+.0722*b
    ink=col if contrast(col)>145 else '#f5f7ff'
    badge='#101827' if contrast(col)>145 else '#ffffff'
    def resize(image,w,h):
        return image.resize((round(w*scale(cfg)),round(h*scale(cfg))),Image.Resampling.LANCZOS)
    layer={k:model.slot(cfg,idx,k) for k in model.KEYS}
    if cfg.get('_return'):layer['5']=['返回上一级','']
    from pad_icons import thumb
    def draw_icon(pic,x,y):
        left,top=round(x*S-pic.width/2),round(y*S-pic.height/2)
        if level>=40:
            # A thin, dark keyline keeps light glyphs readable over white windows.
            shadow=Image.new('RGBA',pic.size,BG)
            shadow.putalpha(pic.getchannel('A'))
            for dx,dy in ((-2,0),(2,0),(0,-2),(0,2)):
                im.alpha_composite(shadow,(left+dx,top+dy))
        im.alpha_composite(pic,(left,top))
    def icon(key,x,y):
        pic=thumb(cfg.get('icons',{}).get(names(cfg)[idx],{}).get(key),24*S)
        if pic:draw_icon(pic,x,y)
        return bool(pic)
    def box(coords,r,fill,border=None):
        g.rounded_rectangle(tuple(int(z*S) for z in coords),r*S,fill,outline=border,width=S)
    level=model.transparency(cfg)
    def txt(x,y,s,size=14,color=TEXT,b=False,anchor='mm',width=180):
        s=tr(s)
        while size>9 and font(size,b).getlength(s)>width*S:size-=1
        if font(size,b).getlength(s)>width*S:
            while s and font(size,b).getlength(s+'…')>width*S:s=s[:-1]
            s+='…'
        stroke=2 if level>=40 and 104<=y<=508 else 0
        g.text((round(x*S),round(y*S)),s,font=font(size,b),fill=color,anchor=anchor,
               stroke_width=stroke,stroke_fill='#101421')
    def circle(r,color,outline=None):
        box((CX-r,CY-r,CX+r,CY+r),r,color,outline)
    def point(angle,r):
        return (CX+math.cos(math.radians(angle))*r,CY+math.sin(math.radians(angle))*r)
    for j,h in enumerate([10,22,15]):
        box((22+j*7,30-h/2,26+j*7,30+h/2),2,col)
    txt(54,29,'OrbitPad',16,TEXT,True,'lm')
    txt(141,30,exe[:15],12,SUB,False,'lm',100)
    for j in range(2):
        for i in range(3):
            box((258+j*5,24+i*5,260+j*5,26+i*5),1,SUB)
    txt(300,29,'拖动',12,SUB)
    macro=cfg.get('macro',False)
    tone='#ffca83' if macro else '#6be6cc'
    if keyboard:
        box((333,13,445,46),9,'#362e25' if macro else '#193537')
        txt(376,29,'宏模式' if macro else '数字模式',14,tone,True,width=74)
        for coords in [[(416,26),(430,26),(426,22)],[(430,32),(416,32),(420,36)]]:
            g.line([(x*S,y*S) for x,y in coords],fill=tone,width=3)
    box((456,13,523,46),8,PANEL)
    txt(489,29,'编辑',13)
    txt(548,29,'×',22,SUB)
    choices=cfg.get('_rings',list(range(6)))
    for i,idx2 in enumerate(choices):
        n=model.title(cfg,idx2)
        x=19+90*i
        box((x,55,x+86,91),9,col if idx2==idx else PANEL)
        txt(x+43,73,n,13,badge if idx2==idx else SUB,True,width=77)
    keys=ring_keys(cfg,idx)
    arc=360/len(keys)
    active=key if rotated else cfg.get('_hover')
    theme=cfg.get('theme',{})
    base=disc(keys,active,colors.get(active,col),theme.get('finish','midnight'),level)
    im.paste(base,((CX-202)*S,(CY-202)*S),None if cfg.get('compact') else face_mask())
    for i,k in enumerate(keys):
        angle=i*arc-90
        chosen=k==active
        x,y=point(angle,140 if len(keys)<=8 else 145)
        tone=colors.get(k,ink if chosen else '#cad5ec')
        if contrast(tone)<100:tone='#e7efff'
        label=layer[k][0]
        symbol=action_mark(label)
        show_key=keyboard and not cfg.get('_mouse') and k.isdecimal()
        icon_x=x-12 if show_key else x
        has_image=icon(k,icon_x,y-13)
        if not has_image and (cfg.get('schema_version') or not show_key) and not layer[k][1].startswith('LR:'):
            pic=glyph(catalog_actions.icon_for(*layer[k]),tone)
            if pic:
                draw_icon(pic,icon_x,y-13)
                has_image=True
        if not has_image and layer[k][1] in ('LR:Exposure','LR:Contrast','LR:Highlights','LR:Shadows','LR:Temperature','LR:Tint','LR:Whites','LR:Blacks'):
            a=layer[k][1][3:]
            x0,y0=round(icon_x*S),round((y-13)*S)
            def dot(r,x0=x0,y0=y0):
                return (x0-r*S,y0-r*S,x0+r*S,y0+r*S)
            if a=='Exposure':
                for angle0 in range(0,360,45):
                    u,v=math.cos(math.radians(angle0)),math.sin(math.radians(angle0))
                    g.line([(x0+u*r*S,y0+v*r*S) for r in (6,8.5)],fill=tone,width=S)
                g.ellipse(dot(4),outline=tone,width=S)
            elif a=='Tint':
                g.polygon([(x0,y0-8*S),(x0+5*S,y0),(x0-5*S,y0)],fill=tone)
                g.pieslice(dot(5),0,180,fill=tone)
            elif a=='Temperature':
                g.rounded_rectangle((x0-2*S,y0-8*S,x0+2*S,y0+4*S),2*S,outline=tone,width=S)
                g.ellipse((x0-3*S,y0+S,x0+3*S,y0+7*S),fill=tone)
            else:
                g.ellipse(dot(7),outline=tone,width=S)
                if a!='Blacks':
                    start={'Highlights':180,'Shadows':0,'Contrast':90,'Whites':0}[a]
                    g.pieslice(dot(7),start,start+(360 if a=='Whites' else 180),fill=tone)
            has_image=True
        if not has_image and symbol:
            xy=(round(icon_x*S),round((y-13)*S))
            if label in ('向左旋转','向右旋转','自动求和'):
                txt(icon_x,y-13,{'向左旋转':'↶','向右旋转':'↷','自动求和':'Σ'}[label],18,tone,True)
            else:
                face=marks()
                if face:g.text(xy,symbol,font=face,fill=tone,anchor='mm')
                else:symbol=''
        z=x+13 if has_image or symbol else x
        if show_key:
            box((z-9,y-22,z+9,y-4),7,col if chosen else '#39445a')
            txt(z,y-13,k,11,badge if chosen else '#d1dce7',True)
        txt(x,y+12,label,14 if len(keys)<=8 else 12,tone if chosen else '#edf2ff',True,
            width=91 if len(keys)<=8 else 71 if len(keys)==10 else 64)
    from pad_lightroom import hint
    center=key if rotated else '5'
    if cfg.get('_return') or not icon(center,CX,CY-41):
        txt(CX,CY-41,model.title(cfg,idx),12,'#acc0ce',True,width=106)
    tint=colors.get(center,ink)
    txt(CX,CY-11,layer[center][0],18,tint if contrast(tint)>110 else '#edf2ff',True,width=139)
    code=layer[center][1]
    detail=catalog_actions.describe(cfg,code) if code.startswith(('OS:','OD:','OX:','OM:','OR:','OW:')) else hint(code)
    if cfg.get('_return') and center=='5':detail='返回'
    txt(CX,CY+14,detail or '点击编辑分配',12,'#dce6ef',width=126)
    box((CX-48,CY+32,CX+48,CY+53),10,'#222f3a')
    help_text='5 / Enter 确认' if rotated else '5  ·  直选'
    if cfg.get('_release'):help_text='松手执行'
    elif cfg.get('_mouse'):help_text='左键确认'
    txt(CX,CY+42,help_text,11,'#c1d3df',True,width=89)
    for i,k in enumerate('0/*'):
        x=20+180*i
        box((x,519,x+175,570),10,PANEL,col if k==key else None)
        if not icon(k,x+24,544):
            if cfg.get('_mouse'):
                txt(x+87,544,layer[k][0],14,TEXT,True,width=155)
                continue
            txt(x+24,544,k,18,ink,True)
        txt(x+47,544,layer[k][0],14,TEXT,True,'lm',119)
    footer='滚轮或 ± 选择   ·   5 / Enter 确认   ·   长按 5 切模式   ·   小数点换层'
    if cfg.get('_mouse'):footer='指向扇区松手执行   ·   回到圆心取消' if cfg.get('_release') else '左键确认   ·   右键或 Esc 取消'
    txt(290,589,footer,13,SUB,width=536)
    shown=active if active in layer else key
    txt(290,613,tr('已选')+'   '+tr(layer[shown][0])+'    '+tr(catalog_actions.describe(cfg,layer[shown][1])),12,ink,width=530)
    if cfg.get('compact'):
        image=resize(im.crop(((CX-202)*S,(CY-202)*S,(CX+202)*S,(CY+202)*S)),404,404)
        # Zero-alpha pixels pass through a layered window on Windows.
        # Keep the active area hittable, even at maximum transparency.
        alpha=image.getchannel('A').point(lambda a:max(2,a))
        image.putalpha(ImageChops.multiply(coverage(image.width),alpha))
        return image
    if cfg.get('hide_tabs') or len(choices)<2:
        im.paste(im.crop((0,98*S,W*S,H*S)),(0,52*S))
        im=im.crop((0,0,W*S,(H-46)*S))
    image=resize(im,W,im.height//S)
    if level:image.putalpha(image.getchannel('A').point(lambda a:max(2,a)))
    return image

def chooser(cfg,exe,choices,active):
    im=Image.new('RGB',(420*S,(100+len(choices)*56)*S),BG)
    d=ImageDraw.Draw(im)
    def label(x,y,text,sz,color,b=False):
        d.text((x*S,y*S),tr(text),fill=color,font=font(sz,b),anchor='lm')
    label(22,30,'切换圆盘',19,TEXT,True)
    label(154,31,exe[:22],13,SUB)
    for j,i in enumerate(choices):
        y=60+j*56
        tone=model.accent(cfg,i)
        d.rounded_rectangle((16*S,y*S,404*S,(y+48)*S),12*S,fill=tone if active==i else PANEL)
        label(32,y+24,str(j+1),15,BG if active==i else tone,True)
        label(72,y+24,model.title(cfg,i),16,BG if active==i else TEXT,True)
    label(25,im.height//S-21,'滚轮选择    ·    Enter 确认    ·    Esc 取消',13,SUB)
    return im.resize((420,im.height//S),Image.Resampling.LANCZOS)




@lru_cache(1)
def marks():
    path=Path(os.environ['WINDIR'])/'Fonts'/'SegoeIcons.ttf'
    try:return ImageFont.truetype(str(path if path.exists() else path.with_name('segmdl2.ttf')),17*S)
    except OSError:return None

def action_mark(title):
    for keywords,code in [
        ('打开文件夹',0xe8b7),('独立对话',0xe8a7),('侧边对话',0xe8bd),('底部面板',0xe8a5),
        ('复制链接',0xe71b),('复制目录',0xe8d5),('复制会话路径',0xe8c8),
        ('新建 新标签 新幻灯',0xe710),('置顶',0xe718),('审查',0xe8a1),('搜索 查找',0xe721),
        ('模型',0xe8f1),('推理',0xea80),('待处理',0xe823),('上一 后退 靠左',0xe72b),
        ('下一 前进 靠右',0xe72a),('放大',0xe8a3),('缩小',0xe71f),('复制',0xe8c8),('粘贴',0xe77f),
        ('撤销',0xe7a7),('保存',0xe74e),('筛选',0xe71c),('刷新',0xe72c),('剪切',0xe8c6),
        ('放映',0xe768),('加粗',0xe8dd),('斜体',0xe8db),('下划线',0xe8dc),('居中',0xe8e3),
        ('向左旋转',0xe7ad),('向右旋转',0xe7ad),('编辑',0xe70f),('格式',0xe790),('自动求和',0xe710),('替换',0xe8ab),('取消编组',0xe8f6),('编组',0xe8f1)]:
        if any(word in title for word in keywords.split()):return chr(code)
    return ''

def blend(a,b,t):
    from PIL.ImageColor import getrgb
    if isinstance(a,str):a=getrgb(a)
    if isinstance(b,str):b=getrgb(b)
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))

FINISHES={
    'midnight':('#343e54','#111622','#161c2a','#293346'),
    'graphite':('#47494d','#17181c','#1e1f24','#383a3e'),
    'plum':('#563956','#231729','#281d31','#48324f'),
    'lagoon':('#245058','#0c1c24','#122c32','#23444b'),
}

@lru_cache(1)
def face_mask():
    mask=Image.new('L',(404*S,404*S))
    ImageDraw.Draw(mask).ellipse((S,S,403*S,403*S),fill=255)
    return mask

@lru_cache(12)
def disc(keys,key,accent,finish='midnight',transparency=0):
    from PIL.ImageColor import getrgb
    top,bottom,inner,outer=FINISHES[finish]
    alpha=max(1,round((100-transparency)*255/100))
    def surface(rgb):
        return (*rgb,alpha)

    # Shared optical axis for the lens, selected sector and navigation ticks.
    size=404*S
    mid=size//2
    im=Image.new('RGBA',(size,size))
    g=ImageDraw.Draw(im)
    def pt(a,r):
        a=math.radians(a)
        return (round(mid+math.cos(a)*r*S),round(mid+math.sin(a)*r*S))
    def rect(r):
        return (mid-r*S,mid-r*S,mid+r*S,mid+r*S)
    def rim(r,lo,hi,col,w=1):
        g.arc(rect(r),lo,hi,fill=col,width=max(1,round(S*w)))
    arc=360/len(keys)
    pos=keys.index(key)*arc-90 if key and key in keys else None
    g.ellipse(rect(201),fill=surface(getrgb(bottom)))
    # A cool reflected band at the upper edge, warm bounce along the bottom.
    for n in range(400):
        c=surface(blend(top,bottom,min(1,n/238)))
        half=math.sqrt(200**2-(200-n)**2)
        g.line(((202-half)*S,(n+2)*S,(202+half)*S,(n+2)*S),fill=c,width=S)
    rim(200,0,360,'#596479',.8)
    rim(200,202,298,'#aab8d0',1.2)
    rim(198,14,145,'#394158',.8)
    for i in range(len(keys)):
        a=i*arc-90
        lo,hi=a-arc/2,a+arc/2
        if pos==a:
            g.pieslice(rect(187),lo+1,hi-1,fill=(*blend(inner,accent,.28),max(alpha,100)))
            rim(187,lo+1,hi-1,accent,2)
            rim(183,lo+3,hi-3,blend(accent,'#192940',.45),.8)
        g.line([pt(lo,94),pt(lo,177)],fill='#465062',width=2)
        for j in range(-4,5):
            theta=a+j*arc/10
            g.line([pt(theta,189 if j==0 else 191),pt(theta,195)],
                   fill=accent if pos==a else ('#a5b0c2' if j==0 else '#626d84'),width=S if j else 2*S)
    g.ellipse(rect(88),fill=surface(blend(bottom,'#000000',.25)),outline='#475369',width=2)
    for r in range(81,0,-1):
        g.ellipse(rect(r),fill=surface(blend(inner,outer,(r/81)**3)))
    rim(81,0,360,'#526078',.7)
    rim(81,207,301,'#8191ac',1)
    if pos is not None:
        rim(86,pos-arc*.39,pos+arc*.39,accent,2)
        x,y=pt(pos,86)
        g.ellipse((x-4*S,y-4*S,x+4*S,y+4*S),fill=accent,outline='#15212b',width=S)
    return im

@lru_cache(5)
def coverage(width):
    # Coverage is independent of the desktop colour. Avoid ringing outside the circle.
    n=width*8
    mask=Image.new('L',(n,n))
    pad=round(n*1.4/404)
    ImageDraw.Draw(mask).ellipse((pad,pad,n-pad-1,n-pad-1),fill=255)
    return mask.resize((width,width),Image.Resampling.BOX)
