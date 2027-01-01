"""Visual key assignment editor. Draft only until explicitly saved."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog,simpledialog
from copy import deepcopy
import pad_profiles as pf
from pad_glass import BG,PANEL,TEXT,SUB,CARD,card,switch

from pad_glass import MINT,SIDE,Pill,surface
INK='#101923'
FONT='Microsoft YaHei UI'
# Unit coordinates of the keypad, including the double-height keys.
GRID=[('Num',0,0,1,1),('/',1,0,1,1),('*',2,0,1,1),('-',3,0,1,1),
      ('+',3,1,1,2),('Enter',3,3,1,2),('0',0,4,2,1),('.',2,4,1,1)]
GRID += [(k,i%3,1+i//3,1,1) for i,k in enumerate('789456123')]

class Editor:
    def __init__(self,center):
        self.c=center
        self.d=deepcopy(center.cfg)
        self.app=center.app
        self.layer=pf.layer_for(self.d,self.app) if self.d['follow'] else center.layer
        self.tab='direct'
        self.key='7'
        w=self.w=center.editor=tk.Toplevel(center.root)
        icon_file=pf.Path(__file__).with_name('kine.ico')
        if icon_file.is_file():w.iconbitmap(str(icon_file))
        style=ttk.Style(w)
        style.theme_use('clam')
        style.configure('TCombobox',padding=6,bordercolor='#393e42',fieldbackground=PANEL,foreground=TEXT,background=PANEL,arrowcolor=MINT,lightcolor=PANEL,darkcolor=PANEL)
        style.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',PANEL)],selectforeground=[('readonly',TEXT)])
        style.layout('Treeview',[('Treeview.treearea',{'sticky':'nswe'})])
        style.configure('Vertical.TScrollbar',background='#494d57',troughcolor=BG,bordercolor=BG,lightcolor='#494d57',darkcolor='#494d57',arrowcolor=SUB,arrowsize=12)
        style.map('Vertical.TScrollbar',background=[('active','#686e7b')])
        style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=TEXT,rowheight=26,borderwidth=0,font=(FONT,-13))
        style.configure('Treeview.Heading',background='#33393e',foreground=TEXT,relief='flat',font=(FONT,-13,'bold'))
        style.map('Treeview',background=[('selected','#27506a')])
        w.option_add('*TCombobox*Listbox.background',PANEL)
        w.option_add('*TCombobox*Listbox.foreground',TEXT)
        w.title('OrbitPad   ·   控制中心')
        def titlebar():
            import ctypes as ct
            u=ct.windll.user32
            u.GetAncestor.restype=ct.c_void_p
            hwnd=u.GetAncestor(ct.c_void_p(w.winfo_id()),2)
            if icon_file.is_file():
                # Tk may reuse the small icon for both slots. Keep HICONs for this process.
                load=u.LoadImageW
                load.restype=ct.c_void_p
                load.argtypes=[ct.c_void_p,ct.c_wchar_p,ct.c_uint,ct.c_int,ct.c_int,ct.c_uint]
                for big,metric in ((0,49),(1,11)):
                    size=u.GetSystemMetrics(metric)
                    cache=vars(Editor).get('_icons')
                    if cache is None:cache=Editor._icons={}
                    if size not in cache:cache[size]=load(None,str(icon_file),1,size,size,0x10)
                    if cache[size]:u.SendMessageW(ct.c_void_p(hwnd),0x80,big,ct.c_void_p(cache[size]))
            for attr,value in [(20,1),(35,0x1a1615)]:
                ct.windll.dwmapi.DwmSetWindowAttribute(ct.c_void_p(hwnd),attr,ct.byref(ct.c_int(value)),4)
        title_timer=w.after(80,titlebar)
        w.bind('<Destroy>',lambda e:w.after_cancel(title_timer) if e.widget is w else None,add='+')
        w.configure(bg=BG)
        style.configure('TEntry',fieldbackground=PANEL,foreground=TEXT,insertcolor=TEXT,bordercolor='#42444a',lightcolor=PANEL,darkcolor=PANEL,padding=6)
        w.resizable(False,False)
        w.protocol('WM_DELETE_WINDOW',self.close)
        w.bind('<Escape>',self.close)

        self.sidebar=side=tk.Frame(w,bg=SIDE)
        side.place(x=0,y=0,width=186,height=650)
        self.main=body=tk.Frame(w,bg=BG)
        body.place(x=186,y=0,width=804,height=650)
        self.other=None
        self.nav=[]
        logo=tk.Canvas(side,width=165,height=77,bg=SIDE,highlightthickness=0)
        logo.place(x=18,y=15)
        for j,h in enumerate([14,26,18,10]):
            logo.create_line(8+j*7,23-h/2,8+j*7,23+h/2,fill=MINT,width=4,capstyle='round')
        logo.create_text(44,22,text='OrbitPad',fill=TEXT,font=(FONT,-22,'bold'),anchor='w')
        logo.create_text(6,57,text='W I N D O W S    /    0.3',fill=SUB,font=(FONT,-11,'bold'),anchor='w')
        tk.Frame(side,bg='#303136').place(x=22,y=309,width=142,height=1)
        for i,(icon,title) in enumerate([('','键位设计'),('','我的圆盘'),('','应用规则'),('','插件商店'),('','偏好设置'),('','滚轮设置'),('','VIA 设备'),('\ue946','关于与更新'),('\ue8a5','动作库')]):
            y=101+46*(4 if i==8 else i+1 if i>=4 else i)+(14 if 4<=i<8 else 0)
            row=tk.Canvas(side,bg=SIDE,cursor='hand2',highlightthickness=0)
            row.place(x=10,y=y,width=166,height=43)
            glyph=row.create_text(25,21,text=icon,font=('Segoe Fluent Icons',-17),fill=SUB)
            text=row.create_text(50,21,text=title,font=(FONT,-15),fill=TEXT,anchor='w')
            self.nav.append((row,glyph,text))
            row.bind('<Button-1>',lambda e,i=i:self.page(i))
            row.bind('<Enter>',lambda e,row=row:row.configure(bg='#25262b'))
            row.bind('<Leave>',lambda e,row=row:row.configure(bg=SIDE))
        device=card(side,10,553,166,79)
        dot=tk.Canvas(device,width=15,height=15,bg=CARD,highlightthickness=0)
        dot.place(x=7,y=12)
        status=tk.Label(device,font=(FONT,-13,'bold'),bg=CARD,fg=TEXT)
        status.place(x=28,y=6)
        detail=tk.Label(device,font=(FONT,-12),bg=CARD,fg=SUB)
        detail.place(x=28,y=34)
        connection_timer=None
        def connection():
            nonlocal connection_timer
            import hid
            try:online=any(d['usage_page']==1 and d['usage']==6 for d in hid.enumerate(0x36b0,0x3124))
            except OSError:online=False
            dot.delete('all')
            dot.create_oval(2,2,11,11,fill='#65dfbb' if online else MINT,outline='')
            status.configure(text='NOVA KINE' if online else '鼠标与键盘')
            detail.configure(text='USB 已连接' if online else '未连接小键盘')
            connection_timer=w.after(4000,connection)
        connection()
        w.bind('<Destroy>',lambda e:w.after_cancel(connection_timer) if e.widget is w else None,add='+')
        def label(txt,x,y,size=14,fg=SUB,bold=False):
            a=tk.Label(body,text=txt,fg=fg,bg=BG,font=(FONT,-size,'bold' if bold else 'normal'),anchor='w')
            a.place(x=x,y=y)
            return a
        def btn(txt,x,y,width,cmd,primary=False):
            b=Pill(body,txt,width,cmd,primary)
            if y in (277,453):tk.Button.configure(b,bg=CARD,activebackground=CARD)
            b.place(x=x,y=y,width=width,height=34)
            return b
        label('键位设计',25,16,24,TEXT,True)

        self.active=label('当前运行  ·  '+('宏模式' if center.cfg['macro'] else '数字模式'),315,22,14,MINT,True)
        self.modes=[btn(t,574+i*104,17,100,lambda i=i:self.mode(i)) for i,t in enumerate(('数字模式','宏模式'))]
        self.tabs={k:btn(t,26+i*112,70,107,lambda k=k:self.select(tab=k)) for i,(k,t) in enumerate([('direct','独立宏'),('layers','圆盘动作')])}
        self.sel=ttk.Combobox(body,values=pf.names(self.d),state='readonly',font=(FONT,-14))
        self.sel.current(self.layer)
        self.sel.place(x=264,y=70,width=153,height=34)
        self.sel.bind('<<ComboboxSelected>>',lambda e:self.select(layer=self.sel.current()))
        self.auto=tk.BooleanVar(body,self.d['auto'])
        self.single=tk.BooleanVar(body,self.d.get('single',True))
        for i,(txt,var) in enumerate([('按前台应用自动切层',self.auto),('单击 Fn 打开圆盘',self.single)]):
            from PIL import Image,ImageDraw,ImageTk
            images=[]
            for enabled in (False,True):
                track=Image.new('RGBA',(102,57))
                pen=ImageDraw.Draw(track)
                pen.rounded_rectangle((0,0,101,56),28,fill=MINT if enabled else '#344158')
                x=51 if enabled else 6
                pen.ellipse((x,6,x+44,50),fill='#132436' if enabled else TEXT)
                images.append(ImageTk.PhotoImage(track.resize((34,19),Image.Resampling.LANCZOS)))
            toggle=tk.Checkbutton(body,text='  '+txt,variable=var,indicatoron=False,compound='left',image=images[0],
                selectimage=images[1],bg=BG,fg=TEXT,selectcolor=BG,activebackground=BG,cursor='hand2',
                activeforeground=MINT,font=(FONT,-13),anchor='w',bd=0,highlightthickness=0)
            toggle.images=images
            toggle.place(x=450,y=67+i*28)
        tk.Frame(body,bg='#35363a').place(x=26,y=126,width=750,height=1)
        tk.Frame(body,bg='#35363a').place(x=26,y=576,width=750,height=1)
        self.kb=tk.Canvas(body,width=407,height=401,bg=BG,highlightthickness=0)
        self.kb.place(x=22,y=133)
        inspector=card(body,440,137,345,386)
        def label(txt,x,y,size=14,fg=SUB,bold=False):
            parent=inspector if x>=450 and 137<=y<523 else body
            a=tk.Label(parent,text=txt,fg=fg,bg=parent['bg'],font=(FONT,-size,'bold' if bold else 'normal'),anchor='w')
            a.place(x=x-(446 if parent==inspector else 0),y=y-(143 if parent==inspector else 0))
            return a
        self.heading=label('',456,153,19,TEXT,True)
        label('动作名称',456,202)
        self.name=tk.StringVar(w)
        self.keys=tk.StringVar(w)
        self.prompt=label('',456,287)
        for y,v in [(230,self.name),(314,self.keys)]:
            from PIL import ImageTk
            pad=tk.Label(body,bg=CARD,bd=0)
            pad.photo=ImageTk.PhotoImage(surface(318,40,PANEL,7))
            pad.configure(image=pad.photo)
            pad.place(x=458,y=y)
            tk.Entry(body,textvariable=v,relief='flat',bg=PANEL,insertbackground=MINT,fg=TEXT,
                font=(FONT,-16),selectbackground='#35665e').place(x=472,y=y+7,width=290,height=26)
        self.keys.trace_add('write',lambda *a:self.paint() if self.tab=='layers' else None)
        self.name.trace_add('write',lambda *a:self.paint())
        self.help=label('',456,364,13)
        self.help.configure(justify='left',wraplength=310)
        self.timeline=btn('编辑步骤',676,277,100,self.edit_steps)
        btn('图标',680,453,94,self.icon_menu)
        btn('清空此键',458,453,102,self.clear)
        btn('还原此键',570,453,102,self.reset)
        self.feedback=label('',25,540,13)
        self.feedback.configure(wraplength=745,justify='left')
        btn('取消',556,587,93,self.close)
        btn('保存并应用',659,587,117,self.save,True)
        self.d.setdefault('mouse_enabled',bool(self.d.get('mouse_button')))
        self.inputs={}
        for j,(key,title) in enumerate([('keyboard_enabled','键盘'),('mouse_enabled','鼠标')]):
            x=26+j*127
            label(title,x,593,14,TEXT,True)
            enabled=self.d.get(key,True) and (key!='mouse_enabled' or bool(self.d.get('mouse_button')))
            flag=self.inputs[key]=tk.BooleanVar(w,enabled)
            switch(body,flag,x+47,593,lambda k=key:self.toggle_input(k))
        self.input_hint=label('总开关  ·  即时生效',287,594,12)
        btn('管理圆盘',670,73,105,lambda:self.page(1))
        self.display_mode()
        self.fill()
        self.page(0)
        w.geometry('990x650+%d+%d'%(max(0,(w.winfo_screenwidth()-990)//2),max(0,(w.winfo_screenheight()-650)//2)))
        w.lift()
        w.focus_force()
    def toggle_input(self,key):
        flag=self.inputs[key]
        if getattr(self.c,'via_busy',False):
            flag.set(not flag.get())
            return
        draft=deepcopy(self.c.cfg)
        draft[key]=flag.get()
        if key=='mouse_enabled' and flag.get() and not draft.get('mouse_button'):
            draft['mouse_button']=self.d.get('mouse_button') or 2
        try:self.c.cfg=pf.save(draft)
        except (OSError,ValueError):
            flag.set(not flag.get())
            self.input_hint.configure(text='切换失败，请检查配置文件',fg='#ff967c')
            return
        self.d[key]=flag.get()
        if key=='mouse_enabled' and not self.d.get('mouse_button') and draft.get('mouse_button'):
            self.d['mouse_button']=draft['mouse_button']
        self.c.apply_inputs()
        self.input_hint.configure(text=('鼠标' if key=='mouse_enabled' else '键盘')+('已启用' if flag.get() else '已关闭')+'  ·  已保存',fg=MINT)
    def mode(self,i):
        try:pf.set_mode(self.d,self.app,i)
        except ValueError as exc:
            self.feedback.configure(text=str(exc))
            return
        self.display_mode()
    def display_mode(self):
        i=pf.is_macro(self.d,self.app)
        for n,b in enumerate(self.modes):b.configure(bg=MINT if n==i else PANEL,fg=INK if n==i else TEXT)
        changed=i!=pf.is_macro(self.c.cfg,self.app) or self.d['follow']!=self.c.cfg['follow']
        scope=(self.app[:16] or '未识别') if self.d['follow'] else '全局'
        self.active.place_configure(x=165,width=390)
        self.active.configure(text=scope+'  ·  '+('宏模式' if i else '数字模式')+('   /   待保存' if changed else ''),fg='#ffca83' if changed else MINT)
        if self.d['follow']:
            msg='仅修改 '+scope+' 的输入模式。其他程序可在「应用规则」中设置。'
        else:msg='手动模式。右上模式对所有应用生效。'
        self.feedback.configure(text=msg+'  保存后生效。',fg=SUB)
    def rules(self,w):
        draft=self.d['rules']
        follow=tk.BooleanVar(w,self.d['follow'])
        switch(w,follow,690,13,lambda:self.d.update(follow=follow.get()))
        tk.Label(w,text='跟随前台应用切换模式',bg=BG,fg=TEXT,font=(FONT,-16,'bold')).place(x=20,y=12)
        tk.Label(w,text='按程序名匹配，未配置的应用默认使用数字模式。',bg=BG,fg=SUB,font=(FONT,-13)).place(x=20,y=45)
        table=ttk.Treeview(w,columns=('app','mode','layer'),show='headings',selectmode='browse')
        for col,title,width in zip(table['columns'],('程序','模式','默认圆盘'),(316,178,190)):
            table.heading(col,text='  '+title,anchor='w')
            table.column(col,width=width,anchor='w')
        table.place(x=20,y=88,width=690,height=233)
        scroll=ttk.Scrollbar(w,command=table.yview)
        scroll.place(x=710,y=88,height=233)
        table.config(yscrollcommand=scroll.set)
        name=tk.StringVar(w,self.app)
        tk.Entry(w,textvariable=name,bg=PANEL,fg=TEXT,insertbackground=MINT,relief='flat',font=(FONT,-14)).place(x=20,y=342,width=236,height=33)
        mode=ttk.Combobox(w,values=('数字模式','宏模式'),state='readonly')
        mode.place(x=359,y=342,width=159,height=33)
        layer=ttk.Combobox(w,values=pf.names(self.d),state='readonly')
        layer.place(x=531,y=342,width=196,height=33)
        msg=tk.Label(w,bg=BG,fg=SUB,font=(FONT,-13),text='选中已有规则可修改。也可输入程序名或浏览本机应用。')
        msg.place(x=18,y=450)
        def pick(app):
            name.set(app+'.exe' if app else '')
            flag,idx=draft.get(app,[False,pf.APPS.get(app,5)])
            mode.current(int(flag))
            layer.current(idx)
        def refresh(app):
            table.delete(*table.get_children())
            for key,(flag,idx) in sorted(draft.items()):
                row=table.insert('','end',values=(key+'.exe','宏模式' if flag else '数字模式',pf.names(self.d)[idx]))
                if key==app:table.selection_set(row);table.see(row)
            pick(app)
        def selected(e):
            if table.selection():pick(pf.app_id(table.item(table.selection()[0],'values')[0]))
        table.bind('<<TreeviewSelect>>',selected)
        def browse():
            path=filedialog.askopenfilename(parent=w,filetypes=[('Windows 程序','*.exe')])
            if path:pick(pf.app_id(pf.Path(path).name))
        def change(remove=False):
            try:app=pf.app_id(name.get())
            except ValueError as exc:msg.configure(text=str(exc));return
            if remove:draft.pop(app,None)
            else:draft[app]=[bool(mode.current()),layer.current()]
            refresh('' if remove else app)
            msg.configure(text='规则已加入草稿，点击「保存并应用」生效。',fg=MINT)
        def button(x,y,width,title,cmd,primary=False):
            Pill(w,title,width,cmd,primary).place(x=x,y=y,width=width,height=34)
        button(268,342,80,'浏览',browse)
        button(588,396,139,'添加或更新',change,True)
        button(451,396,122,'删除规则',lambda:change(True))
        refresh(self.app)
    def row(self):
        return self.d[self.tab][self.layer]
    def collect(self):
        self.row()[self.key]=[self.name.get().strip() or '未分配',self.keys.get().strip()]
    def select(self,key=None,layer=None,tab=None):
        self.collect()
        if layer is not None:self.layer=layer
        if tab:self.tab=tab
        if key:self.key=key
        if self.key not in self.row():self.key='7'
        self.fill()
    def physical(self,key):
        if self.w.grab_current() or self.other:return
        self.page(0)
        self.select(key)
        self.feedback.configure(text=f'收到 KINE 实体键 {key}，当前仅选择键位，不发送动作。',fg=MINT)
    def fill(self):
        direct=self.tab=='direct'
        for t,b in self.tabs.items():b.configure(bg='#303943' if t==self.tab else '#26272d',fg=MINT if t==self.tab else SUB)
        self.heading.configure(text=f'{pf.names(self.d)[self.layer]}   ·   键 {self.key}',fg=TEXT)
        if direct and not self.row()[self.key][1].startswith('OP:'):self.timeline.place(x=676,y=277,width=100,height=34)
        else:self.timeline.place_forget()
        self.prompt.configure(text='快捷键序列' if direct else '快捷键')
        self.help.configure(text='示例   Ctrl+A > Ctrl+C\n最多 6 步，默认间隔 180 毫秒。切换窗口会停止后续动作。' if direct else '示例   Ctrl+Shift+P\n圆盘每个键支持一组快捷键。')
        name,keys=self.row()[self.key]
        if keys.startswith('OP:'):
            self.prompt.configure(text='动作库绑定')
            self.help.configure(text='在「动作库」中更改分配。也可清空此键，重新设置快捷键。')
            if keys.startswith('OP:L'):
                tap=self.d.get('layer_taps',{}).get(pf.names(self.d)[self.layer]+'|'+self.key)
                self.help.configure(text='单击 '+(tap[0] if tap else '无动作')+'，按住临时切层。双击锁定，再单击解锁。可在「动作库」解除组合键。')
        self.keys.set(keys)
        self.name.set(name)
    def edit_steps(self):
        from pad_tools import timeline
        timeline(self.w,self.keys)
    def icon_menu(self):
        import pad_icons
        def change(remove=False):
            row=self.d['icons'].setdefault(pf.names(self.d)[self.layer],{})
            if remove:row.pop(self.key,None)
            else:
                path=filedialog.askopenfilename(parent=self.w,filetypes=[('图标','*.png *.jpg *.jpeg *.ico *.webp')])
                if not path:return
                try:row[self.key]=pad_icons.encode(path)
                except (OSError,ValueError) as e:messagebox.showerror('图标',str(e),parent=self.w);return
            self.paint()
        menu=tk.Menu(self.w,tearoff=False)
        menu.add_command(label='选择本地图标',command=change)
        menu.add_command(label='移除图标',command=lambda:change(True))
        menu.tk_popup(*self.w.winfo_pointerxy())
    def paint(self):
        from PIL import ImageTk
        from pad_icons import thumb
        self.images=[]
        c=self.kb
        c.delete('all')
        accent=MINT
        c.unbind('<Button-1>')
        if self.tab=='layers':
            import pad_wheel as wheel
            from PIL import Image
            draft=deepcopy(self.d)
            draft.update(compact=True)
            draft['theme'].update(scale=100,count=8)
            draft['layers'][self.layer][self.key]=[self.name.get(),self.keys.get()]
            im=wheel.paint(draft,self.layer,self.key,self.app,rotated=self.key in pf.RING)
            photo=ImageTk.PhotoImage(im.resize((348,348),Image.Resampling.LANCZOS))
            self.images.append(photo)
            c.create_image(202,175,image=photo)
            for j,k in enumerate('0/*'):
                x=4+134*j
                tile=ImageTk.PhotoImage(surface(125,35,'#275150' if k==self.key else PANEL))
                self.images.append(tile)
                c.create_image(x,361,image=tile,anchor='nw')
                c.create_text(x+62,378,text=k+'   '+draft['layers'][self.layer][k][0][:6],fill=TEXT,font=(FONT,-13))
            def choose(e):
                if 361<=e.y<=396 and 4<=e.x<406:
                    j,dx=divmod(e.x-4,134)
                    if dx<125:self.select('0/*'[j])
                else:
                    kind,key=wheel.hit(wheel.CX+(e.x-202)*404/348,wheel.CY+(e.y-175)*404/348)
                    if kind=='slot':self.select(key)
            c.bind('<Button-1>',choose)
            return
        from tkinter.font import Font
        fit=Font(font=(FONT,-13))
        for k,col,row,width,height in GRID:
            x,y=col*100+4,row*79+4
            r,b=x+width*100-7,y+height*79-7
            can=k in self.row()
            chosen=k==self.key
            tag='key'+k
            tile=ImageTk.PhotoImage(surface(r-x,b-y,'#224458' if chosen else '#2e3036' if can else '#212227',9))
            self.images.append(tile)
            c.create_image(x,y,image=tile,anchor='nw',tags=tag)
            if chosen:c.create_oval(r-17,y+12,r-10,y+19,fill=accent,outline='',tags=tag)
            c.create_text(x+11,y+8,text=k,anchor='nw',font=(FONT,-18,'bold'),fill=accent if chosen else TEXT if can else SUB,tags=tag)
            title=self.name.get() if chosen else self.row()[k][0] if can else {'+':'下一项','-':'上一项','Enter':'确认','.':'换层'}.get(k,'')
            if not can and self.tab=='direct':title=''
            if fit.measure(title)>r-x-17:
                while title and fit.measure(title+'…')>r-x-17:title=title[:-1]
                title+='…'
            c.create_text(x+10,b-9,text=title,anchor='sw',fill=accent if chosen else SUB,font=(FONT,-13),tags=tag)
            icon=thumb(self.d['icons'].get(pf.names(self.d)[self.layer],{}).get(k),23)
            if can and icon:
                self.images.append(ImageTk.PhotoImage(icon))
                c.create_image(r-18,y+19,image=self.images[-1],tags=tag)
            if can:
                c.tag_bind(tag,'<Button-1>',lambda e,k=k:self.select(k))
                c.tag_bind(tag,'<Enter>',lambda e:c.configure(cursor='hand2'))
                c.tag_bind(tag,'<Leave>',lambda e:c.configure(cursor=''))
    def clear(self):
        self.name.set('未分配')
        self.keys.set('')
    def reset(self):
        self.row()[self.key]=pf.original(self.d,self.layer)[self.key]
        self.fill()
    def save(self):
        if getattr(self.c,"via_busy",False):return
        self.collect()
        self.d.update(auto=self.auto.get(),single=self.single.get())
        if not self.d['follow']:self.d['layer']=self.layer
        try:self.c.cfg=pf.save(self.d)
        except (ValueError,OSError) as exc:
            if getattr(self,"hint",None):self.hint.configure(text=str(exc),fg='#ff967c')
            self.feedback.configure(text=str(exc),fg='#ff967c')
            return
        self.c.apply_inputs()
        self.c.router.mode_key=self.c.cfg.get('mode_key','Pause')
        self.c.router.wheel_rules=self.c.cfg['wheels']
        self.c.router.single=self.single.get()
        self.c.selected.clear()
        self.c.layer=self.layer
        self.c.refresh_mode()
        self.close()
        self.c.notice('已保存 · '+('宏模式，1–9 直接执行动作' if pf.is_macro(self.c.cfg,self.app) else '数字模式，1–9 输入数字'))
    def close(self,*args):
        if getattr(self.c,"via_busy",False):return
        self.w.destroy()
        self.c.editor=None
        self.c.panel=None
    def page(self,n):
        if getattr(self.c,"via_busy",False):return
        self.collect()
        if self.other:self.other.destroy();self.other=None
        self.hint=None
        self.sel.configure(values=pf.names(self.d))
        self.sel.current(self.layer)
        from PIL import ImageTk
        for i,(row,glyph,title) in enumerate(self.nav):
            row.delete('active')
            if n==i:
                row.lens=ImageTk.PhotoImage(surface(166,43,'#303943',8))
                row.create_image(0,0,image=row.lens,anchor='nw',tags='active')
                row.tag_lower('active')
            row.itemconfigure(glyph,fill=MINT if i==n else SUB)
            row.itemconfigure(title,fill=MINT if i==n else TEXT)
        if n==0:
            self.display_mode()
            self.fill()
            return
        f=self.other=tk.Frame(self.main,bg=BG)
        f.place(x=0,y=0,width=804,height=575)
        def text(x,y,t,size=14,fg=SUB,b=False):
            widget=tk.Label(f,text=t,font=(FONT,-size,'bold' if b else 'normal'),fg=fg,bg=BG,anchor='w')
            widget.place(x=x,y=y)
            return widget
        def button(x,y,width,t,cmd,primary=False):
            Pill(f,t,width,cmd,primary,35).place(x=x,y=y,width=width,height=35)
        text(26,18,['','我的圆盘','应用规则','插件商店','偏好设置','滚轮设置','VIA 设备','关于与更新','动作库'][n],24,TEXT,True)
        if n==4:
            from pad_settings import mouse_options
            button(147,16,110,'鼠标侧键',lambda:mouse_options(self,f))
        if n==8:
            from pad_library import library
            library(self,f)
            return
        if n==7:
            from pad_updates import about
            about(self,f)
            return
        if n==6:
            import pad_via
            pad_via.editor(f,self.d,self.layer,self.c)
            return
        if n==2:
            w=tk.Frame(f,bg=BG)
            w.place(x=8,y=62,width=760,height=507)
            self.rules(w)
            return
        if n==5:
            from pad_tools import encoder
            encoder(f,self.d,self.app)
            return
        self.hint=text(26,532,'设置会先保存在草稿中，点击右下角「保存并应用」生效。')
        def warn(e):self.hint.config(text=str(e),fg='#ff9b88')
        if n==1:
            text(26,68,'选择程序，配置它能使用的圆盘。第一项来自应用规则，其余按列表顺序切换。')
            apps=sorted(set(self.d['rules'])|set(self.d['extras'])|{self.app or 'chatgpt'})
            exe=ttk.Combobox(f,values=apps,font=(FONT,-15))
            exe.place(x=28,y=112,width=282,height=36)
            exe.set(getattr(self,'ring_app',None) or self.app or 'chatgpt')
            def load():
                try:self.ring_app=pf.app_id(exe.get())
                except ValueError as e:warn(e);return
                self.page(1)
            button(322,112,82,'载入',load)
            exe.bind('<<ComboboxSelected>>',lambda e:load())
            app=exe.get()
            ids=pf.rings(self.d,app)
            text(26,172,app+'    /    '+str(len(ids))+' 个圆盘',16,MINT,True)
            def edit(i):
                self.page(0);self.select(layer=i,tab='layers');self.sel.current(i)
            def move(j,step):
                ordered=ids[1:]
                a,b=j-1,j-1+step
                ordered[a],ordered[b]=ordered[b],ordered[a]
                self.d['extras'][app]=ordered
                self.page(1)
            def rename(i):
                name=simpledialog.askstring('重命名','圆盘名称',initialvalue=pf.names(self.d)[i],parent=self.w)
                if not name:return
                name=name.strip()
                if not name or len(name)>14 or name in pf.names(self.d) or any(name==r['title'] for pack in pf.catalog() for r in pack['profiles']):
                    warn('请使用不重复的 1–14 字名称');return
                self.d['icons'][name]=self.d['icons'].pop(pf.names(self.d)[i],{})
                self.d['titles'][i-6]=name
                self.page(1)
            def detach(i):
                self.d['extras'][app]=[j for j in ids[1:] if j!=i]
                self.page(1)
            def create(source=None):
                title=simpledialog.askstring('添加圆盘','新圆盘名称',parent=self.w)
                if not title:return
                try:i=pf.add_ring(self.d,app,title,source)
                except ValueError as e:warn(e);return
                edit(i)
            button(626,112,144,'＋ 新建圆盘',create,True)
            pick=ttk.Combobox(f,values=pf.names(self.d),state='readonly',font=(FONT,-14))
            pick.place(x=428,y=172,width=208,height=32);pick.current(1)
            def attach():
                if len(ids)>=6 or pick.current() in ids:warn('每个程序最多六个圆盘，不能重复关联。');return
                self.d['extras'][app]=ids[1:]+[pick.current()]
                self.page(1)
            button(646,171,124,'关联已有盘',attach)
            for j,i in enumerate(ids):
                y=221+j*49
                tk.Frame(f,bg='#2b3035').place(x=27,y=y-2,width=744,height=1)
                text(30,y+5,f'{j+1:02}',14,MINT,True)
                text(86,y+5,pf.names(self.d)[i],15,TEXT,True)
                if i>=6 and not any(pf.names(self.d)[i]==r['title'] for pack in self.d['packs'] for r in pack['profiles']):
                    button(274,y+3,70,'改名',lambda i=i:rename(i))
                if j>1:button(352,y+3,40,'↑',lambda j=j:move(j,-1))
                if 0<j<len(ids)-1:button(400,y+3,40,'↓',lambda j=j:move(j,1))
                button(448,y+3,90,'编辑',lambda i=i:edit(i))
                button(548,y+3,90,'复制',lambda i=i:create(i))
                if j:button(648,y+3,120,'取消关联',lambda i=i:detach(i))
                else:text(671,y+7,'默认圆盘')
        elif n==3:
            import json
            text(26,69,'快捷键预设',16,TEXT,True)
            button(614,18,159,'GitHub 在线商店',lambda:online(self),True)
            def update(pack,remove):
                if remove and not messagebox.askyesno('卸载配置包','将删除包内圆盘、修改和对应规则。继续？',parent=self.w):return
                draft=deepcopy(self.d)
                try:(pf.remove_pack if remove else pf.install)(draft,pack)
                except ValueError as e:warn(e);return
                self.d=draft
                self.layer=0
                self.fill()
                self.page(3)
            def download(pack):
                path=filedialog.asksaveasfilename(parent=self.w,initialfile='kine-'+pack['id']+'.json',defaultextension='.json')
                if path:
                    try:pf.Path(path).write_text(json.dumps(pack,ensure_ascii=False,indent=2),encoding='utf8')
                    except OSError as e:warn(e)
            def import_pack():
                path=filedialog.askopenfilename(parent=self.w,filetypes=[('KINE 配置包','*.json')])
                if not path:return
                try:
                    if pf.Path(path).stat().st_size>100000:raise ValueError('文件过大')
                    update(json.loads(pf.Path(path).read_text(encoding='utf-8-sig')),False)
                except (OSError,ValueError) as e:warn(e)
            from pad_store import online
            from pad_glass import label
            for j,pack in enumerate(pf.catalog()):
                panel=card(f,26,112+j*158,750,143)
                active=any(p['id']==pack['id'] for p in self.d['packs'])
                tone=pack['color']
                badge=tk.Canvas(panel,bg=CARD,width=66,height=66,highlightthickness=0)
                badge.place(x=14,y=17)
                badge.lens=ImageTk.PhotoImage(surface(64,64,'#483136' if j==0 else '#253c55',16))
                badge.create_image(1,1,anchor='nw',image=badge.lens)
                badge.create_text(33,33,text=chr(0xe790 if j==0 else 0xe8a5),fill=tone,font=('Segoe Fluent Icons',-30))
                label(panel,95,12,pack['name'],19,TEXT,True)
                label(panel,95,50,'  ·  '.join(x['title'] for x in pack['profiles']),13)
                label(panel,95,88,'v'+str(pack['version'])+'     /     6 个应用     /     '+('已加入配置' if active else '可安装'),12,tone)
                Pill(panel,'卸载' if active else '安装',98,lambda p=pack,a=active:update(p,a),not active).place(x=621,y=22,width=98,height=34)
                Pill(panel,'导出',98,lambda p=pack:download(p)).place(x=621,y=68,width=98,height=34)
            button(26,447,144,'导入本地包',import_pack)
            text(182,453,'仅导入与内置预设一致的配置。在线商店提供版本更新。',13)
        else:
            from pad_settings import appearance
            appearance(self,f)
