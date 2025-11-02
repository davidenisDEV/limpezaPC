import customtkinter as ctk
from tkinter import messagebox
import backend
import threading
import webbrowser
from tkinter import filedialog
import psutil
import os
import sys # Para argumentos de linha de comando

try:
    from plyer import notification # Para notificações pop-up
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False
    print("Aviso: 'plyer' não está instalado. As notificações do Guardião do PC não funcionarão.")

# --- ADICIONADO PARA CORRIGIR O ERRO EM check_guardian_task_status ---
try:
    from win32com.client import Dispatch
except ImportError:
    print("Aviso: 'pywin32' não está instalado. A verificação do Guardião pode falhar.")
# --- FIM DA ADIÇÃO ---

# --- Configurações da Janela ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# --- Função de notificação (wrapper para plyer) ---
def show_notification(title, message):
# ... (existing code) ...
    if PLYER_AVAILABLE:
        notification.notify(
# ... (existing code) ...
            app_name="PC Clean-up By Denis",
            # app_icon="icone.ico", # Pode causar problemas de caminho em alguns sistemas
# ... (existing code) ...
        )
    else:
# ... (existing code) ...
        print(f"NOTIFICAÇÃO: {title} - {message}")
        # messagebox.showinfo(title, message) # Evitar messagebox em modo guardian para não travar


# --- CLASSE PRINCIPAL DA APLICAÇÃO ---
class App(ctk.CTk):
# ... (existing code) ...
    def __init__(self):
        super().__init__()
# ... (existing code) ...
        if "--guardian-mode" in sys.argv:
            self.run_guardian_mode()
# ... (existing code) ...
        
        # --- Configuração Normal da GUI (se não estiver em modo guardião) ---
# ... (existing code) ...
        self.geometry("800x600")
        self.resizable(True, True)
# ... (existing code) ...
        self.vars = {
            "limpar_temp": ctk.BooleanVar(value=True),
# ... (existing code) ...
            "limpar_navegadores": ctk.BooleanVar(value=True), 
            "ativar_guardiao": ctk.BooleanVar(value=False), # NOVA: para ativar/desativar o Guardião
# ... (existing code) ...
        self.backup_path = ctk.StringVar(value="")
        
        self.cpu_usage_var = ctk.StringVar(value="Carregando...")
# ... (existing code) ...
        self.disk_usage_var = ctk.StringVar(value="Carregando...")

        # --- Criação das Abas ---
# ... (existing code) ...
        self.tabview.pack(padx=20, pady=20, fill="both", expand=True)

        self.tabview.add("Otimização")
# ... (existing code) ...
        self.tabview.add("Agendador (Em Breve)") 
        
        self.tabview.tab("Otimização").grid_columnconfigure(0, weight=1)
# ... (existing code) ...
        self.tabview.tab("Dashboard").grid_columnconfigure(0, weight=1)


        # --- CONTEÚDO DA ABA 'OTIMIZAÇÃO' ---
# ... (existing code) ...

        # --- CONTEÚDO DA ABA 'DASHBOARD' ---
        self.create_dashboard_tab()
# ... (existing code) ...
        # --- Botões Inferiores (Comum a todas as abas) ---
        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
# ... (existing code) ...
        self.bottom_frame.grid_columnconfigure((0, 1), weight=1)

        self.settings_button = ctk.CTkButton(self.bottom_frame, text="Configurações", command=self.open_settings_window)
# ... (existing code) ...
        self.settings_button.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.support_button = ctk.CTkButton(self.bottom_frame, text="Suporte", command=lambda: webbrowser.open("mailto:tripy0112@gmail.com"))
# ... (existing code) ...
        self.support_button.grid(row=0, column=1, padx=(5, 0), sticky="ew")
        
        self.settings_window = None
# ... (existing code) ...
        self.update_dashboard_metrics() 

    # --- NOVO: Função para o Modo Guardião (executado quando iniciado com --guardian-mode) ---
# ... (existing code) ...
    def run_guardian_mode(self):
        """
# ... (existing code) ...
        Esta função não exibe a GUI principal.
        """
        if not backend.is_admin():
# ... (existing code) ...
            sys.exit() # Sai do aplicativo se não for admin
            
        print("PC Clean-up: Iniciando no modo Guardião.")
# ... (existing code) ...
        # Alerta de Espaço em Disco
        alert_message = backend.verificar_espaco_em_disco()
# ... (existing code) ...
            show_notification("Alerta de Disco Cheio", alert_message)
            
        # Adicionar mais verificações proativas aqui no futuro (ex: programas na inicialização)
# ... (existing code) ...
            
        print("PC Clean-up: Guardião do PC finalizado. Dormindo...")
        sys.exit() # Sai do aplicativo após as verificações
# ... (existing code) ...
    # --- Resto das funções da classe App (create_optimization_tab, create_dashboard_tab, etc.) ---
    def create_optimization_tab(self):
# ... (existing code) ...
        self.status_label = ctk.CTkLabel(optimization_frame, text="Pronto para otimizar.", font=ctk.CTkFont(size=12))
        self.status_label.grid(row=3, column=0, columnspan=2, padx=20, pady=(0, 20))

    def create_dashboard_tab(self):
# ... (existing code) ...
        ctk.CTkLabel(dashboard_frame, text="*Dados atualizados a cada 3 segundos", font=ctk.CTkFont(size=10, slant="italic")).grid(row=4, column=0, pady=(10,0))

    def update_dashboard_metrics(self):
# ... (existing code) ...
            self.disk_usage_var.set(f"Erro: {e}")

        self.after(3000, self.update_dashboard_metrics)

    def open_settings_window(self):
# ... (existing code) ...
            # Carregar o estado atual do agendador ao abrir configurações
            self.check_guardian_task_status()
# ... (existing code) ...
            uninstall_button = ctk.CTkButton(advanced_frame, text="Abrir Painel para Desinstalar Programas", command=backend.abrir_painel_desinstalar)
            uninstall_button.pack(padx=10, pady=5, fill="x")
            
        else:
# ... (existing code) ...
            self.settings_window.focus()

    def check_guardian_task_status(self):
# ... (existing code) ...
        """Verifica se a tarefa do Guardião existe no Agendador de Tarefas do Windows."""
        try:
            # A importação do Dispatch agora está no topo do arquivo
            scheduler = Dispatch('Schedule.Service')
            scheduler.Connect()
            root_folder = scheduler.GetFolder('\\')
            task = root_folder.GetTask("PC Clean-up By Denis - Guardião do PC")
            self.vars["ativar_guardiao"].set(task is not None)
        except Exception:
            self.vars["ativar_guardiao"].set(False) # Se der erro ou a tarefa não existir, assume desativado

    def toggle_guardian_mode(self):
# ... (existing code) ...
        result_message = backend.setup_guardian_startup_task(enable)
        messagebox.showinfo("Guardião do PC", result_message)

    def select_backup_path(self):
# ... (existing code) ...
        if path:
            self.backup_path.set(path)

    def start_optimization_thread(self):
# ... (existing code) ...
        thread = threading.Thread(target=self.run_optimization)
        thread.start()

    def run_optimization(self):
# ... (existing code) ...
        if self.vars["limpar_navegadores"].get(): 
            tasks_to_run.append(("navegadores", backend.limpar_navegadores)) 

        if not tasks_to_run:
# ... (existing code) ...
            self.optimize_button.configure(state="normal", text="OTIMIZAR AGORA")
            return

        summary = []
# ... (existing code) ...
        total_tasks = len(tasks_to_run)
        
        for i, (name, task_func) in enumerate(tasks_to_run):
# ... (existing code) ...
            result = task_func()
            summary.append(result)
# ... (existing code) ...
            self.progress_bar.set(progress)

        self.status_label.configure(text="Otimização Concluída!")
# ... (existing code) ...
        self.optimize_button.configure(state="normal", text="OTIMIZAR AGORA")
        
        summary_text = "Resumo da Otimização:\n\n" + "\n".join(f"- {s}" for s in summary)
        
        # --- NOVO: Gerar o relatório TXT ---
        report_result = backend.generate_report_txt()
        summary_text += f"\n\n{report_result}" # Adiciona o status do relatório ao pop-up

        messagebox.showinfo("Otimização Concluída", summary_text)

        if messagebox.askyesno("Reiniciar Computador", "Deseja reiniciar o computador agora para aplicar todas as melhorias?"):
# ... (existing code) ...
            os.system("shutdown /r /t 1")
        
if __name__ == "__main__":
# ... (existing code) ...
    if "--guardian-mode" not in sys.argv: # Só inicia o mainloop se não for modo guardião
        app.mainloop()
