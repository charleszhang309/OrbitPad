"""Template browser with a session-only remote catalog."""
import copy
import pad_gallery as gallery
import studio_schema as model
from studio_ui import *
from studio_apps import wheel_preview


class Gallery(Form):
    def __init__(self,w):
        super().__init__(w,'模板商店',940)
        self.closed=False
        self.w=w
        self.detached=False
        self.local=gallery.bundled()
        self.installed=gallery.installed(w.cfg,w.app)
        self.ids=model.app_wheels(w.cfg,w.app)
        self.query=find_field('搜索模板')
        self.filter=Combo(['全部','已安装','可更新',*gallery.GROUPS,*gallery.SOURCES.values()])
        metrics=self.filter.fontMetrics()
        self.filter.setMinimumWidth(max(metrics.horizontalAdvance(self.filter.itemText(i))
                                       for i in range(self.filter.count()))+68)
        self.refresh=btn('刷新 GitHub 目录',self.load_online,'refresh')
        self.refresh.setEnabled(not w.net_busy)
        self.listing=QListWidget()
        self.listing.setMinimumHeight(320)
        self.listing.setFixedWidth(207)
        self.preview=col(gap=8)
        self.info=muted('仅在刷新时联网，模板不会自动安装。')
        self.remove=btn('移除模板',self.detach,'trash','ghost')
        self.footer.layout().insertWidget(0,self.remove)
        add(self.body,add(row(),self.filter,(self.query,1),self.refresh),
            add(row(gap=14),self.listing,(self.preview,1)),self.info)
        self.filter.currentIndexChanged.connect(self.fill)
        self.query.textChanged.connect(self.fill)
        self.listing.currentRowChanged.connect(self.render)
        self.fill()
        self.busy_timer=QTimer(self)
        self.busy_timer.timeout.connect(lambda:self.refresh.setEnabled(not w.net_busy))
        self.busy_timer.start(300)
        self.finished.connect(self.finish)

    def finish(self,*_):
        self.closed=True
        self.busy_timer.stop()

    def load_online(self):
        if self.w.net_busy:return
        self.refresh.setEnabled(False)
        self.info.setText(tr('正在获取目录…'))
        def fetch():
            try:return gallery.online()
            except Exception as error:return error
        def done(items):
            if isinstance(items,list) and items:self.w.gallery_remote=items
            if self.closed or not self.isVisible():return
            self.refresh.setEnabled(True)
            if isinstance(items,Exception):
                from urllib.error import HTTPError,URLError
                import ssl
                cause=items.reason if isinstance(items,URLError) else items
                if isinstance(items,HTTPError):reason='HTTP '+str(items.code)
                elif isinstance(cause,FileNotFoundError):reason='HTTPS 运行文件缺失，请重新安装完整版本。'
                elif isinstance(cause,ssl.SSLError):reason='HTTPS 证书或连接校验失败。'
                elif isinstance(cause,TimeoutError):reason='连接超时，请稍后重试。'
                elif isinstance(cause,ValueError):reason='目录或模板文件校验失败。'
                else:reason='无法读取模板目录，请检查网络。'
                self.info.setText(tr('刷新失败，仍可使用原有模板。')+'  '+tr(reason))
                return
            self.info.setText(tr('已刷新 GitHub 目录')+'  ·  '+str(len(items)))
            # Preserve filters and selection, including typing during a fetch.
            self.fill()
        self.w.background(fetch,done)

    def fill(self,*_):
        category=self.filter.currentData()
        query=self.query.text().strip().casefold()
        items=self.local+self.w.gallery_remote
        previous=self.listing.currentRow()
        selected=gallery.identity(self.rows[previous][0]) if previous>=0 else None
        self.rows=[]
        self.listing.blockSignals(True)
        self.listing.clear()
        if category in ('已安装','可更新'):
            pairs=[(gallery.update_for(old,items) or old,old) for old in self.installed]
        else:
            pairs=[(r,next((x for x in self.installed if gallery.identity(x)==gallery.identity(r)),None))
                   for r in items if category in ('全部',r['group'])]
        for entry,old in pairs:
            update=old and entry['version']>old['version']
            if category=='可更新' and not update:continue
            name=entry['name']
            current=model.title(self.w.cfg,old['index']) if old else name
            group=entry['group']
            if query not in ' '.join((name,tr(name),current,tr(current),group,tr(group))).casefold():continue
            self.rows.append((entry,old))
            label=tr(current if old else name)
            state='可更新' if update else '已安装' if old else group
            item=QListWidgetItem(label+'\n'+tr(state)+'  ·  v'+str(entry['version']))
            item.setSizeHint(QSize(175,52))
            item.setToolTip(label)
            self.listing.addItem(item)
        self.listing.blockSignals(False)
        if self.rows:
            target=next((i for i,(entry,_) in enumerate(self.rows)
                         if gallery.identity(entry)==selected),0)
            self.listing.setCurrentRow(target)
        else:self.render(-1)

    def render(self,row_index):
        clear(self.preview.layout())
        self.remove.hide()
        self.ok.setEnabled(False)
        self.ok.setText(tr('安装到草稿'))
        self.error.hide()
        if row_index<0:
            add(self.preview,1,muted('没有匹配项。可尝试刷新 GitHub 目录。'),1)
            return
        entry,old=self.rows[row_index]
        w=self.w
        update=old and entry['version']>old['version']
        if old:
            self.remove.show()
            self.remove.setEnabled(len(self.ids)>1)
        if old and not update:
            draft,index=copy.deepcopy(w.cfg),old['index']
            self.ok.setText(tr('打开'))
        else:
            try:
                if not old and len(self.ids)>=6:
                    sample=copy.deepcopy(w.cfg)
                    model.set_wheels(sample,w.app,self.ids[:1])
                    draft,index=gallery.install(sample,w.app,entry)
                    wheel_preview(w,self.preview,draft,index)
                    add(self.preview,muted('当前应用已关联六个圆盘，请先取消不需要的关联'))
                    return
                draft,index=gallery.install(w.cfg,w.app,entry,old['index'] if old else None)
            except ValueError as e:
                add(self.preview,1,muted(str(e)),1)
                return
            if update:
                self.ok.setText(tr('更新到草稿'))
                add(self.preview,muted('仅替换本应用的关联。旧版和修改保留在全部圆盘中。'))
        self.preview_cfg,self.result_index=draft,index
        self.ok.setText(self.ok.text()+'  ·  '+tr(entry['name']).replace('&','&&'))
        self.ok.setEnabled(True)
        wheel_preview(w,self.preview,draft,index)

    def detach(self):
        selected=self.listing.currentRow()
        if selected<0 or len(self.ids)<2:return
        old=self.rows[selected][1]
        if not old or not confirm(self,'移除模板','仅取消与当前应用的关联。圆盘和修改会保留在全部圆盘中。'):return
        ids=[i for i in self.ids if i!=old['index']]
        self.detached=True
        self.preview_cfg=copy.deepcopy(self.w.cfg)
        model.set_wheels(self.preview_cfg,self.w.app,ids)
        self.result_index=ids[0]
        self.accept()
