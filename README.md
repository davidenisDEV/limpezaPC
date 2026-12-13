# PC Clean-up 2.0  /  David Denis

**Windows desktop utility for live resource monitoring, selective cleanup and Microsoft Defender checks.** Built with Python, Tk and psutil. The interface is in Brazilian Portuguese.

## Como abrir no Windows 10 ou 11

1. Baixe o [ZIP do projeto](https://github.com/davidenisDEV/limpezaPC/archive/refs/heads/main.zip) e use **Extrair tudo**.
2. Use [Python 3.12 para Windows](https://www.python.org/downloads/windows/) com Tcl/Tk e o launcher. O programa requer Python 3.11 ou superior.
3. Abra **Abrir.bat** sem privilégios de administrador. Na primeira execução, o arquivo cria um ambiente isolado em .venv e baixa psutil. Aguarde a instalação.

Para criar o executável local, abra **Gerar-EXE.bat** no Windows com Python 3.12. Ele instala PyInstaller, roda os testes e gera **dist/PC-Cleanup.exe**. O executável é independente do Python instalado e não possui assinatura digital.

## Central

| Área | O que você controla |
| --- | --- |
| Visão geral | CPU, memória, disco do perfil, tráfego agregado e os cinco processos com maior uso de RAM. As barras guardam até 90 segundos de amostras. |
| Processos | Pesquisa por nome ou PID, memória residente e estado. O encerramento de processos fica com o Gerenciador de Tarefas. |
| Limpeza | Prévia de temporários, seleção individual ou em lote e confirmação com tamanho total. |
| Aplicativos | Inventário do registro por tamanho estimado e atalho para desinstalação nativa. A lista pode ser parcial e não mede frequência de uso. |
| Segurança | Estado e alertas ativos do Microsoft Defender, verificação rápida e SHA-256 de arquivo local para comparação manual. |
| Ferramentas | Backup ZIP, relatório da sessão, inicialização, armazenamento e Gerenciador de Tarefas com elevação via UAC. |

## Limites e cuidados

- A exclusão é **permanente**. Se necessário, faça backup antes. A ferramenta só considera arquivos .tmp e .temp diretamente em %LOCALAPPDATA%\Temp com criação e alteração há pelo menos sete dias no Windows. Um temporário antigo ainda pode ser necessário.
- A limpeza ignora links, subpastas e arquivos de sistema, ocultos ou somente leitura. Revalida os metadados antes da exclusão e bloqueia a operação em modo elevado. Não remove Prefetch, caches de navegador, arquivos pessoais ou conteúdo da Lixeira por rotina.
- A verificação depende do Defender, das permissões e das políticas do computador. O próprio Defender pode tomar medidas automáticas conforme configurado. Um hash isolado não determina se um arquivo é malicioso.
- Backup ZIP sem criptografia. Escolha um arquivo novo fora da origem. Links e pastas vazias não entram no ZIP. Confira o resultado e descarte arquivos incompletos após falhas.
- O relatório pode incluir caminhos locais e nomes de ameaças. Revise antes de compartilhar.
- Esta versão não agenda limpezas nem reinicia o PC. Tarefas existentes da versão anterior não são removidas. Confira o Agendador de Tarefas se usava o Guardião.

## Desenvolvimento

Use `python -m pip install -r requirements.txt`, `python -m unittest -v` e `python main.py`. O teste gráfico requer uma sessão com tela. Os testes usam diretórios temporários isolados e não disparam verificações do antivírus.

[Portfólio](https://master-wbcr.vercel.app/) · [LinkedIn](https://www.linkedin.com/in/daviddenisdev/)
