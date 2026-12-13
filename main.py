"""PC Clean-up by Denis — Windows desktop."""

import ctypes
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import psutil

import backend as b

BG, CARD, LINE = "#091412", "#112420", "#244039"
ACCENT, TEXT, SOFT = "#83efbd", "#effaf6", "#abc3ba"
FONT = "Segoe UI"


def label(parent, text, size=11, color=TEXT, bold=False, **kw):
    return tk.Label(
        parent,
        text=text,
        font=(FONT, size, "bold" if bold else "normal"),
        bg=parent["bg"],
        fg=color,
        anchor="w",
        justify="left",
        **kw,
    )


def frame(parent, color=BG, **kw):
    return tk.Frame(parent, bg=color, **kw)


def button(parent, text, command, primary=False):
    widget = tk.Button(
        parent,
        text=text,
        command=command,
        bg=ACCENT if primary else LINE,
        fg=BG if primary else TEXT,
        relief="flat",
        cursor="hand2",
        bd=0,
        padx=14,
        pady=9,
        font=(FONT, 10, "bold"),
        activebackground="#b4fada",
    )
    widget.pack(side="left", padx=(0, 9))
    return widget


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PC Clean-up   /   David Denis")
        self.geometry("1120x730")
        self.minsize(940, 620)
        self.configure(bg=BG)
        icon = Path(__file__).with_name("icone.ico")
        if b.WINDOWS and icon.exists():
            try:
                self.iconbitmap(str(icon))
            except tk.TclError:
                pass  # Legacy icon may be a renamed PNG.
        self.jobs = queue.Queue()
        self.busy = False
        self.events = []
        self.history = [[], [], []]
        self.last_net = (time.monotonic(), psutil.net_io_counters())
        self.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=CARD,
            fieldbackground=CARD,
            foreground=TEXT,
            borderwidth=0,
            rowheight=34,
            font=(FONT, 10),
        )
        style.configure(
            "Treeview.Heading",
            background=LINE,
            foreground=TEXT,
            relief="flat",
            font=(FONT, 10, "bold"),
            padding=7,
        )
        style.map("Treeview", background=[("selected", "#29775c")])
        style.map("Treeview.Heading", background=[("active", "#29554a")])
        side = frame(self, CARD, width=196)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        label(side, "D/D", 25, ACCENT, True).pack(anchor="w", padx=22, pady=(28, 0))
        label(side, "PC CLEAN-UP   /   2.0", 10, SOFT, True).pack(
            anchor="w", padx=22, pady=(0, 36)
        )
        self.pages, self.links = {}, {}
        self.status = label(self, "Pronto", 10, SOFT, wraplength=700)
        self.status.pack(side="bottom", fill="x", padx=26, pady=14)
        for i, name in enumerate(
            (
                "Visão geral",
                "Processos",
                "Limpeza",
                "Aplicativos",
                "Segurança",
                "Ferramentas",
            ),
            1,
        ):
            self.pages[name] = frame(self)
            link = tk.Button(
                side,
                text=f"{i:02}    {name}",
                command=lambda n=name: self.show(n),
                anchor="w",
                bg=CARD,
                fg=TEXT,
                activebackground=ACCENT,
                relief="flat",
                font=(FONT, 10, "bold"),
                padx=12,
                pady=13,
                cursor="hand2",
                bd=0,
            )
            link.pack(fill="x", padx=10, pady=2)
            self.links[name] = link
        label(
            side, "Administrador" if b.elevated() else "Sessão padrão", 10, SOFT
        ).pack(side="bottom", pady=20)
        self.overview()
        self.tables()
        self.security()
        self.tools()
        self.show("Visão geral")
        self.poll()
        self.tick()

    def close(self):
        if self.busy:
            messagebox.showinfo("Em andamento", "Aguarde o término da operação.")
        else:
            self.destroy()

    def show(self, name):
        for key, page in self.pages.items():
            page.pack_forget()
            self.links[key].configure(
                bg=LINE if key == name else CARD, fg=ACCENT if key == name else SOFT
            )
        self.current = name
        self.pages[name].pack(fill="both", expand=True, padx=26, pady=(26, 0))
        if name == "Processos":
            self.refresh_processes()

    def page(self, name, note):
        p = self.pages[name]
        label(p, name, 23, bold=True).pack(anchor="w")
        label(p, note, 11, SOFT, wraplength=680).pack(anchor="w", pady=(6, 22))
        return p

    def row(self, parent):
        row = frame(parent)
        row.pack(fill="x", pady=(0, 14))
        return row

    def table(self, parent, columns, multi=False):
        area = frame(parent)
        area.pack(fill="both", expand=True)
        tree = ttk.Treeview(
            area,
            columns=list(columns),
            show="headings",
            selectmode="extended" if multi else "browse",
            height=6,
        )
        scroll = ttk.Scrollbar(area, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        tree.pack(fill="both", expand=True)
        for name, width in columns.items():
            tree.heading(name, text=name, anchor="w")
            tree.column(name, width=width, minwidth=40)
        return tree

    def overview(self):
        p = self.page(
            "Visão geral", "Desempenho local   /   Amostras a cada 2 segundos"
        )
        band = self.row(p)
        self.metrics = []
        for i, name in enumerate(("CPU", "MEMÓRIA", "DISCO DO SISTEMA")):
            band.columnconfigure(i, weight=1, uniform="cards")
            box = frame(band, CARD)
            box.grid(row=0, column=i, sticky="ew", padx=(0, 8))
            label(box, name, 10, SOFT, True).pack(anchor="w", padx=14, pady=(15, 0))
            value = label(box, "—", 23, ACCENT, True)
            value.pack(anchor="w", padx=14)
            graph = tk.Canvas(box, height=56, width=120, bg=CARD, highlightthickness=0)
            graph.pack(fill="x", padx=14, pady=12)
            self.metrics.append((value, graph))
        self.info = label(p, "", 11, SOFT, wraplength=680)
        self.info.pack(anchor="w", pady=(2, 16))
        label(p, "Maior consumo de memória", 13, bold=True).pack(
            anchor="w", pady=(0, 8)
        )
        self.top = self.table(p, {"Processo": 300, "PID": 90, "Memória": 140})

    def tick(self):
        try:
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage(Path.home().anchor)
            for i, val in enumerate((psutil.cpu_percent(), ram.percent, disk.percent)):
                value, graph = self.metrics[i]
                value.config(text=f"{val:.0f}%", fg="#ffbe82" if val >= 90 else ACCENT)
                series = self.history[i]
                series.append(val)
                del series[:-45]
                graph.delete("all")
                width = graph.winfo_width()
                for j, sample in enumerate(reversed(series)):
                    x = width - (j + 0.5) * width / 45
                    graph.create_line(
                        x,
                        56,
                        x,
                        54 - sample * 0.52,
                        fill=ACCENT,
                        width=max(1, width / 45 - 2),
                    )
            before, prev = self.last_net
            now, net = time.monotonic(), psutil.net_io_counters()
            self.last_net = now, net
            dt = max(0.1, now - before)
            rates = ""
            if prev and net:
                rates = f"Rede   ↓ {b.size(max(0, net.bytes_recv - prev.bytes_recv) / dt)}/s     ↑ {b.size(max(0, net.bytes_sent - prev.bytes_sent) / dt)}/s"
            self.info.config(
                text=f"RAM livre   {b.size(ram.available)}     •     Espaço livre   {b.size(disk.free)}     •     {len(psutil.pids())} processos\n{rates}"
            )
            if self.current in ("Visão geral", "Processos"):
                self.refresh_processes()
        except (OSError, psutil.Error) as exc:
            self.status.config(text=str(exc))
        finally:
            self.after(2000, self.tick)

    def refresh_processes(self):
        rows = b.processes()
        if self.current == "Visão geral":
            self.top.delete(*self.top.get_children())
            for name, pid, mem, _ in rows[:5]:
                self.top.insert("", "end", values=(name, pid, b.size(mem)))
        else:
            y = self.procs.yview()[0]
            selected = self.procs.selection()
            self.procs.delete(*self.procs.get_children())
            term = self.search.get().casefold()
            for name, pid, mem, status in rows:
                if term in name.casefold() or term == str(pid):
                    self.procs.insert(
                        "", "end", iid=str(pid), values=(name, pid, b.size(mem), status)
                    )
            if selected and self.procs.exists(selected[0]):
                self.procs.selection_set(selected[0])
            self.procs.yview_moveto(y)

    def tables(self):
        p = self.page(
            "Processos",
            "Pesquise por nome ou PID. Para encerrar tarefas, use o gerenciador nativo.",
        )
        row = self.row(p)
        self.search = tk.Entry(
            row, bg=CARD, fg=TEXT, insertbackground=TEXT, font=(FONT, 13), relief="flat"
        )
        self.search.pack(side="left", ipady=7, padx=(0, 12), fill="x", expand=True)
        self.search.bind("<KeyRelease>", lambda _: self.refresh_processes())
        button(row, "Gerenciador de Tarefas", self.manager, True)
        self.procs = self.table(
            p, {"Processo": 260, "PID": 80, "Memória": 120, "Estado": 120}
        )
        p = self.page(
            "Limpeza",
            "Somente .tmp e .temp na raiz de %LOCALAPPDATA%\\Temp com 7 dias ou mais. Use Ctrl ou Shift para selecionar. A exclusão é permanente.",
        )
        row = self.row(p)
        button(row, "Analisar", self.analyze, True)
        button(
            row,
            "Selecionar todos",
            lambda: self.files.selection_set(self.files.get_children()),
        )
        button(row, "Excluir seleção", self.remove)
        self.candidates = []
        self.files = self.table(
            p, {"Arquivo": 340, "Tamanho": 100, "Modificação": 160}, True
        )
        p = self.page(
            "Aplicativos",
            "Programas registrados, por tamanho estimado. A data de instalação não indica o último uso. Alguns aplicativos podem não aparecer.",
        )
        row = self.row(p)
        button(
            row,
            "Inventariar",
            lambda: self.run("Inventário", b.applications, self.list_apps),
            True,
        )
        button(
            row,
            "Desinstalar no Windows",
            lambda: os.startfile("ms-settings:appsfeatures"),
        )
        self.apps = self.table(
            p, {"Aplicativo": 220, "Tamanho": 100, "Fornecedor": 175, "Instalação": 115}
        )

    def list_apps(self, rows):
        self.apps.delete(*self.apps.get_children())
        for name, length, publisher, date in rows:
            self.apps.insert(
                "",
                "end",
                values=(
                    name,
                    b.size(length) if length else "—",
                    publisher,
                    date or "—",
                ),
            )
        return f"{len(rows)} entradas encontradas."

    def analyze(self):
        self.run("Análise", lambda: b.discover(b.temp_root()), self.preview)

    def preview(self, items):
        self.files.delete(*self.files.get_children())
        self.candidates = items
        for i, item in enumerate(items):
            date = datetime.fromtimestamp(item.modified / 1e9).strftime(
                "%d/%m/%Y %H:%M"
            )
            self.files.insert(
                "", "end", iid=str(i), values=(item.name, b.size(item.length), date)
            )
        return f"{len(items)} candidatos  •  {b.size(sum(x.length for x in items))}. Confira antes de excluir."

    def remove(self):
        selected = [self.candidates[int(i)] for i in self.files.selection()]
        if not selected or self.busy:
            return
        total = b.size(sum(x.length for x in selected))
        if messagebox.askyesno(
            "Exclusão permanente",
            f"Excluir {len(selected)} arquivos ({total}) sem passar pela Lixeira?\nNão há como desfazer.",
            default="no",
        ):
            self.preview([])
            self.run("Limpeza", lambda: b.clean(b.temp_root(), selected))

    def security(self):
        p = self.page(
            "Segurança",
            "Consulte o Microsoft Defender. Uma lista vazia de alertas não garante que o PC esteja livre de ameaças.",
        )
        row = self.row(p)
        button(row, "Consultar proteção", self.query, True)
        button(row, "Verificação rápida", self.scan)
        button(row, "Segurança do Windows", lambda: os.startfile("windowsdefender:"))
        self.defense = label(p, "Proteção ainda não consultada.", 12, wraplength=660)
        self.defense.pack(anchor="w", pady=16)
        row = self.row(p)
        button(row, "Calcular SHA-256", self.hash_file)
        label(row, "Compare com o valor publicado pelo fornecedor.", 10, SOFT).pack(
            side="left"
        )
        self.digest = tk.Entry(
            p,
            bg=CARD,
            fg=ACCENT,
            readonlybackground=CARD,
            font=("Consolas", 10),
            relief="flat",
        )
        self.digest.pack(fill="x", ipady=10)
        self.digest.configure(state="readonly")

    def query(self):
        if not self.busy:
            self.defense.config(text="Consultando o Defender…")
            self.run("Defender", b.defender, self.display_defense)

    def display_defense(self, result):
        self.defense.config(text=result)
        return "Consulta concluída."

    def scan(self):
        if not self.busy and messagebox.askyesno(
            "Defender",
            "Iniciar verificação rápida? O Defender pode aplicar as políticas de correção configuradas no Windows.",
        ):
            self.defense.config(text="Verificando…")
            self.run("Defender", lambda: b.defender(True), self.display_defense)

    def hash_file(self):
        path = filedialog.askopenfilename()
        if path:

            def display(digest):
                self.digest.config(state="normal")
                self.digest.delete(0, "end")
                self.digest.insert(0, digest)
                self.digest.config(state="readonly")
                return "SHA-256 calculado. O arquivo não foi executado."

            self.run("SHA-256", lambda: b.sha256(path), display)

    def tools(self):
        p = self.page(
            "Ferramentas",
            "A central funciona em modo padrão. Apenas o Gerenciador elevado solicita permissão administrativa pelo Windows.",
        )
        row = self.row(p)
        button(row, "Gerenciador elevado", lambda: self.manager(True), True)
        button(row, "Armazenamento", lambda: os.startfile("ms-settings:storagesense"))
        button(row, "Inicialização", lambda: os.startfile("ms-settings:startupapps"))
        row = self.row(p)
        button(row, "Backup ZIP", self.make_backup)
        button(row, "Exportar relatório TXT", self.export)
        label(p, "Atividade desta sessão", 14, bold=True).pack(anchor="w", pady=12)
        self.log = self.table(p, {"Hora": 80, "Operação": 120, "Resultado": 420})

    def manager(self, admin=False):
        exe = str(b.SYSTEM / "Taskmgr.exe")
        if admin:
            if (
                ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, None, None, 1)
                <= 32
            ):
                self.status.config(text="Elevação cancelada ou indisponível.")
        else:
            subprocess.Popen([exe])

    def make_backup(self):
        source = filedialog.askdirectory()
        if source:
            target = filedialog.asksaveasfilename(
                defaultextension=".zip", initialfile="Backup.zip"
            )
            if target:
                self.run("Backup", lambda: b.backup(Path(source), Path(target)))

    def export(self):
        target = filedialog.asksaveasfilename(
            defaultextension=".txt", initialfile="PC-Cleanup.txt"
        )
        if target:
            Path(target).write_text(
                datetime.now().isoformat()
                + "\n"
                + self.info["text"]
                + "\n"
                + self.defense["text"]
                + "\n"
                + "\n".join(" | ".join(e) for e in self.events),
                encoding="utf-8-sig",
            )
            self.status.config(
                text="Relatório salvo. Revise os dados locais antes de compartilhar."
            )

    def run(self, title, task, callback=str):
        if self.busy:
            return
        self.busy = True
        self.status.config(text=title + " em andamento…")

        def worker():
            try:
                self.jobs.put((title, callback, task()))
            except Exception as exc:  # noqa: BLE001
                self.jobs.put((title, None, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        self.after(150, self.poll)
        try:
            title, callback, result = self.jobs.get_nowait()
        except queue.Empty:
            return
        self.busy = False
        if callback:
            note = callback(result)
        else:
            note = "Falha: " + result
            if title == "Defender":
                self.defense.config(
                    text="Consulta indisponível. Abra Segurança do Windows."
                )
            if title == "Backup":
                note += " Verifique se há um ZIP incompleto."
        self.status.config(text=note[:240])
        event = (time.strftime("%H:%M:%S"), title, note)
        self.events.append(event)
        self.log.insert("", 0, values=event)

    def report_callback_exception(self, exc, value, trace):
        messagebox.showerror("PC Clean-up", str(value))


if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        app = App()
        app.update()
        app.destroy()
    elif "--guardian-mode" in sys.argv:
        if psutil.disk_usage(Path.home().anchor).percent >= 90:
            messagebox.showwarning(
                "Guardião", "O disco está com pelo menos 90% de uso."
            )
    else:
        App().mainloop()
