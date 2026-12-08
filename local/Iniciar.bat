@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Pesca Automatica PRO
color 0B
cd /d "%~dp0"
set "PYEXE="

:MENU
cls
echo.
echo   ══════════════════════════════════════════════════════
echo            P E S C A   A U T O M A T I C A   P R O
echo   ══════════════════════════════════════════════════════
echo.
echo    Carpeta del proyecto:
echo    %cd%
echo.
echo   ──────────────────────────────────────────────────────
echo    [1] Iniciar bot de pesca        (main.py)
echo    [2] Calibrar region y colores   (calibrate.py)
echo    [3] Instalar / reparar dependencias
echo    [4] Ver estado de dependencias
echo    [5] Abrir Panel Web (interfaz hacker)
echo    [6] Salir
echo   ──────────────────────────────────────────────────────
echo.
set /p opcion="   Elegi una opcion (1-6) y presiona Enter: "

if "%opcion%"=="1" goto INICIAR
if "%opcion%"=="2" goto CALIBRAR
if "%opcion%"=="3" goto INSTALAR
if "%opcion%"=="4" goto ESTADO
if "%opcion%"=="5" goto PANELWEB
if "%opcion%"=="6" goto SALIR

echo.
echo   Opcion invalida. Intenta de nuevo.
timeout /t 2 >nul
goto MENU

:CHECK_PYTHON
:: Aviso si se esta corriendo como Administrador: si tu Python es de
:: la Microsoft Store, Windows bloquea su alias en modo elevado por
:: seguridad, y "python" deja de encontrarse aunque funcione perfecto
:: en modo normal (doble clic sin "Ejecutar como administrador").
net session >nul 2>&1
if not errorlevel 1 (
    echo.
    echo   [AVISO] Estas corriendo esto como Administrador. Si tu
    echo   Python es de la Microsoft Store, puede que no se detecte
    echo   por una restriccion de seguridad de Windows. Si falla,
    echo   cerra esta ventana y abrila SIN "Ejecutar como administrador".
    echo.
)

if defined PYEXE exit /b 0

where python >nul 2>&1
if not errorlevel 1 (
    set "PYEXE=python"
    exit /b 0
)

where py >nul 2>&1
if not errorlevel 1 (
    set "PYEXE=py"
    exit /b 0
)

echo.
echo   ══════════════════════════════════════════════════════
echo    [ERROR] No se encontro Python en el PATH del sistema.
echo   ══════════════════════════════════════════════════════
echo.
echo    Instala Python desde https://www.python.org/downloads/
echo    o desde la Microsoft Store, y asegurate de tildar la
echo    opcion "Add python.exe to PATH" durante la instalacion.
echo.
pause
goto MENU

:INICIAR
call :CHECK_PYTHON
call :ASEGURAR_DEPENDENCIAS
cls
echo.
echo   ══════════════════════════════════════════════════════
echo    Iniciando el bot de pesca...
echo    Controles dentro del bot:  F6 = activar/desactivar
echo                                F7 = salir
echo   ══════════════════════════════════════════════════════
echo.
%PYEXE% main.py
echo.
echo   ──────────────────────────────────────────────────────
echo    El bot se cerro. Presiona una tecla para volver al menu.
echo   ──────────────────────────────────────────────────────
pause >nul
goto MENU

:CALIBRAR
call :CHECK_PYTHON
call :ASEGURAR_DEPENDENCIAS
cls
echo.
echo   ══════════════════════════════════════════════════════
echo    Herramienta de calibracion
echo    1) Dibuja con el mouse un rectangulo sobre TODA la
echo       barra de pesca (arriba a abajo, con margen).
echo    2) Ajusta los sliders verde/rojo hasta que cada
echo       mascara muestre solo su color.
echo    3) Presiona "g" en la ventana para guardar.
echo   ══════════════════════════════════════════════════════
echo.
%PYEXE% calibrate.py
echo.
echo   ──────────────────────────────────────────────────────
echo    Calibracion finalizada. Presiona una tecla para volver.
echo   ──────────────────────────────────────────────────────
pause >nul
goto MENU

:ASEGURAR_DEPENDENCIAS
:: Revisa en silencio, en ESTE interprete, si falta algun paquete
:: requerido antes de arrancar main.py o calibrate.py. Si falta algo
:: lo instala automaticamente; si ya esta todo, no hace nada (no
:: pierde tiempo reinstalando de mas).
%PYEXE% -c "import mss" >nul 2>&1
if errorlevel 1 set "FALTA_DEPS=1"
%PYEXE% -c "import cv2" >nul 2>&1
if errorlevel 1 set "FALTA_DEPS=1"
%PYEXE% -c "import numpy" >nul 2>&1
if errorlevel 1 set "FALTA_DEPS=1"
%PYEXE% -c "import keyboard" >nul 2>&1
if errorlevel 1 set "FALTA_DEPS=1"
if defined FALTA_DEPS (
    echo.
    echo   Faltan dependencias, instalando automaticamente...
    %PYEXE% -m pip install -r requirements.txt
    set "FALTA_DEPS="
)
exit /b 0

:INSTALAR
call :CHECK_PYTHON
cls
echo.
echo   ══════════════════════════════════════════════════════
echo    Instalando / actualizando dependencias necesarias...
echo   ══════════════════════════════════════════════════════
echo.
%PYEXE% -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo   [AVISO] Hubo algun problema instalando dependencias.
    echo   Revisa el mensaje de error de arriba.
) else (
    echo.
    echo   [OK] Dependencias instaladas / verificadas correctamente.
)
echo.
pause
goto MENU

:ESTADO
call :CHECK_PYTHON
cls
echo.
echo   ══════════════════════════════════════════════════════
echo    Estado actual de las dependencias
echo   ══════════════════════════════════════════════════════
echo.
%PYEXE% -m pip list 2>nul | findstr /I "mss opencv numpy keyboard"
echo.
echo   ──────────────────────────────────────────────────────
echo    Si falta alguna, elegi la opcion [3] del menu para
echo    instalarla.
echo   ──────────────────────────────────────────────────────
echo.
pause
goto MENU

:PANELWEB
call :CHECK_PYTHON
cls
echo.
echo   ══════════════════════════════════════════════════════
echo    Abriendo el Panel Web (interfaz hacker) en el navegador...
echo    Deja esta ventana abierta mientras uses el panel.
echo   ══════════════════════════════════════════════════════
echo.
%PYEXE% panel_server.py
goto MENU

:SALIR
cls
echo.
echo   Gracias por usar Pesca Automatica PRO. Hasta la proxima!
echo.
timeout /t 2 >nul
exit /b 0
