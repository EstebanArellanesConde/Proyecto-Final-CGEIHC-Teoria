"""Synchronized software-rendered viewports. All Tk access stays on the UI thread."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from threading import Thread, Event
from queue import Queue, Empty
from time import perf_counter
from PIL import Image, ImageTk
from viewer.renderer import Renderer, MODES
from viewer.mesh import load_obj
from viewer.animation import FPS, FRAME_COUNT, pose
from viewer.export import gif_delays
from viewer.comparison import render_comparison, comparison_image, difference, heatmap

DEFAULT = Path(__file__).resolve().parents[1] / 'assets' / 'bottle.obj'
BG, PANEL, SURFACE, LINE = '#171717', '#242424', '#2d2d2d', '#464646'
FG, MUTED, ACCENT = '#f7f5f0', '#c4c4c4', '#ffb600'
VIEW = '#121924'  # matches software framebuffer
DESCRIPTIONS = {'Wireframe': 'Malla / aristas', 'Lambert': 'Difusa por cara',
                'Gouraud': 'Color por vértice', 'Phong': 'Normales por píxel',
                'Blinn-Phong': 'Vector medio', 'Delta': 'Phong vs. Blinn-Phong · ×12'}


class Viewer:
    def __init__(self, root, path=DEFAULT, mode='Phong', backend='reference', width=360, height=360):
        self.root = root
        root.title('Render Studio — Shading workspace')
        root.geometry('1280x820'); root.minsize(960, 660); root.configure(bg=BG)
        self.width, self.height, self.path = width, height, Path(path)
        self.renderer = Renderer(load_obj(path), width, height, backend)
        self.mode = tk.StringVar(value=mode); self.backend = tk.StringVar(value=backend)
        self.status = tk.StringVar(value='Preparando espacio de trabajo…')
        self.info = tk.StringVar(); self.pose_text = tk.StringVar(); self.timeline_text = tk.StringVar()
        self.frame_var = tk.DoubleVar(value=0)
        self.frame_index = 0; self.orbit = (12., 24., 0.); self.zoom = 1.
        self.workspace = 'Compare'; self.drag_origin = None
        self.current = None; self.results = None; self.frames = None
        self.playing = self.pending = self.exporting = self.closed = False
        self.token = 0; self.cancel = Event(); self.queue = Queue(); self.requests = Queue()
        self.live_busy = self.live_dirty = False
        self.programmatic = False; self.started = 0.; self.resize_after = None
        self.cells = {}; self.photos = {}; self.metrics = {}; self.images = {}
        self._style(); self._layout(); self._metadata()
        Thread(target=self._worker, daemon=True).start()
        self.request_preview(); root.after(12, self.poll)
        root.protocol('WM_DELETE_WINDOW', self.close)
        for key, callback in [('<Control-o>', self.open_file), ('<Control-s>', self.save_png),
                              ('<Control-d>', self.compare), ('<F5>', self.toggle_play),
                              ('<Escape>', self.stop), ('<Home>', self.reset_orbit)]:
            root.bind(key, lambda e, f=callback: f())

    def _style(self):
        s = ttk.Style(self.root); s.theme_use('clam')
        s.configure('.', background=PANEL, foreground=FG, font=('TkDefaultFont', 10))
        s.configure('TFrame', background=PANEL); s.configure('TLabel', background=PANEL, foreground=FG)
        s.configure('Muted.TLabel', foreground=MUTED)
        s.configure('Heading.TLabel', font=('TkDefaultFont', 11, 'bold'))
        s.configure('TButton', padding=(12, 7), background=SURFACE, foreground=FG, bordercolor=LINE, focuscolor=ACCENT, relief='flat')
        s.map('TButton', background=[('active', LINE), ('disabled', PANEL)], foreground=[('disabled', MUTED)])
        s.configure('Compact.TButton', padding=(5,5))
        s.configure('Accent.TButton', background=ACCENT, foreground='#171717')
        s.map('Accent.TButton', background=[('active', '#eb8c00'), ('disabled', PANEL)], foreground=[('disabled', MUTED)])
        s.configure('TCombobox', fieldbackground=SURFACE, background=SURFACE, foreground=FG, arrowcolor=FG)
        s.map('TCombobox', fieldbackground=[('readonly', SURFACE)], foreground=[('readonly', FG)])
        self.root.option_add('*TCombobox*Listbox.background', SURFACE); self.root.option_add('*TCombobox*Listbox.foreground', FG)
        s.configure('Horizontal.TProgressbar', background=ACCENT, troughcolor=BG, bordercolor=BG)
        s.configure('Horizontal.TScale', background=PANEL, troughcolor=LINE)
        s.configure('TSeparator', background=LINE)

    def _layout(self):
        header = tk.Frame(self.root, bg=BG, padx=20, pady=12); header.pack(fill='x')
        mark = tk.Canvas(header, width=34, height=34, bg=BG, highlightthickness=0)
        mark.create_polygon(3,21,17,5,31,21,17,29,fill='',outline=ACCENT,width=2)
        mark.create_line(17,5,17,29,fill='#eb8c00',width=2); mark.pack(side='left',padx=(0,10))
        tk.Label(header,text='Render Studio',bg=BG,fg=FG,font=('TkDefaultFont',19,'bold')).pack(side='left')
        tk.Label(header,text=' /  Workspace',bg=BG,fg=MUTED,font=('TkDefaultFont',11)).pack(side='left')
        ttk.Button(header,text='Exportar GIF',command=self.save_gif).pack(side='right',padx=(6,0))
        ttk.Button(header,text='Guardar PNG',command=self.save_png).pack(side='right',padx=6)
        ttk.Button(header,text='+ Abrir OBJ',style='Accent.TButton',command=self.open_file).pack(side='right',padx=6)
        toolbar = tk.Frame(self.root,bg=BG,padx=20,pady=4); toolbar.pack(fill='x')
        self.compare_button = ttk.Button(toolbar,text='Compare',command=self.compare); self.compare_button.pack(side='left',padx=(0,4))
        self.inspect_button = ttk.Button(toolbar,text='Inspect',command=self.inspect); self.inspect_button.pack(side='left')
        tk.Label(toolbar,text='Arrastra para girar · Shift + arrastra: eje Z · Rueda: zoom',bg=BG,fg=MUTED).pack(side='left',padx=16)
        ttk.Button(toolbar,text='Restablecer',command=self.reset_orbit).pack(side='right')
        body = tk.Frame(self.root,bg=BG,padx=20,pady=10); body.pack(fill='both',expand=True)
        sidebar = ttk.Frame(body,padding=14,width=222); sidebar.pack(side='right',fill='y',padx=(12,0)); sidebar.pack_propagate(False)
        ttk.Label(sidebar,text='Escena',style='Heading.TLabel').pack(anchor='w')
        ttk.Label(sidebar,textvariable=self.info,wraplength=190,justify='left').pack(anchor='w',pady=(10,8))
        models=ttk.Frame(sidebar); models.pack(fill='x')
        ttk.Button(models,text='Botella',command=lambda:self.set_model(DEFAULT)).pack(side='left',fill='x',expand=True,padx=(0,3))
        ttk.Button(models,text='Cubo',command=lambda:self.set_model(DEFAULT.with_name('cube.obj'))).pack(side='left',fill='x',expand=True)
        ttk.Separator(sidebar).pack(fill='x',pady=9)
        ttk.Label(sidebar,text='Orientación',style='Heading.TLabel').pack(anchor='w')
        ttk.Label(sidebar,textvariable=self.pose_text,justify='left',style='Muted.TLabel').pack(anchor='w',pady=8)
        row=ttk.Frame(sidebar);row.pack(fill='x')
        for title, angles in [('Frente',(0,0,0)),('Lado',(0,90,0)),('Arriba',(90,0,0))]:
            ttk.Button(row,text=title,width=5,style='Compact.TButton',command=lambda a=angles:self.set_orientation(a)).pack(side='left',fill='x',expand=True)
        ttk.Separator(sidebar).pack(fill='x',pady=9)
        ttk.Label(sidebar,text='Motor',style='Heading.TLabel').pack(anchor='w')
        combo=ttk.Combobox(sidebar,textvariable=self.backend,values=('auto','reference','native','cuda'),state='readonly');combo.pack(fill='x',pady=(8,5));combo.bind('<<ComboboxSelected>>',lambda e:self.change_backend())
        self.backend_label=ttk.Label(sidebar,style='Muted.TLabel',wraplength=190);self.backend_label.pack(anchor='w')
        ttk.Separator(sidebar).pack(fill='x',pady=9)
        ttk.Label(sidebar,text='Animación / GIF',style='Heading.TLabel').pack(anchor='w')
        selector=ttk.Combobox(sidebar,textvariable=self.mode,values=MODES,state='readonly');selector.pack(fill='x',pady=(8,4));selector.bind('<<ComboboxSelected>>',lambda e:self.invalidate())
        ttk.Label(sidebar,text='5 s · 24 FPS · 120 cuadros\nReproducción en Inspect',style='Muted.TLabel',justify='left').pack(anchor='w',pady=4)
        self.progress=ttk.Progressbar(sidebar,maximum=FRAME_COUNT);self.progress.pack(fill='x',pady=5)
        ttk.Label(sidebar,text='Software renderer\nPython / C++ opcional',style='Muted.TLabel',justify='left').pack(side='bottom',anchor='w')
        self.stage=tk.Frame(body,bg=BG);self.stage.pack(side='left',fill='both',expand=True)
        self.grid=tk.Frame(self.stage,bg=BG);self.focus=tk.Frame(self.stage,bg=BG)
        for i in range(3): self.grid.columnconfigure(i,weight=1,uniform='column')
        for i in range(2): self.grid.rowconfigure(i,weight=1,uniform='row')
        for i,name in enumerate((*MODES,'Delta')):
            cell=self._cell(self.grid,name);cell.grid(row=i//3,column=i%3,sticky='nsew',padx=3,pady=3)
        cell=self._cell(self.focus,'Inspect');cell.pack(fill='both',expand=True)
        bottom=ttk.Frame(self.root,padding=(20,8));bottom.pack(fill='x')
        self.play_button=ttk.Button(bottom,text='Reproducir animación',style='Accent.TButton',command=self.toggle_play);self.play_button.pack(side='left')
        ttk.Button(bottom,text='Detener',command=self.stop).pack(side='left',padx=6)
        self.slider=ttk.Scale(bottom,from_=0,to=FRAME_COUNT-1,variable=self.frame_var,command=self.seek);self.slider.pack(side='left',fill='x',expand=True,padx=12)
        ttk.Label(bottom,textvariable=self.timeline_text,style='Muted.TLabel').pack(side='right')
        status=tk.Frame(self.root,bg=BG,padx=20,pady=6);status.pack(fill='x')
        tk.Label(status,textvariable=self.status,bg=BG,fg=MUTED,anchor='w').pack(side='left',fill='x',expand=True)
        tk.Label(status,text='CGEIHC  /  0.5',bg=BG,fg=ACCENT).pack(side='right')
        self._show_workspace();self._set_index(0)

    def _cell(self,parent,name):
        cell=tk.Frame(parent,bg=PANEL,highlightbackground=LINE,highlightthickness=1)
        bar=ttk.Frame(cell,padding=(10,5));bar.pack(fill='x')
        title=ttk.Label(bar,text=name if name!='Delta' else 'Difference',style='Heading.TLabel');title.pack(side='left')
        metric=ttk.Label(bar,text='—',style='Muted.TLabel');metric.pack(side='right');self.metrics[name]=metric
        area=tk.Frame(cell,bg=VIEW);area.pack(fill='both',expand=True)
        label=tk.Label(area,bg=VIEW,bd=0,cursor='hand2');label.place(relx=.5,rely=.5,anchor='center')
        ttk.Label(cell,text=DESCRIPTIONS.get(name,'Vista individual'),style='Muted.TLabel',padding=(10,5)).pack(fill='x')
        for w in (area,label):
            w.bind('<ButtonPress-1>',self._drag_start);w.bind('<B1-Motion>',self._drag_move);w.bind('<ButtonRelease-1>',self._drag_end)
            w.bind('<MouseWheel>',self._wheel);w.bind('<Button-4>',lambda e:self._zoom_by(1.1));w.bind('<Button-5>',lambda e:self._zoom_by(1/1.1))
            if name in MODES: w.bind('<Double-Button-1>',lambda e,m=name:self.inspect(m))
        area.bind('<Configure>',self._resize)
        self.cells[name]=(area,label)
        return cell

    def _show_workspace(self):
        self.grid.pack_forget();self.focus.pack_forget()
        (self.grid if self.workspace=='Compare' else self.focus).pack(fill='both',expand=True)
        self.compare_button.configure(style='Accent.TButton' if self.workspace=='Compare' else 'TButton')
        self.inspect_button.configure(style='Accent.TButton' if self.workspace=='Inspect' else 'TButton')

    def _metadata(self):
        mesh=self.renderer.mesh
        self.info.set(f'{self.path.name}\n{len(mesh.vertices):,} vértices · {len(mesh.faces):,} triángulos')
        self.backend_label.configure(text=f'Activo: {self.renderer.backend}\n{self.width} × {self.height} px')
        self._pose_info()

    def _pose_info(self):
        a=self._angles(self.frame_index)
        self.pose_text.set(f'X  {a[0]%360:6.1f}°    Y  {a[1]%360:6.1f}°\nZ  {a[2]%360:6.1f}°    Zoom {self.zoom:.2f}×')

    def _angles(self,index):
        return tuple(a+b for a,b in zip(self.orbit,pose(index)))

    def _worker(self):
        while True:
            job=self.requests.get()
            if job is None:return
            token,cancel,r,mode,kind,index,target,orbit,zoom=job
            def angles(i): return tuple(a+b for a,b in zip(orbit,pose(i)))
            if cancel.is_set():continue
            try:
                if kind=='compare':
                    start=perf_counter(); results=render_comparison(r,angles(index),cancel.is_set,zoom)
                    if results and not cancel.is_set():self.queue.put((token,'compare',(results,(perf_counter()-start)*1000)))
                elif kind=='preview':
                    start=perf_counter();frame=r.render(angles(index),mode,zoom)
                    self.queue.put((token,'preview',(frame,(perf_counter()-start)*1000)))
                else:
                    frames=[]
                    for i in range(FRAME_COUNT):
                        if cancel.is_set():break
                        frames.append(r.render(angles(i),mode,zoom))
                        if (i+1)%4==0:self.queue.put((token,'progress',i+1))
                    if cancel.is_set():continue
                    if kind=='gif':
                        images=[Image.fromarray(f) for f in frames];images[0].save(target,save_all=True,append_images=images[1:],duration=gif_delays(),loop=0,disposal=2,optimize=False)
                        self.queue.put((token,'saved',str(target)))
                    else:self.queue.put((token,'ready',frames))
            except Exception as exc:self.queue.put((token,'error',str(exc)))

    def _new_job(self,kind,target=None):
        self.cancel.set();self.cancel=Event();self.token+=1
        # Only the latest queued request matters; never grow a mouse-event backlog.
        try:
            while True:self.requests.get_nowait()
        except Empty:pass
        self.requests.put((self.token,self.cancel,self.renderer,self.mode.get(),kind,self.frame_index,target,self.orbit,self.zoom))

    def _abort(self):
        self.cancel.set();self.token+=1;self.live_busy=self.live_dirty=False
        self.playing=self.pending=self.exporting=False;self.play_button.configure(text='Reproducir animación')

    def request_preview(self):
        if self.live_busy:
            self.live_dirty=True;return
        self.live_busy=True;self.live_dirty=False
        self.status.set('Actualizando vista…');self._new_job('compare' if self.workspace=='Compare' else 'preview')

    def invalidate(self):
        self._abort();self.frames=None;self.current=None;self.results=None;self.progress['value']=0
        self._metadata();self.request_preview()

    def compare(self):
        self.workspace='Compare';self._show_workspace();self.invalidate()

    def inspect(self,mode=None):
        if mode in MODES:self.mode.set(mode)
        self.workspace='Inspect';self._show_workspace();self.invalidate()

    def _resize(self,_event):
        if self.resize_after is not None:self.root.after_cancel(self.resize_after)
        self.resize_after=self.root.after(60,self._paint)

    def _paint(self):
        self.resize_after=None
        names=(*MODES,'Delta') if self.workspace=='Compare' else ('Inspect',)
        for name in names:
            if name not in self.images:continue
            area,label=self.cells[name];image=Image.fromarray(self.images[name])
            w,h=max(1,area.winfo_width()-4),max(1,area.winfo_height()-4)
            scale=min(w/image.width,h/image.height)
            image=image.resize((max(1,int(image.width*scale)),max(1,int(image.height*scale))),Image.Resampling.BILINEAR)
            self.photos[name]=ImageTk.PhotoImage(image);label.configure(image=self.photos[name])

    def display(self,frame):
        self.current=frame;self.images['Inspect']=frame;self._paint()

    def _show_comparison(self,results):
        self.results=results;ref=next(f for m,f,_ in results if m=='Phong')
        for name,frame,ms in results:
            self.images[name]=frame;self.metrics[name].configure(text=f'{ms:.0f} ms · Δ {difference(frame,ref):.2f}')
            if name==self.mode.get():self.current=frame
        self.images['Delta'],maximum=heatmap(ref,self.images['Blinn-Phong']);self.metrics['Delta'].configure(text=f'max {maximum}/255')
        self._paint()

    def _set_index(self,index):
        self.frame_index=int(index)%FRAME_COUNT;self.programmatic=True;self.frame_var.set(self.frame_index);self.programmatic=False
        self.timeline_text.set(f'{self.frame_index:03d}/119  ·  {self.frame_index/FPS:.2f} s');self._pose_info()

    def seek(self,value):
        if self.programmatic or self.closed:return
        if self.playing or self.pending or self.exporting:self._abort()
        self._set_index(round(float(value)))
        if self.frames is not None and self.workspace=='Inspect':self.display(self.frames[self.frame_index])
        else:self.request_preview()

    def _drag_start(self,event):
        if self.playing or self.pending or self.exporting:self._abort()
        self.orbit=self._angles(self.frame_index);self._set_index(0);self.frames=None
        self.drag_origin=(event.x_root,event.y_root)

    def _drag_move(self,event):
        if self.drag_origin is None:return
        x,y=self.drag_origin;dx,dy=event.x_root-x,event.y_root-y;self.drag_origin=(event.x_root,event.y_root)
        a,b,c=self.orbit
        self.orbit=((a+dy*.55)%360,(b+dx*.55)%360,c) if not event.state&1 else (a,b,(c+dx*.55)%360)
        self._pose_info();self.request_preview()

    def _drag_end(self,event):
        if self.drag_origin is not None:self._drag_move(event)
        self.drag_origin=None

    def _wheel(self,event):self._zoom_by(1.1 if event.delta>0 else 1/1.1)

    def _zoom_by(self,factor):
        if self.playing or self.pending or self.exporting:self._abort()
        self.frames=None;self.zoom=max(.4,min(2.5,self.zoom*factor));self._pose_info();self.request_preview()

    def set_orientation(self,angles):
        self.orbit=angles;self._set_index(0);self.invalidate()

    def reset_orbit(self):
        self.zoom=1.;self.set_orientation((12.,24.,0.))

    def toggle_play(self):
        if self.exporting:return
        if self.playing or self.pending:self._abort();self.status.set('Animación en pausa');return
        if self.workspace!='Inspect':self.workspace='Inspect';self._show_workspace();self._abort();self.frames=None
        if self.frames is not None:self.play();return
        self._abort();self.pending=True;self.progress['value']=0;self.play_button.configure(text='Cancelar preparación')
        self.status.set('Preparando 120 cuadros…');self._new_job('animation')

    def play(self):
        self.pending=False;self.playing=True;self.started=perf_counter()-self.frame_index/FPS
        self.play_button.configure(text='Pausar');self.status.set('Animación en bucle · 24 FPS nominales')

    def stop(self):
        self._abort();self._set_index(0)
        if self.frames is not None and self.workspace=='Inspect':self.display(self.frames[0]);self.status.set('Animación detenida')
        else:self.request_preview()

    def poll(self):
        if self.closed:return
        try:
            while True:
                token,kind,data=self.queue.get_nowait()
                if token!=self.token:continue
                if kind in ('compare','preview'):
                    if kind=='compare':self._show_comparison(data[0])
                    else:self.display(data[0]);self.metrics['Inspect'].configure(text=f'{self.mode.get()} · {data[1]:.1f} ms')
                    self.status.set(f'Vista lista · {data[1]:.1f} ms · {self.renderer.backend}')
                    self.live_busy=False
                    if self.live_dirty:self.request_preview()
                elif kind=='progress':self.progress['value']=data;self.status.set(f'Calculando {data}/{FRAME_COUNT} cuadros')
                elif kind=='ready':self.frames=data;self.progress['value']=FRAME_COUNT;self.display(data[self.frame_index]);self.play()
                elif kind=='saved':self.exporting=False;self.status.set(f'GIF guardado: {Path(data).name}')
                elif kind=='error':self._abort();self.status.set('Error de renderizado');messagebox.showerror('Render Studio',data,parent=self.root)
        except Empty:pass
        if self.playing and self.frames is not None:
            i=int((perf_counter()-self.started)*FPS)%FRAME_COUNT
            if i!=self.frame_index:self._set_index(i);self.display(self.frames[i])
        self.root.after(12,self.poll)

    def set_model(self,path):
        try:r=Renderer(load_obj(path),self.width,self.height,self.backend.get())
        except Exception as exc:messagebox.showerror('No se pudo abrir OBJ',str(exc),parent=self.root);return
        self.renderer,self.path=r,Path(path);self.reset_orbit()

    def open_file(self):
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('Wavefront OBJ','*.obj'),('Todos','*')])
        if path:self.set_model(path)

    def change_backend(self):
        try:r=Renderer(self.renderer.mesh,self.width,self.height,self.backend.get())
        except RuntimeError as exc:self.backend.set(self.renderer.backend);messagebox.showwarning('Backend no disponible',str(exc),parent=self.root);return
        self.renderer=r;self.invalidate()

    def save_png(self):
        if self.live_busy or self.current is None:
            self.status.set('La vista aún se está actualizando');return
        image=comparison_image(self.results) if self.workspace=='Compare' and self.results else Image.fromarray(self.current)
        path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.png',filetypes=[('PNG','*.png')])
        if path:
            try:image.save(path);self.status.set(f'PNG guardado: {Path(path).name}')
            except OSError as exc:messagebox.showerror('Exportación PNG',str(exc),parent=self.root)

    def save_gif(self):
        if self.exporting:return
        self._abort();path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.gif',filetypes=[('GIF','*.gif')])
        if path:self.exporting=True;self.progress['value']=0;self._new_job('gif',Path(path))

    def close(self):
        self.closed=True;self.cancel.set();self.requests.put(None);self.root.destroy()


def main(path=DEFAULT,mode='Phong',backend='reference',width=360,height=360):
    root=tk.Tk()
    try:Viewer(root,path,mode,backend,width,height)
    except Exception as exc:root.withdraw();messagebox.showerror('Render Studio',str(exc),parent=root);root.destroy();raise
    root.mainloop()
