"""Settings pages share the editor's draft and save bar."""
import tkinter as tk
from tkinter import ttk,colorchooser
from PIL import Image,ImageTk,ImageDraw
import pad_profiles as pf
from pad_glass import card,switch,label,Pill,MINT,BG,CARD,PANEL,TEXT,SUB
FONT='Microsoft YaHei UI'

def appearance(editor,f):
    from pad_wheel import paint
    cfg=editor.d
    theme=cfg['theme']
    left=card(f,26,79,388,232)
    right=card(f,428,79,348,441)
    options=card(f,26,324,388,196)
    label(right,13,10,'实时预览',15,TEXT,True)
    previewbox=tk.Label(right,bg=CARD,bd=0)
    previewbox.place(x=3,y=49,width=330,height=325)
    layer=ttk.Combobox(right,values=pf.names(cfg),state='readonly',font=(FONT,-13))
    layer.current(editor.layer)
    label(right,12,389,'预览圆盘',13)
    layer.place(x=102,y=382,width=213,height=35)
    layer.bind('<<ComboboxSelected>>',lambda e:refresh())
    def preview():
        draft=dict(cfg,_rings=pf.rings(cfg,editor.app))
        im=paint(draft,layer.current(),'8',editor.app,rotated=True)
        size=round(317*pf.scale(cfg)/1.25)
        im.thumbnail((size,size),Image.Resampling.LANCZOS)
        back=Image.new('RGB',im.size,CARD)
        flat=back.copy()
        flat.paste(im,mask=im.getchannel('A') if im.mode=='RGBA' else None)
        editor.preview=ImageTk.PhotoImage(Image.blend(back,flat,theme['opacity']/100))
        previewbox.configure(image=editor.preview)
    editor.options={}
    for j,(key,title,desc) in enumerate([
        ('compact','精简圆盘','只显示圆环，隐藏上下工具栏'),
        ('hide_tabs','隐藏圆盘名称栏','仅在完整视图中生效'),
        ('meter','实时音量刻度环','使用 KINE 调节系统音量时显示')]):
        y=9+72*j
        label(left,12,y,title,15,TEXT,True)
        label(left,12,y+27,desc,12)
        v=editor.options[key]=tk.BooleanVar(f,cfg.get(key,True))
        def change(key=key,v=v):
            cfg[key]=v.get()
            preview()
        switch(left,v,310,y+10,change)
        if j!=2:tk.Frame(left,bg='#37383e').place(x=14,y=y+57,width=346,height=1)
    for j,(key,title,values,labels) in enumerate([
        ('scale','尺寸',[75,85,100,110,125],['75%','85%','100%','110%','125%']),
        ('opacity','不透明度',[65,75,85,95,100],['65%','75%','85%','95%','100%']),
        ('count','扇区',[4,6,8],['4 个','6 个','8 个'])]):
        x=12+j*121
        label(options,x,6,title)
        combo=ttk.Combobox(options,values=labels,state='readonly',font=(FONT,-13))
        combo.place(x=x,y=31,width=107,height=31)
        combo.current(values.index(theme[key]))
        def choose(e,key=key,values=values):
            theme[key]=values[e.widget.current()]
            preview()
        combo.bind('<<ComboboxSelected>>',choose)
    label(options,12,71,'圆盘强调色',14,TEXT,True)
    status=label(options,140,73,'',12)
    entry=tk.StringVar(options)
    field=tk.Entry(options,textvariable=entry,relief='flat',bg='#191a1e',fg=TEXT,
                   insertbackground=MINT,font=('Consolas',-15),justify='center')
    field.place(x=12,y=144,width=103,height=32)
    palette=tk.Canvas(options,width=355,height=37,bg=CARD,bd=0,highlightthickness=0,cursor='hand2')
    palette.place(x=10,y=100)
    colors=['自动',*pf.ACCENTS,'#ff838e','#ff9858']
    def current():
        return theme['color'] if theme['color']!='自动' else pf.ACCENTS[layer.current()%6]
    def refresh():
        if theme['color']=='自动':entry.set(current().upper())
        status.configure(text='跟随圆盘' if theme['color']=='自动' else current().upper(),fg=SUB)
        image=Image.new('RGB',(1065,111),CARD)
        pen=ImageDraw.Draw(image)
        for i,c in enumerate(colors):
            x=54+i*119
            if theme['color'].lower()==c.lower():pen.ellipse((x-48,6,x+48,102),outline=TEXT,width=5)
            if i==0:
                for j,tone in enumerate(pf.ACCENTS):pen.pieslice((x-34,20,x+34,88),60*j,60*(j+1),fill=tone)
            else:pen.ellipse((x-34,20,x+34,88),fill=c,outline='#ffffff',width=1)
        palette.im=ImageTk.PhotoImage(image.resize((355,37),Image.Resampling.LANCZOS))
        palette.delete('all')
        palette.create_image(0,0,image=palette.im,anchor='nw')
        preview()
    def set_color(value):
        if value is None:return
        theme['color']=value
        entry.set(current().upper())
        refresh()
    def typed(event=None):
        val=entry.get().strip()
        if not val.startswith('#'):val='#'+val
        if pf.valid_color(val):
            theme['color']=val.lower()
            refresh()
        else:status.configure(text='请输入六位色值，如 #66CCFF',fg='#ffb895')
    field.bind('<KeyRelease>',typed)
    field.bind('<<Paste>>',lambda e:field.after_idle(typed))
    field.bind('<FocusOut>',lambda e:entry.set(current().upper()))
    palette.bind('<Button-1>',lambda e:set_color(colors[min(8,(e.x*3+5)//119)]))
    Pill(options,'取色器',104,lambda:set_color(colorchooser.askcolor(current(),parent=f,title='选择圆盘强调色')[1])).place(x=125,y=143,width=104,height=34)
    Pill(options,'跟随圆盘',120,lambda:set_color('自动')).place(x=239,y=143,width=120,height=34)
    set_color(theme['color'])
    editor.hint.configure(text='强调色应用于全部圆盘。选择「跟随圆盘」可恢复每个圆盘的默认颜色。')
