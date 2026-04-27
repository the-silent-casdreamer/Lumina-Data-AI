@echo off
setlocal EnableDelayedExpansion
:: =========================================================================
:: SCRIPT DE INICIO AUTOMATICO - PROYECTO CIUDAD DON BOSCO
:: Version Auto-Reparable: Funciona en CUALQUIER computador sin configuracion
:: =========================================================================

:: 1. Cambiar al directorio donde esta este archivo (sin importar desde donde se ejecute)
cd /d "%~dp0"

echo.
echo ==========================================================
echo    SISTEMA DE CONTROL - CIUDAD DON BOSCO
echo ==========================================================
echo Directorio actual: %cd%
echo.

:: -------------------------------------------------------------------------
:: 2. Verificar que Python este instalado
:: -------------------------------------------------------------------------
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR CRITICO] Python no esta instalado o no esta en el PATH del sistema.
    echo.
    echo Por favor:
    echo   1. Descarga Python desde: https://www.python.org/downloads/
    echo   2. Durante la instalacion, marca "Add Python to PATH"
    echo   3. Vuelve a ejecutar este archivo
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo [OK] %%v encontrado.

:: -------------------------------------------------------------------------
:: 3. AUTO-DETECCION Y AUTO-REPARACION DEL ENTORNO VIRTUAL
::    Si el venv existe pero esta corrupto (vino de otro PC), lo borra y rehace
:: -------------------------------------------------------------------------
set VENV_OK=0

if exist "venv\Scripts\activate.bat" (
    echo [INFO] Entorno virtual encontrado. Verificando integridad...
    
    :: Activar y probar si Django y pip estan realmente disponibles
    call venv\Scripts\activate.bat >nul 2>&1
    python -c "import django" >nul 2>&1
    set CHECK_PYTHON=!errorlevel!
    
    pip --version >nul 2>&1
    set CHECK_PIP=!errorlevel!
    
    if !CHECK_PYTHON! equ 0 if !CHECK_PIP! equ 0 (
        echo [OK] Entorno virtual valido y funcional.
        set VENV_OK=1
    ) else (
        echo [AVISO] El entorno virtual esta corrupto ^(probablemente viene de otro computador^).
        echo [AUTO-REPARACION] Eliminando entorno danado y reconstruyendo...
        echo.
        
        :: Desactivar antes de borrar
        call venv\Scripts\deactivate.bat >nul 2>&1
        
        :: Borrar la carpeta venv corrupta
        rmdir /s /q venv >nul 2>&1
        
        :: Esperar un momento para que el sistema libere archivos
        timeout /t 2 /nobreak >nul
        
        set VENV_OK=0
    )
)

:: -------------------------------------------------------------------------
:: 4. CREAR Y CONFIGURAR EL ENTORNO SI NO EXISTE O FUE ELIMINADO
:: -------------------------------------------------------------------------
if !VENV_OK! equ 0 (
    echo [INFO] Configurando entorno para ESTE computador...
    echo [INFO] Creando entorno virtual limpio ^(puede tardar 1-2 minutos^)...
    
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] No se pudo crear el entorno virtual.
        echo Asegurate de tener una instalacion completa de Python.
        echo.
        pause
        exit /b 1
    )
    
    echo [OK] Entorno virtual creado.
    echo [INFO] Actualizando pip e instalando librerias...
    echo.
    
    call venv\Scripts\activate.bat
    
    :: Actualizar pip silenciosamente
    python -m pip install --upgrade pip --quiet
    
    :: Instalar dependencias desde requirements.txt
    if exist "requirements.txt" (
        pip install -r requirements.txt
        if !errorlevel! neq 0 (
            echo.
            echo [ERROR] Fallo la instalacion de librerias.
            echo Posibles causas:
            echo   - Sin conexion a internet
            echo   - El archivo requirements.txt tiene errores
            echo.
            pause
            exit /b 1
        )
        echo [OK] Librerias instaladas correctamente.
    ) else (
        echo [AVISO] No se encontro requirements.txt. Instalando Django manualmente...
        pip install django --quiet
    )
    
    echo.
    echo [INFO] Aplicando migraciones de la base de datos...
    python manage.py migrate
    echo.
    echo [OK] Configuracion inicial completada. Listo para usar en este computador.
    echo.
)

:: -------------------------------------------------------------------------
:: 5. INICIAR EL SERVIDOR
:: -------------------------------------------------------------------------
echo ----------------------------------------------------------
echo [OK] Iniciando servidor local...
echo      Accede a la aplicacion en: http://127.0.0.1:8000/
echo      Presiona CTRL+C para detener el servidor
echo ----------------------------------------------------------
echo.

python manage.py runserver

:: -------------------------------------------------------------------------
:: 6. MANEJO SI EL SERVIDOR SE DETIENE (solo si no fue CTRL+C normal)
:: -------------------------------------------------------------------------
if %errorlevel% neq 0 (
    echo.
    echo [AVISO] El servidor se detuvo con un error ^(codigo: %errorlevel%^).
    echo Revisa los mensajes de error arriba para mas detalles.
    echo.
    echo Si el problema persiste, puedes intentar:
    echo   1. Eliminar la carpeta "venv" manualmente
    echo   2. Volver a ejecutar este archivo ^(se reconstruira automaticamente^)
    echo.
    pause
)
