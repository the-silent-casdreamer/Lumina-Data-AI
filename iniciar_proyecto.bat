@echo off
setlocal EnableDelayedExpansion

:: ==========================================================
:: SISTEMA DE CONTROL - CIUDAD DON BOSCO
:: Optimizado para detectar y reutilizar venv existente
:: ==========================================================

:: 1. Ir a la carpeta del script
cd /d "%~dp0"

:: 2. VERIFICAR PYTHON GLOBAL
where python >nul 2>&1
if errorlevel 1 (
    where py >nul 2>&1
    if errorlevel 1 goto :ERROR_PYTHON
    set "SYS_PY=py"
) else (
    set "SYS_PY=python"
)

set "VENV_DIR=%~dp0venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "REQ_HASH_FILE=%VENV_DIR%\requirements.sha256"
set "RUN_PORT=8000"
set "PORT_FOUND=0"

:: 2.b Buscar un puerto libre entre 8000 y 8010
for /L %%P in (8000,1,8010) do (
    netstat -ano | findstr ":%%P " >nul 2>&1
    if errorlevel 1 (
        set "RUN_PORT=%%P"
        set "PORT_FOUND=1"
        goto :PORT_SELECTED
    )
)

echo [ERROR] No hay puertos libres entre 8000 y 8010.
goto :ERROR_PORT

:PORT_SELECTED
echo [INFO] Usando puerto %RUN_PORT%.

:: 3. USAR VENV EXISTENTE SI está bien
if exist "%VENV_PY%" (
    echo [INFO] Entorno virtual encontrado.
    "%VENV_PY%" -m pip --version >nul 2>&1
    if errorlevel 1 (
        echo [AVISO] venv corrupto o incompleto.
        goto :RECONSTRUIR
    )

    for /f "delims=" %%i in ('"%VENV_PY%" -c "import sys; print(sys.prefix)" 2^>nul') do set "ACTUAL_PREFIX=%%i"
    if /i "!ACTUAL_PREFIX!" neq "%VENV_DIR%" (
        echo [AVISO] venv apunta a otra ubicacion.
        goto :RECONSTRUIR
    )

    echo [INFO] Verificando dependencias del venv...
    "%VENV_PY%" -c "import django,pandas,google.genai" >nul 2>&1
    if errorlevel 1 (
        echo [AVISO] Faltan dependencias en el venv actual.
        goto :RECONSTRUIR
    )

    if exist "requirements.txt" (
        call :GET_REQ_HASH "requirements.txt" CURRENT_REQ_HASH
        if errorlevel 1 (
            echo [AVISO] No se pudo calcular el hash de requirements.txt.
            goto :RECONSTRUIR
        )

        if exist "%REQ_HASH_FILE%" (
            set /p "SAVED_REQ_HASH="<"%REQ_HASH_FILE%"
        )

        if /i not "!CURRENT_REQ_HASH!"=="!SAVED_REQ_HASH!" (
            echo [INFO] requirements.txt actualizado o hash faltante.
            goto :INSTALL_REQUIREMENTS
        )
    )

    echo [OK] Entorno virtual verificado y listo.
    goto :INICIAR_SERVIDOR
)

:INSTALL_REQUIREMENTS
echo [INFO] Instalando dependencias nuevas o actualizadas...
echo [AVISO] Este paso puede tardar varios minutos la primera vez.
"%VENV_PY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :ERROR_LIBS
if not exist "%VENV_DIR%" goto :RECONSTRUIR
if exist "requirements.txt" (
    call :GET_REQ_HASH "requirements.txt" CURRENT_REQ_HASH
    if not errorlevel 1 echo !CURRENT_REQ_HASH!>"%REQ_HASH_FILE%"
)

"%VENV_PY%" manage.py migrate
if errorlevel 1 goto :ERROR_MIGRATE

goto :INICIAR_SERVIDOR

:RECONSTRUIR
echo [INFO] Creando o actualizando el entorno virtual...
if exist "%VENV_DIR%" (
    rmdir /s /q "%VENV_DIR%"
)

"%SYS_PY%" -m venv "%VENV_DIR%"
if errorlevel 1 goto :ERROR_VENV

"%VENV_PY%" -m pip install --upgrade pip --quiet --disable-pip-version-check
if errorlevel 1 goto :ERROR_LIBS

echo [INFO] Instalando dependencias...
echo [AVISO] Este paso puede tardar varios minutos la primera vez.
"%VENV_PY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :ERROR_LIBS

"%VENV_PY%" manage.py migrate
if errorlevel 1 goto :ERROR_MIGRATE

goto :INICIAR_SERVIDOR

:INICIAR_SERVIDOR
echo.
echo ----------------------------------------------------------
echo [OK] Iniciando servidor local...
echo      URL: http://127.0.0.1:%RUN_PORT%/
echo ----------------------------------------------------------
"%VENV_PY%" manage.py runserver 127.0.0.1:%RUN_PORT%
if errorlevel 1 pause
exit /b

:GET_REQ_HASH
setlocal EnableDelayedExpansion
set "REQ_FILE=%~1"
if not exist "%REQ_FILE%" exit /b 1
set "REQ_HASH="
for /f "tokens=*" %%H in ('certutil -hashfile "%REQ_FILE%" SHA256 ^| findstr /v /c:"hash of" /c:"CertUtil:"') do (
    set "REQ_HASH=%%H"
)
if not defined REQ_HASH exit /b 1
set "REQ_HASH=%REQ_HASH: =%"
endlocal & set "%2=%REQ_HASH%"
exit /b 0

:ERROR_PYTHON
echo [ERROR] No se encuentra Python. Instala Python y marca "Add to PATH".
pause
exit /b 1

:ERROR_VENV
echo [ERROR] No se pudo crear el venv. Revisa los permisos de carpeta.
pause
exit /b 1

:ERROR_LIBS
echo [ERROR] No se pudieron instalar las librerias. Revisa tu internet.
pause
exit /b 1

:ERROR_MIGRATE
echo [ERROR] No se pudieron aplicar las migraciones. Revisa el proyecto.
pause
exit /b 1

:ERROR_PORT
echo [ERROR] No se detecto un puerto libre para iniciar el servidor.
pause
exit /b 1

