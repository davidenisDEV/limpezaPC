# backend.py
import os
import shutil
import subprocess
import glob
import winshell
import ctypes
import psutil # Para o Dashboard, adicionei aqui
import datetime # Adicionado para o log
import sys # Adicionado para o Guardião

# --- INÍCIO: Sistema de Log para Relatório TXT ---

# Lista interna para armazenar as entradas de log da sessão
_log_entries = []

def log_action(action_type, description, result):
    """
    Adiciona uma entrada ao log interno da sessão de limpeza.
    """
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    _log_entries.append(f"[{timestamp}] {action_type}: {description} -> {result}")

def generate_report_txt():
    """
    Gera um arquivo TXT detalhando as ações de limpeza da sessão.
    Salva o relatório em C:\PC_Cleanup_Reports\
    Retorna o caminho do arquivo gerado ou uma mensagem de erro.
    """
    if not _log_entries:
        return "Nenhuma ação de limpeza foi executada para gerar o relatório."

    try:
        # Salva em uma pasta na raiz do C:, como solicitado,
        # mas de forma organizada para evitar poluir o C:
        report_dir = "C:\\PC_Cleanup_Reports"
        if not os.path.exists(report_dir):
            os.makedirs(report_dir) # Cria a pasta se não existir

        timestamp_file = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        report_filename = f"PC_Cleanup_Relatorio_{timestamp_file}.txt"
        report_path = os.path.join(report_dir, report_filename)

        with open(report_path, "w", encoding="utf-8") as f:
            f.write(f"RELATÓRIO DE OTIMIZAÇÃO - PC Clean-up By Denis\n")
            f.write(f"Data e Hora da Geração: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"---------------------------------------------------\n\n")
            f.write(f"Resumo das Ações de Limpeza:\n\n")
            
            for entry in _log_entries:
                f.write(f"{entry}\n")
            
            f.write(f"\n---------------------------------------------------\n")
            f.write(f"Relatório gerado automaticamente pelo PC Clean-up By Denis.\n")

        # Limpa as entradas de log após gerar o relatório
        _log_entries.clear() 
        return f"Relatório gerado com sucesso em: {report_path}"

    except Exception as e:
        _log_entries.clear() # Limpa mesmo em caso de erro
        return f"Erro ao gerar relatório: {e}. Verifique as permissões de escrita em C:."

# --- FIM: Sistema de Log para Relatório TXT ---


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def limpar_arquivos_temporarios():
    temp_folders = [os.environ.get('TEMP'), os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'), 'Temp')]
    deleted_items = 0
    total_size_mb = 0

    for folder in temp_folders:
        if not os.path.isdir(folder):
            continue
        for item in glob.glob(os.path.join(folder, '*')):
            try:
                if os.path.isfile(item) or os.path.islink(item):
                    item_size = os.path.getsize(item)
                    os.unlink(item)
                    deleted_items += 1
                    total_size_mb += item_size
                elif os.path.isdir(item):
                    # Calcula o tamanho da pasta antes de removê-la
                    dir_size = 0
                    for path, dirs, files in os.walk(item):
                        for f in files:
                            fp = os.path.join(path, f)
                            dir_size += os.path.getsize(fp)
                    
                    shutil.rmtree(item)
                    deleted_items += 1
                    total_size_mb += dir_size
            except Exception as e:
                log_action("Erro Limpeza", f"Não foi possível remover o item {item}", str(e))
                continue
    
    result_msg = f"{deleted_items} itens removidos, {total_size_mb / (1024*1024):.2f} MB liberados."
    log_action("Limpeza", "Arquivos temporários (Temp e %TEMP%)", result_msg)
    return f"Arquivos temporários: {result_msg}"

def esvaziar_lixeira():
    try:
        before_size_bytes = 0
        # Tenta calcular o tamanho. Pode falhar se a lixeira estiver corrompida.
        try:
            before_size_bytes = sum(f.stat().st_size for f in winshell.recycle_bin() if f.is_file())
        except Exception:
            pass # Continua para a limpeza mesmo se o cálculo falhar
            
        winshell.recycle_bin().empty(confirm=False, show_progress=False, sound=False)
        result_msg = f"Esvaziada com sucesso, {before_size_bytes / (1024*1024):.2f} MB liberados."
        log_action("Limpeza", "Lixeira", result_msg)
        return f"Lixeira: {result_msg}"
    except Exception as e:
        result_msg = f"Nao foi possivel esvaziar. Erro: {e}"
        log_action("Erro Limpeza", "Lixeira", result_msg)
        return f"Lixeira: {result_msg}"

def limpar_prefetch():
    prefetch_folder = os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'), 'Prefetch')
    deleted_items = 0
    total_size_mb = 0
    if not os.path.isdir(prefetch_folder):
        result_msg = "Pasta nao encontrada."
        log_action("Limpeza", "Arquivos Prefetch", result_msg)
        return f"Prefetch: {result_msg}"
        
    for item in glob.glob(os.path.join(prefetch_folder, '*')):
        try:
            if os.path.isfile(item):
                item_size = os.path.getsize(item)
                os.unlink(item)
                deleted_items += 1
                total_size_mb += item_size
        except Exception as e:
            log_action("Erro Limpeza", f"Não foi possível remover o item {item} do Prefetch", str(e))
            continue
    result_msg = f"{deleted_items} itens removidos, {total_size_mb / (1024*1024):.2f} MB liberados."
    log_action("Limpeza", "Arquivos Prefetch", result_msg)
    return f"Arquivos Prefetch: {result_msg}"

def criar_backup(pasta_origem, pasta_destino_base="C:\\"):
    if not os.path.isdir(pasta_origem):
        result_msg = "A pasta de origem nao existe."
        log_action("Backup", f"Tentativa de backup de: {pasta_origem}", result_msg)
        return f"Backup: {result_msg}"
    
    try:
        nome_pasta = os.path.basename(pasta_origem)
        # Adiciona carimbo de data/hora para evitar sobreposição
        timestamp_backup = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        destino = os.path.join(pasta_destino_base, f"PC_Cleanup_Backup_{nome_pasta}_{timestamp_backup}")
        
        shutil.copytree(pasta_origem, destino)
        result_msg = f"Criado com sucesso em {destino}"
        log_action("Backup", f"Backup de: {pasta_origem}", result_msg)
        return f"Backup: {result_msg}"
    except Exception as e:
        result_msg = f"Falha ao criar. Erro: {e}"
        log_action("Erro Backup", f"Backup de: {pasta_origem}", result_msg)
        return f"Backup: {result_msg}"

def abrir_painel_desinstalar():
    try:
        subprocess.run(['control', 'appwiz.cpl'], check=True)
    except Exception:
        pass 

# --- FUNÇÃO: Limpeza de Navegadores ---
def limpar_navegadores():
    browsers_cleaned_count = 0
    total_cleaned_size = 0
    
    # Lista de navegadores e seus caminhos de cache
    browser_paths = {
        "Chrome": os.path.join(os.environ["LOCALAPPDATA"], "Google", "Chrome", "User Data", "Default", "Cache"),
        "Firefox": os.path.join(os.environ["LOCALAPPDATA"], "Mozilla", "Firefox", "Profiles"), 
        "Edge": os.path.join(os.environ["LOCALAPPDATA"], "Microsoft", "Edge", "User Data", "Default", "Cache"),
        "Brave": os.path.join(os.environ["LOCALAPPDATA"], "BraveSoftware", "Brave-Browser", "User Data", "Default", "Cache"),
    }

    # Lógica para encontrar perfis do Firefox
    if os.path.isdir(browser_paths["Firefox"]):
        profiles_path = browser_paths["Firefox"]
        # Remove a entrada genérica, vamos adicionar as específicas
        del browser_paths["Firefox"] 
        for profile_folder in glob.glob(os.path.join(profiles_path, "*")):
            # O cache principal do Firefox fica em cache2/entries
            cache_path = os.path.join(profile_folder, "cache2", "entries")
            if os.path.isdir(cache_path):
                # Usa um nome único para o perfil
                browser_paths[f"Firefox_Profile_{os.path.basename(profile_folder)}"] = cache_path

    # Itera e limpa os caminhos de cache
    for browser, path in browser_paths.items():
        if os.path.isdir(path):
            try:
                # Calcula o tamanho da pasta antes de apagar
                size_before = 0
                for path_root, dirs, files in os.walk(path):
                    for f in files:
                        fp = os.path.join(path_root, f)
                        size_before += os.path.getsize(fp)
                
                shutil.rmtree(path)
                os.makedirs(path) # Recria a pasta de cache vazia
                browsers_cleaned_count += 1
                total_cleaned_size += size_before
                log_action("Limpeza", f"Cache do navegador {browser}", f"{size_before / (1024*1024):.2f} MB liberados.")
            except Exception as e:
                # Se o navegador estiver aberto, a remoção falhará
                log_action("Erro Limpeza", f"Cache do navegador {browser}", f"Erro: {e} (O navegador pode estar aberto)")
                pass 
    
    result_msg = f"{browsers_cleaned_count} perfis de navegadores limpos, {total_cleaned_size / (1024*1024):.2f} MB liberados."
    log_action("Resumo Limpeza", "Cache de Navegadores", result_msg)
    return f"Navegadores: {result_msg}"

# --- FUTURA FUNÇÃO: Agendador de Tarefas (apenas placeholder por enquanto) ---
def agendar_limpeza():
    return "Agendador: Funcionalidade em desenvolvimento."


# --- FUNÇÃO para obter métricas do sistema (já usada no main, mas pode ter lógica aqui) ---
def obter_metricas_sistema():
    cpu_percent = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage('C:/')
    
    return {
        "cpu": f"{cpu_percent}%",
        "ram": f"{ram.percent}% ({ram.used / (1024**3):.1f}GB / {ram.total / (1024**3):.1f}GB)",
        "disk_c": f"{disk.percent}% ({disk.used / (1024**3):.1f}GB / {disk.total / (1024**3):.1f}GB)"
    }
    
    
# --- Guardião do PC: Lógica de Verificação de Disco ---
def verificar_espaco_em_disco(threshold_percent=90):
    """
    Verifica o espaço em disco da unidade C: e retorna um alerta se estiver acima do limite.
    Retorna uma string de alerta ou None se tudo estiver OK.
    """
    try:
        disk = psutil.disk_usage('C:/')
        if disk.percent >= threshold_percent:
            return f"ALERTA: O disco C: está com {disk.percent}% de ocupação. Considere uma limpeza para melhorar o desempenho. Espaço livre: {disk.free / (1024**3):.1f} GB."
        return None # Tudo OK
    except Exception as e:
        return f"Erro ao verificar espaço em disco: {e}"

# --- Guardião do PC: Funções para Agendar no Windows ---
def setup_guardian_startup_task(enable=True):
    """
    Cria ou desabilita uma tarefa no Agendador de Tarefas do Windows para iniciar o Guardião.
    A tarefa irá executar o .exe do seu aplicativo com um argumento específico para o modo Guardião.
    """
    task_name = "PC Clean-up By Denis - Guardião do PC"
    
    executable_path = ""
    if getattr(sys, 'frozen', False): # Se estiver rodando como EXE empacotado
        executable_path = sys.executable
    else: # Se estiver rodando como script python
        # No modo de desenvolvimento, isso aponta para o python.exe.
        # A tarefa só funcionará corretamente quando chamada pelo .exe compilado.
        executable_path = sys.executable 
        # Para testes de desenvolvimento, você pode querer forçar o caminho do python.exe
        # e o main.py, mas para produção, sys.executable é o correto.
        pass

    # Adicionamos um argumento para que o app saiba que está no modo guardião
    arguments = " --guardian-mode"

    try:
        # Importa as bibliotecas do pywin32 aqui para evitar erros se não estiverem presentes
        # (embora agora sejam dependências)
        from win32com.client import Dispatch
        
        scheduler = Dispatch('Schedule.Service')
        scheduler.Connect()
        root_folder = scheduler.GetFolder('\\')

        if enable:
            # Tenta remover a tarefa antiga se existir
            try:
                root_folder.DeleteTask(task_name, 0)
            except:
                pass # Ignora se a tarefa não existir

            task_definition = scheduler.NewTask(0)
            task_definition.RegistrationInfo.Description = "Monitoramento proativo do PC Clean-up By Denis"
            task_definition.Settings.Enabled = True
            task_definition.Settings.Hidden = False # Mostrar no Agendador de Tarefas
            task_definition.Settings.RunOnlyIfLoggedOn = True
            task_definition.Settings.StopIfGoingOnBatteries = False
            task_definition.Settings.StartWhenAvailable = True

            # Gatilho: ao fazer logon
            start_trigger = task_definition.Triggers.Create(9) # TASK_TRIGGER_LOGON
            start_trigger.Id = "LogonTrigger"

            # Ação: executar o programa
            action = task_definition.Actions.Create(0) # TASK_ACTION_EXEC
            action.Path = executable_path
            action.Arguments = arguments
            
            # Define para rodar com os maiores privilégios (Administrador)
            task_definition.Principal.RunLevel = 1 # 1 = LUA (HighestAvailable)

            root_folder.RegisterTaskDefinition(
                task_name,
                task_definition,
                6,  # TASK_CREATE_OR_UPDATE
                '', # User (empty means current user)
                '', # Password (empty means current user)
                3   # TASK_LOGON_INTERACTIVE_TOKEN (Run only when user is logged on)
            )
            return f"Guardião do PC: Ativado com sucesso. Verificará o disco ao iniciar o Windows."
        else:
            try:
                root_folder.DeleteTask(task_name, 0)
                return "Guardião do PC: Desativado com sucesso."
            except Exception as e:
                return f"Guardião do PC: Nao foi possível desativar (talvez não estivesse ativo). Erro: {e}"
    except ImportError:
        return "Erro: A biblioteca 'pywin32' não foi encontrada. O agendamento não pode ser configurado."
    except Exception as e:
        return f"Guardião do PC: Erro ao configurar no Agendador de Tarefas do Windows: {e}. Verifique se está executando como Administrador."
