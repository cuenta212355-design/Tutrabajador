@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul
title Panel Web - Pesca Automatica
cd /d "%~dp0"

:: Aviso si se esta corriendo como Administrador: Python instalado
:: desde la Microsoft Store (alias de ejecucion) NO funciona en modo
:: elevado por una restriccion de seguridad de Windows, aunque
:: funcione perfecto en modo normal.
net session >nul 2>&1
if not errorlevel 1 (
    echo.
    echo   ══════════════════════════════════════════════════════
    echo    [AVISO] Estas corriendo esto como Administrador.
    echo    Si tu Python es de la Microsoft Store, Windows bloquea
    echo    su alias en modo elevado y "python" no se va a encontrar.
    echo    Recomendado: cerra esta ventana y hace doble clic en
    echo    Panel_Web.bat SIN "Ejecutar como administrador".
    echo   ══════════════════════════════════════════════════════
    echo.
)

set "PYEXE="
where python >nul 2>&1
if not errorlevel 1 set "PYEXE=python"

if not defined PYEXE (
    where py >nul 2>&1
    if not errorlevel 1 set "PYEXE=py"
)

if not defined PYEXE (
    echo.
    echo   [ERROR] No se encontro Python en el PATH del sistema.
    echo   Instala Python desde https://www.python.org/downloads/
    echo   ^(tildando "Add python.exe to PATH"^) o desde la Microsoft Store.
    echo.
    pause
    exit /b 1
)

echo.
echo   Abriendo el panel de control en tu navegador...
echo   (dejá esta ventana abierta mientras uses el panel)
echo.

%PYEXE% panel_server.py
pause
