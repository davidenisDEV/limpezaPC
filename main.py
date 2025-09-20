# main.py
import customtkinter as ctk
from tkinter import messagebox
import backend
import threading
import webbrowser
from tkinter import filedialog

# --- Configurações da Janela ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Denis PC Clean-up")
        self.geometry("500x420")
        self.resizable(False, False)

        # --- Variáveis de estado para as checkboxes ---
        self.vars = {
            "limpar_temp": ctk.BooleanVar(value=True),
            "esvaziar_lixeira": ctk.BooleanVar(value=True),
            "limpar_prefetch": ctk.BooleanVar(value=False),
            "fazer_backup": ctk.BooleanVar(value=False),
        }
        self.backup_path = ctk.StringVar(value="")

        # --- Layout Principal ---
        self.grid_columnconfigure(0, weight=1)

        self.main_frame = ctk.CTkFrame(self, corner_radius=10)
        self.main_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(self.main_frame, text="Denis PC Clean-up", font=ctk.CTkFont(size=20, weight="bold"))
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10))

        self.optimize_button = ctk.CTkButton(self.main_frame, text="OTIMIZAR AGORA", font=ctk.CTkFont(size=16, weight="bold"), height=50, command=self.start_optimization_thread)
        self.optimize_button.grid(row=1, column=0, columnspan=2, padx=20, pady=20, sticky="ew")

        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="ew")

        self.status_label = ctk.CTkLabel(self.main_frame, text="Pronto para otimizar.", font=ctk.CTkFont(size=12))
        self.status_label.grid(row=3, column=0, columnspan=2, padx=20, pady=(0, 20))

        # --- Botões Inferiores (Configurações e Suporte) ---
        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_frame.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="ew")
        self.bottom_frame.grid_columnconfigure((0, 1), weight=1)

        self.settings_button = ctk.CTkButton(self.bottom_frame, text="Configurações", command=self.open_settings_window)
        self.settings_button.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.support_button = ctk.CTkButton(self.bottom_frame, text="Suporte", command=lambda: webbrowser.open("mailto:tripy0112@gmail.com"))
        self.support_button.grid(row=0, column=1, padx=(5, 0), sticky="ew")
        
        # --- Janela de Configurações (inicia escondida) ---
        self.settings_window = None

    def open_settings_window(self):
        if self.settings_window is None or not self.settings_window.winfo_exists():
            self.settings_window = ctk.CTkToplevel(self)
            self.settings_window.title("Configurações de Otimização")
            self.settings_window.geometry("400x450")
            self.settings_window.resizable(False, False)
            self.settings_window.transient(self) # Mantém a janela no topo

            # --- Frame de Opções Básicas ---
            basic_frame = ctk.CTkFrame(self.settings_window)
            basic_frame.pack(padx=15, pady=15, fill="x")
            
            basic_label = ctk.CTkLabel(basic_frame, text="Opções Principais", font=ctk.CTkFont(weight="bold"))
            basic_label.pack(anchor="w", padx=10, pady=5)
            
            ctk.CTkCheckBox(basic_frame, text="Limpar Arquivos Temporários", variable=self.vars["limpar_temp"]).pack(anchor="w", padx=10, pady=5)
            ctk.CTkCheckBox(basic_frame, text="Esvaziar Lixeira", variable=self.vars["esvaziar_lixeira"]).pack(anchor="w", padx=10, pady=5)

            # --- Frame de Backup ---
            backup_frame = ctk.CTkFrame(self.settings_window)
            backup_frame.pack(padx=15, pady=(0, 15), fill="x")
            
            backup_check = ctk.CTkCheckBox(backup_frame, text="Criar backup de uma pasta antes de otimizar", variable=self.vars["fazer_backup"])
            backup_check.pack(anchor="w", padx=10, pady=5)
            
            path_button = ctk.CTkButton(backup_frame, text="Selecionar Pasta para Backup", command=self.select_backup_path)
            path_button.pack(padx=10, pady=5, fill="x")
            
            path_label = ctk.CTkLabel(backup_frame, textvariable=self.backup_path, font=ctk.CTkFont(size=10))
            path_label.pack(anchor="w", padx=10, pady=5)

            # --- Frame de Opções Avançadas ---
            advanced_frame = ctk.CTkFrame(self.settings_window)
            advanced_frame.pack(padx=15, pady=(0, 15), fill="x")

            advanced_label = ctk.CTkLabel(advanced_frame, text="Opções Avançadas (Use com Cuidado)", font=ctk.CTkFont(weight="bold"))
            advanced_label.pack(anchor="w", padx=10, pady=5)

            ctk.CTkCheckBox(advanced_frame, text="Limpar Arquivos de Prefetch", variable=self.vars["limpar_prefetch"]).pack(anchor="w", padx=10, pady=5)
            
            uninstall_button = ctk.CTkButton(advanced_frame, text="Abrir Painel para Desinstalar Programas", command=backend.abrir_painel_desinstalar)
            uninstall_button.pack(padx=10, pady=5, fill="x")
            
        else:
            self.settings_window.focus()

    def select_backup_path(self):
        path = filedialog.askdirectory(title="Selecione a pasta para fazer backup")
        if path:
            self.backup_path.set(path)

    def start_optimization_thread(self):
        """Inicia a otimização em uma thread separada para não travar a interface."""
        if not backend.is_admin():
            messagebox.showerror("Erro de Permissão", "Esta aplicação precisa ser executada como Administrador para funcionar corretamente.")
            return
            
        self.optimize_button.configure(state="disabled", text="Otimizando...")
        self.progress_bar.set(0)
        
        # Cria e inicia a thread
        thread = threading.Thread(target=self.run_optimization)
        thread.start()

    def run_optimization(self):
        """Executa as tarefas de otimização e atualiza a interface."""
        tasks_to_run = []
        if self.vars["fazer_backup"].get() and self.backup_path.get():
            tasks_to_run.append(("backup", lambda: backend.criar_backup(self.backup_path.get())))
        if self.vars["limpar_temp"].get():
            tasks_to_run.append(("temp", backend.limpar_arquivos_temporarios))
        if self.vars["esvaziar_lixeira"].get():
            tasks_to_run.append(("lixeira", backend.esvaziar_lixeira))
        if self.vars["limpar_prefetch"].get():
            tasks_to_run.append(("prefetch", backend.limpar_prefetch))

        if not tasks_to_run:
            self.status_label.configure(text="Nenhuma tarefa selecionada.")
            self.optimize_button.configure(state="normal", text="OTIMIZAR AGORA")
            return

        summary = []
        total_tasks = len(tasks_to_run)
        
        for i, (name, task_func) in enumerate(tasks_to_run):
            self.status_label.configure(text=f"Executando: {name}...")
            result = task_func()
            summary.append(result)
            progress = (i + 1) / total_tasks
            self.progress_bar.set(progress)

        # --- Finalização ---
        self.status_label.configure(text="Otimização Concluída!")
        self.optimize_button.configure(state="normal", text="OTIMIZAR AGORA")
        
        # Exibir Resumo
        summary_text = "Resumo da Otimização:\n\n" + "\n".join(f"- {s}" for s in summary)
        messagebox.showinfo("Otimização Concluída", summary_text)

        # Pergunta para reiniciar
        if messagebox.askyesno("Reiniciar Computador", "Deseja reiniciar o computador agora para aplicar todas as melhorias?"):
            os.system("shutdown /r /t 1")
        
if __name__ == "__main__":
    app = App()
    app.mainloop()