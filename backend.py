# backend.py
import os
import shutil
import subprocess
import glob
import winshell
import ctypes

def is_admin():
    """Verifica se o script está rodando com privilégios de administrador."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def limpar_arquivos_temporarios():
    """Limpa as pastas de arquivos temporários do usuário e do Windows."""
    temp_folders = [os.environ.get('TEMP'), os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'), 'Temp')]
    deleted_files_count = 0
    for folder in temp_folders:
        if not os.path.isdir(folder):
            continue
        for item in glob.glob(os.path.join(folder, '*')):
            try:
                if os.path.isfile(item) or os.path.islink(item):
                    os.unlink(item)
                    deleted_files_count += 1
                elif os.path.isdir(item):
                    shutil.rmtree(item)
                    deleted_files_count += 1
            except Exception:
                continue
    return f"Arquivos temporários: {deleted_files_count} itens removidos."

def esvaziar_lixeira():
    """Esvazia a lixeira do Windows."""
    try:
        winshell.recycle_bin().empty(confirm=False, show_progress=False, sound=False)
        return "Lixeira: Esvaziada com sucesso."
    except Exception:
        return "Lixeira: Nao foi possivel esvaziar."

def limpar_prefetch():
    """Limpa a pasta Prefetch do Windows (requer admin)."""
    prefetch_folder = os.path.join(os.environ.get('SystemRoot', 'C:\\Windows'), 'Prefetch')
    deleted_files_count = 0
    if not os.path.isdir(prefetch_folder):
        return "Prefetch: Pasta nao encontrada."
        
    for item in glob.glob(os.path.join(prefetch_folder, '*')):
        try:
            if os.path.isfile(item):
                os.unlink(item)
                deleted_files_count += 1
        except Exception:
            continue
    return f"Arquivos Prefetch: {deleted_files_count} itens removidos."

def criar_backup(pasta_origem, pasta_destino_base="C:\\"):
    """Cria um backup de uma pasta selecionada."""
    if not os.path.isdir(pasta_origem):
        return "Backup: A pasta de origem nao existe."
    
    try:
        nome_pasta = os.path.basename(pasta_origem)
        destino = os.path.join(pasta_destino_base, f"Backup_{nome_pasta}")
        
        # Se o backup já existe, remove o antigo para criar um novo
        if os.path.exists(destino):
            shutil.rmtree(destino)
            
        shutil.copytree(pasta_origem, destino)
        return f"Backup: Criado com sucesso em {destino}"
    except Exception as e:
        return f"Backup: Falha ao criar. Erro: {e}"

def abrir_painel_desinstalar():
    """Abre o painel de 'Programas e Recursos'."""
    try:
        subprocess.run(['control', 'appwiz.cpl'], check=True)
    except Exception:
        pass # Nao precisa retornar mensagem, apenas executa