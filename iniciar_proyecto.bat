@echo off
setlocal EnableDelayedExpansion

echo ==========================================================
echo    INICIANDO PROYECTO CIUDAD DON BOSCO
echo ==========================================================
echo Directorio: %cd%
echo.

:: 1. Verificacion Simple de Python
echo [1/5] Verificando Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: No se encontro 'python' en el sistema.
    echo Intentando con 'py'...
    py --version >nul 2>&1
    if !errorlevel! neq 0 (
        echo ERROR CRITICO: Python no esta instalado.
        pause
        exit /b 1
    )
    set PY_EXE=py
) else (
    set PY_EXE=python
)
echo Python detectado como: %PY_EXE%

:: 2. Entorno Virtual
echo [2/5] Configurando Entorno Virtual...
if not exist venv (
    echo Creando venv nuevo...
    %PY_EXE% -m venv venv
)
if not exist venv\Scripts\activate.bat (
    echo ERROR: No se pudo crear/encontrar el venv.
    pause
    exit /b 1
)

:: 3. Activar e Instalar
echo [3/5] Activando e instalando dependencias...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Reintentando instalacion manual de emergencia...
    pip install django python-dotenv pandas openpyxl google-genai groq whitenoise
)

:: 4. Base de Datos
echo [4/5] Preparando Base de Datos...
python manage.py migrate --noinput
python initialize_db.py

:: 5. Servidor
echo [5/5] Iniciando Servidor...
echo.
echo URL: http://127.0.0.1:8000/
echo.
python manage.py runserver

if %errorlevel% neq 0 (
    echo.
    echo El servidor se detuvo.
    pause
)
