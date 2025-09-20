@echo off
cls

:: ------------------------------------------------------------------
:: 1. VERIFICAR SE ESTÁ SENDO EXECUTADO COMO ADMINISTRADOR
:: ------------------------------------------------------------------
>nul 2>&1 "%SYSTEMROOT%\system32\cacls.exe" "%SYSTEMROOT%\system32\config\system"
if '%errorlevel%' NEQ '0' (
    echo.
    echo  ==============================================================
    echo   ERRO: Este script precisa ser executado como Administrador.
    echo  ==============================================================
    echo.
    echo   - Por favor, clique com o botao direito no arquivo .bat
    echo     e selecione "Executar como administrador".
    echo.
    pause
    exit
)

:: ------------------------------------------------------------------
:: 2. TELA DE CARREGAMENTO (LOADING)
:: ------------------------------------------------------------------
title Limpeza e Analise de PC
echo.
echo  Carregando o sistema de limpeza...
echo.
timeout /t 3 /nobreak > nul
cls

:: ------------------------------------------------------------------
:: MENU PRINCIPAL
:: ------------------------------------------------------------------
:menu
cls
echo  ==============================================================
echo                  FERRAMENTA DE LIMPEZA E ANALISE
echo  ==============================================================
echo.
echo   [1] Iniciar Limpeza Basica
echo   [2] Exibir Informacoes do Sistema
echo   [3] Analisar o Sistema (Alertas e Melhorias)
echo   [4] Sair
echo.
set /p opcao=" Escolha uma opcao: "

if "%opcao%"=="1" goto limpeza
if "%opcao%"=="2" goto info
if "%opcao%"=="3" goto analise
if "%opcao%"=="4" exit
goto menu

:: ------------------------------------------------------------------
:: SECAO DE LIMPEZA
:: ------------------------------------------------------------------
:limpeza
cls
echo  ==============================================================
echo                     INICIANDO LIMPEZA BASICA
echo  ==============================================================
echo.
echo  - Limpando arquivos temporarios...
del /f /s /q %TEMP%\*.*
echo  - Limpando cache de prefetch...
del /f /s /q C:\Windows\Prefetch\*.*
echo.
echo  ==============================================================
echo                  LIMPEZA CONCLUIDA!
echo  ==============================================================
echo.
pause
goto menu

:: ------------------------------------------------------------------
:: SECAO DE INFORMACOES DO SISTEMA
:: ------------------------------------------------------------------
:info
cls
echo  ==============================================================
echo                  INFORMACOES DO SISTEMA
echo  ==============================================================
echo.
systeminfo | findstr /B /C:"Nome do host" /C:"Nome do sistema operacional" /C:"Versao do sistema operacional" /C:"Fabricante do sistema" /C:"Processador(es)" /C:"Memoria fisica total"
echo.
echo  ==============================================================
echo.
pause
goto menu

:: ------------------------------------------------------------------
:: SECAO DE ANALISE DO SISTEMA
:: ------------------------------------------------------------------
:analise
cls
echo  ==============================================================
echo                   ANALISE DO SISTEMA
echo  ==============================================================
echo.

:: Analise de Espaco em Disco (Exemplo para o disco C:)
for /f "tokens=3" %%a in ('dir C:\ ^| find "livres"') do set espaco_livre_bytes=%%a
set /a espaco_livre_gb=%espaco_livre_bytes:~0,-10%

echo  [ANALISE] Espaco livre no disco C:: %espaco_livre_gb% GB
if %espaco_livre_gb% LSS 20 (
    echo  [ALERTA] Voce tem menos de 20 GB de espaco livre.
    echo           Considere liberar espaco em disco.
) else (
    echo  [OK] Espaco em disco parece adequado.
)
echo.

:: Analise de Memoria RAM (Exemplo simples)
for /f "tokens=2 delims==" %%a in ('wmic OS get TotalVisibleMemorySize /value') do set total_mem_kb=%%a
set /a total_mem_gb=%total_mem_kb%/1024/1024

echo  [ANALISE] Memoria RAM Total: %total_mem_gb% GB
if %total_mem_gb% LSS 4 (
    echo  [ALERTA] O sistema tem 4 GB de RAM ou menos.
    echo           Para um melhor desempenho, considere um upgrade.
) else (
    echo  [OK] A quantidade de memoria RAM e suficiente para tarefas basicas.
)

echo.
echo  ==============================================================
echo.
pause
goto menu