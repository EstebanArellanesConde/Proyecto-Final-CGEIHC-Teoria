"""Render Studio: Tk displays only RGB images produced by the software renderer."""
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

DEFAULT = Path(__file__).resolve().parents[1] / 'assets' / 'bottle.obj'
BG, PANEL, SURFACE, LINE = '#141922', '#1c2431', '#263345', '#34445a'
FG, MUTED, ACCENT = '#e8eef7', '#a7b8cc', '#4ba7ef'
DESCRIPTIONS = {
    'Wireframe': 'Aristas de la malla, sin iluminación.',
    'Lambert': 'Iluminación difusa constante por cara.',
    'Gouraud': 'Iluminación por vértice, color interpolado.',
    'Phong': 'Normales interpoladas y reflexión por píxel.',
    'Blinn-Phong': 'Reflexión especular mediante el vector medio.',
}


class Viewer:
    def __init__(self, root, path=DEFAULT, mode='Phong', backend='reference', width=360, height=360):
        self.root = root
        root.title('CGEIHC Render Studio')
        root.geometry('1120x760')
        root.minsize(940, 640)
        root.configure(bg=BG)
        self.width, self.height = width, height
        self.path = Path(path)
        self.renderer = Renderer(load_obj(path), width, height, backend)
        self.mode = tk.StringVar(value=mode)
        self.backend = tk.StringVar(value=backend)
        self.status = tk.StringVar(value='Preparando vista…')
        self.info = tk.StringVar()
        self.description = tk.StringVar()
        self.timeline_text = tk.StringVar(value='0 / 119  |  0.00 s')
        self.frame_var = tk.DoubleVar(value=0)
        self.frame_index = 0
        self.current = None
        self.frames = None
        self.playing = False
        self.pending = False
        self.started = 0.0
        self.token = 0
        self.cancel = Event()
        self.queue = Queue()
        self.requests = Queue()
        self.programmatic = False
        self.closed = False
        self.seek_after = None
        self.resize_after = None
        self.exporting = False
        self._style()
        self._layout()
        self._metadata()
        Thread(target=self._worker, daemon=True).start()
        self.request_preview()
        root.after(10, self.poll)
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.bind('<Control-o>', lambda e: self.open_file())
        root.bind('<Control-s>', lambda e: self.save_png())
        root.bind('<F5>', lambda e: self.toggle_play())
        root.bind('<Escape>', lambda e: self.stop())

    def _style(self):
        s = ttk.Style(self.root)
        s.theme_use('clam')
        s.configure('.', background=PANEL, foreground=FG, font=('TkDefaultFont', 10))
        s.configure('TFrame', background=PANEL)
        s.configure('TLabel', background=PANEL, foreground=FG)
        s.configure('Muted.TLabel', foreground=MUTED)
        s.configure('Heading.TLabel', font=('TkDefaultFont', 10, 'bold'), foreground=FG)
        s.configure('TButton', padding=(10, 6), background=SURFACE, foreground=FG, bordercolor=LINE, focuscolor=ACCENT)
        s.map('TButton', background=[('active', LINE), ('disabled', PANEL)], foreground=[('disabled', MUTED)])
        s.configure('Accent.TButton', background='#176ca5', foreground='white')
        s.map('Accent.TButton', background=[('active', '#2286c8'), ('disabled', PANEL)])
        s.configure('TRadiobutton', background=PANEL, foreground=FG, padding=4)
        s.map('TRadiobutton', background=[('active', SURFACE)], indicatorcolor=[('selected', ACCENT)])
        s.configure('TCombobox', fieldbackground=SURFACE, background=SURFACE, foreground=FG, arrowcolor=FG)
        s.map('TCombobox', fieldbackground=[('readonly', SURFACE)], foreground=[('readonly', FG)])
        self.root.option_add('*TCombobox*Listbox.background', SURFACE)
        self.root.option_add('*TCombobox*Listbox.foreground', FG)
        s.configure('Horizontal.TProgressbar', background=ACCENT, troughcolor=BG, bordercolor=BG)
        s.configure('Horizontal.TScale', background=PANEL, troughcolor=BG)
        s.configure('TSeparator', background=LINE)

    def _layout(self):
        header = tk.Frame(self.root, bg=BG, padx=18, pady=12)
        header.pack(fill='x')
        tk.Label(header, text='◈  RENDER STUDIO', bg=BG, fg=FG,
                 font=('TkDefaultFont', 16, 'bold')).pack(side='left')
        tk.Label(header, text='CGEIHC  /  Software rasterizer', bg=BG, fg=MUTED).pack(side='left', padx=16)
        ttk.Button(header, text='Exportar GIF', command=self.save_gif).pack(side='right', padx=(6, 0))
        ttk.Button(header, text='Guardar PNG', command=self.save_png).pack(side='right', padx=6)
        ttk.Button(header, text='Abrir OBJ  Ctrl+O', command=self.open_file, style='Accent.TButton').pack(side='right', padx=6)
        body = tk.Frame(self.root, bg=BG, padx=14)
        body.pack(fill='both', expand=True)
        left = ttk.Frame(body, padding=12, width=212)
        left.pack(side='left', fill='y', padx=(0, 8))
        left.pack_propagate(False)
        ttk.Label(left, text='EXPLORADOR', style='Heading.TLabel').pack(anchor='w', pady=(0, 12))
        ttk.Label(left, text='ESCENA / OBJ', style='Muted.TLabel').pack(anchor='w')
        ttk.Label(left, textvariable=self.info, wraplength=180, justify='left').pack(anchor='w', pady=(6, 14))
        ttk.Separator(left).pack(fill='x', pady=8)
        ttk.Label(left, text='MODELOS DE PRUEBA', style='Heading.TLabel').pack(anchor='w', pady=8)
        ttk.Button(left, text='Botella', command=lambda: self.set_model(DEFAULT)).pack(fill='x', pady=3)
        ttk.Button(left, text='Cubo', command=lambda: self.set_model(DEFAULT.with_name('cube.obj'))).pack(fill='x', pady=3)
        ttk.Separator(left).pack(fill='x', pady=14)
        ttk.Label(left, text='PIPELINE', style='Heading.TLabel').pack(anchor='w', pady=4)
        for item in ('01  Objeto', '02  Mundo', '03  Cámara', '04  Recorte', '05  Rasterización', '06  Framebuffer'):
            ttk.Label(left, text=item, style='Muted.TLabel').pack(anchor='w', pady=4)
        ttk.Label(left, text='Python + NumPy\nSin APIs de gráficos 3D', style='Muted.TLabel', justify='left').pack(side='bottom', anchor='w')
        right = ttk.Frame(body, padding=14, width=250)
        right.pack(side='right', fill='y', padx=(8, 0))
        right.pack_propagate(False)
        ttk.Label(right, text='INSPECTOR', style='Heading.TLabel').pack(anchor='w', pady=(0, 14))
        ttk.Label(right, text='SOMBREADO', style='Muted.TLabel').pack(anchor='w')
        for m in MODES:
            ttk.Radiobutton(right, text=m, value=m, variable=self.mode, command=self.invalidate).pack(anchor='w', fill='x', pady=2)
        ttk.Label(right, textvariable=self.description, wraplength=215, style='Muted.TLabel').pack(anchor='w', pady=(8, 12))
        ttk.Separator(right).pack(fill='x', pady=8)
        ttk.Label(right, text='BACKEND', style='Heading.TLabel').pack(anchor='w', pady=8)
        combo = ttk.Combobox(right, textvariable=self.backend, values=('reference', 'auto', 'native', 'cuda'), state='readonly')
        combo.pack(fill='x')
        combo.bind('<<ComboboxSelected>>', lambda e: self.change_backend())
        self.backend_label = ttk.Label(right, style='Muted.TLabel', wraplength=215)
        self.backend_label.pack(anchor='w', pady=8)
        ttk.Separator(right).pack(fill='x', pady=8)
        ttk.Label(right, text='ANIMACIÓN', style='Heading.TLabel').pack(anchor='w', pady=8)
        ttk.Label(right, text='5 segundos · 24 FPS\n120 cuadros · loop\nRotación X / Y / Z', style='Muted.TLabel', justify='left').pack(anchor='w')
        self.progress = ttk.Progressbar(right, maximum=FRAME_COUNT)
        self.progress.pack(fill='x', pady=12)
        ttk.Label(right, text='F5  Reproducir / pausar\nEsc  Detener', style='Muted.TLabel').pack(side='bottom', anchor='w')
        center = ttk.Frame(body)
        center.pack(side='left', fill='both', expand=True)
        bar = ttk.Frame(center, padding=(12, 8)); bar.pack(fill='x')
        ttk.Label(bar, text='VISTA 3D', style='Heading.TLabel').pack(side='left')
        self.view_label = ttk.Label(bar, style='Muted.TLabel'); self.view_label.pack(side='right')
        self.viewport = tk.Frame(center, bg='#121924')
        self.viewport.pack(fill='both', expand=True)
        self.screen = tk.Label(self.viewport, bg='#121924', bd=0)
        self.screen.place(relx=.5, rely=.5, anchor='center')
        self.viewport.bind('<Configure>', self._resize)
        bottom = ttk.Frame(center, padding=10); bottom.pack(fill='x')
        row = ttk.Frame(bottom); row.pack(fill='x')
        self.play_button = ttk.Button(row, text='▶ Reproducir', command=self.toggle_play, style='Accent.TButton')
        self.play_button.pack(side='left')
        ttk.Button(row, text='Detener', command=self.stop).pack(side='left', padx=6)
        ttk.Label(row, textvariable=self.timeline_text, style='Muted.TLabel').pack(side='right')
        self.slider = ttk.Scale(bottom, from_=0, to=FRAME_COUNT-1, variable=self.frame_var, command=self.seek)
        self.slider.pack(fill='x', pady=(10, 4))
        labels = ttk.Frame(bottom); labels.pack(fill='x')
        ttk.Label(labels, text='0 s', style='Muted.TLabel').pack(side='left')
        ttk.Label(labels, text='5 s', style='Muted.TLabel').pack(side='right')
        ttk.Label(labels, text='Línea de tiempo', style='Muted.TLabel').pack()
        status = tk.Frame(self.root, bg='#176ca5', padx=14, pady=7); status.pack(fill='x', pady=(8, 0))
        tk.Label(status, textvariable=self.status, bg='#176ca5', fg='white', anchor='w').pack(side='left', fill='x', expand=True)
        tk.Label(status, text='CGEIHC  •  v0.3', bg='#176ca5', fg='white').pack(side='right')

    def _metadata(self):
        mesh = self.renderer.mesh
        self.info.set(f'{self.path.name}\n\n{len(mesh.vertices):,} vértices\n{len(mesh.faces):,} triángulos')
        self.description.set(DESCRIPTIONS[self.mode.get()])
        self.backend_label.configure(text=f'Activo: {self.renderer.backend}\n{self.width} × {self.height} px')
        self.view_label.configure(text=f'{self.mode.get()}  •  {self.renderer.backend}')

    def _worker(self):
        # One worker owns render jobs; Tk objects are touched only on the main thread.
        while True:
            job = self.requests.get()
            if job is None:
                return
            token, cancel, renderer, mode, kind, index, target = job
            if cancel.is_set():
                continue
            try:
                if kind == 'preview':
                    start = perf_counter()
                    frame = renderer.render(pose(index), mode)
                    self.queue.put((token, 'preview', (frame, (perf_counter()-start)*1000)))
                else:
                    frames = []
                    for i in range(FRAME_COUNT):
                        if cancel.is_set():
                            break
                        frames.append(renderer.render(pose(i), mode))
                        if (i+1) % 4 == 0:
                            self.queue.put((token, 'progress', i+1))
                    if cancel.is_set():
                        continue
                    if kind == 'gif':
                        self._write_gif(frames, target)
                        self.queue.put((token, 'saved', str(target)))
                    else:
                        self.queue.put((token, 'ready', frames))
            except Exception as exc:
                self.queue.put((token, 'error', str(exc)))

    @staticmethod
    def _write_gif(frames, target):
        images = [Image.fromarray(f) for f in frames]
        images[0].save(target, save_all=True, append_images=images[1:], duration=gif_delays(), loop=0, disposal=2, optimize=False)

    def _new_job(self, kind, target=None):
        self.cancel.set()
        self.cancel = Event()
        self.token += 1
        self.requests.put((self.token, self.cancel, self.renderer, self.mode.get(), kind, self.frame_index, target))

    def _abort(self):
        self.cancel.set(); self.token += 1
        self.playing = self.pending = self.exporting = False
        if self.seek_after is not None:
            self.root.after_cancel(self.seek_after); self.seek_after = None
        self.play_button.configure(text='▶ Reproducir')

    def invalidate(self):
        self._abort(); self.frames = None; self.current = None
        self.progress['value'] = 0
        self._metadata(); self.request_preview()

    def request_preview(self):
        self.seek_after = None
        self.current = None
        self.status.set('Renderizando vista previa…')
        self._new_job('preview')

    def _resize(self, _event):
        if self.resize_after is not None:
            self.root.after_cancel(self.resize_after)
        self.resize_after = self.root.after(70, self._paint)

    def _paint(self):
        self.resize_after = None
        if self.current is None:
            return
        image = Image.fromarray(self.current)
        w, h = max(1, self.viewport.winfo_width()-8), max(1, self.viewport.winfo_height()-8)
        scale = min(w/image.width, h/image.height)
        size = (max(1, int(image.width*scale)), max(1, int(image.height*scale)))
        image = image.resize(size, Image.Resampling.BILINEAR)
        self.photo = ImageTk.PhotoImage(image)
        self.screen.configure(image=self.photo)

    def display(self, frame):
        self.current = frame
        self._paint()

    def _set_index(self, index):
        self.frame_index = int(index) % FRAME_COUNT
        self.programmatic = True
        self.frame_var.set(self.frame_index)
        self.programmatic = False
        self.timeline_text.set(f'{self.frame_index:03d} / 119  |  {self.frame_index/FPS:.2f} s')

    def seek(self, value):
        if self.programmatic or self.closed:
            return
        self._abort(); self._set_index(round(float(value)))
        if self.frames is not None:
            self.display(self.frames[self.frame_index]); self.status.set('Vista en pausa')
        else:
            self.current = None
            self.seek_after = self.root.after(80, self.request_preview)

    def toggle_play(self):
        if self.exporting:
            return
        if self.playing or self.pending:
            self._abort(); self.status.set('Animación en pausa')
            return
        if self.frames is not None:
            self.play(); return
        self._abort(); self.pending = True
        self.progress['value'] = 0
        self.play_button.configure(text='Cancelar')
        self.status.set('Preparando animación de 120 cuadros…')
        self._new_job('animation')

    def play(self):
        self.pending = False; self.playing = True
        self.started = perf_counter() - self.frame_index/FPS
        self.play_button.configure(text='Ⅱ Pausar')
        self.status.set('Animación en bucle · objetivo 24 FPS')

    def stop(self):
        self._abort(); self._set_index(0)
        if self.frames is not None:
            self.display(self.frames[0]); self.status.set('Animación detenida')
        else:
            self.request_preview()

    def poll(self):
        if self.closed:
            return
        try:
            while True:
                token, kind, data = self.queue.get_nowait()
                if token != self.token:
                    continue
                if kind == 'preview':
                    self.display(data[0]); self.status.set(f'Vista lista · {data[1]:.1f} ms de render')
                elif kind == 'progress':
                    self.progress['value'] = data; self.status.set(f'Calculando cuadros: {data} / {FRAME_COUNT}')
                elif kind == 'ready':
                    self.frames = data; self.progress['value'] = FRAME_COUNT; self.play()
                elif kind == 'saved':
                    self.exporting = False; self.status.set(f'GIF guardado: {Path(data).name}')
                elif kind == 'error':
                    self._abort(); self.status.set('Error de renderizado'); messagebox.showerror('Render Studio', data, parent=self.root)
        except Empty:
            pass
        if self.playing and self.frames is not None:
            index = int((perf_counter()-self.started)*FPS) % FRAME_COUNT
            if index != self.frame_index:
                self._set_index(index); self.display(self.frames[index])
        self.root.after(8, self.poll)

    def set_model(self, path):
        try:
            candidate = Renderer(load_obj(path), self.width, self.height, self.backend.get())
        except Exception as exc:
            messagebox.showerror('No se pudo abrir el OBJ', str(exc), parent=self.root); return
        self.renderer, self.path = candidate, Path(path)
        self._set_index(0); self.invalidate()

    def open_file(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=[('Wavefront OBJ', '*.obj'), ('Todos', '*')])
        if path:
            self.set_model(path)

    def change_backend(self):
        try:
            candidate = Renderer(self.renderer.mesh, self.width, self.height, self.backend.get())
        except RuntimeError as exc:
            self.backend.set(self.renderer.backend)
            messagebox.showwarning('Backend no disponible', str(exc), parent=self.root); return
        self.renderer = candidate; self.invalidate()

    def save_png(self):
        if self.current is None:
            self.status.set('Espera a que termine la vista previa'); return
        self._abort()
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension='.png', filetypes=[('PNG', '*.png')])
        if path:
            try:
                Image.fromarray(self.current).save(path); self.status.set(f'PNG guardado: {Path(path).name}')
            except OSError as exc:
                messagebox.showerror('Exportación PNG', str(exc), parent=self.root)

    def save_gif(self):
        if self.exporting:
            return
        self._abort()
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension='.gif', filetypes=[('GIF', '*.gif')])
        if path:
            self.exporting = True; self.progress['value'] = 0
            self.status.set('Exportando GIF…'); self._new_job('gif', Path(path))

    def close(self):
        self.closed = True; self.cancel.set(); self.requests.put(None); self.root.destroy()


def main(path=DEFAULT, mode='Phong', backend='reference', width=360, height=360):
    root = tk.Tk()
    try:
        Viewer(root, path, mode, backend, width, height)
    except Exception as exc:
        root.withdraw(); messagebox.showerror('Render Studio', str(exc), parent=root); root.destroy(); raise
    root.mainloop()
