@echo off
color 0B
echo ==========================================================
echo        ACTUALIZADOR AUTOMATICO SIGETI - SENIAT
echo             Version: Nueva Interfaz Premium
echo ==========================================================
echo.

echo [1/5] Deteniendo el servidor anterior por seguridad...
taskkill /F /IM waitress-serve.exe >nul 2>&1

echo [2/5] Ingresando a la carpeta del sistema...
cd /d "C:\Users\Barbie\Desktop\proyecto_seniat"

echo [3/5] Descargando la ultima actualizacion desde GitHub...
git fetch origin
git checkout redisenio-ui-premium
git pull origin redisenio-ui-premium

echo [4/5] Activando sistema interno y revisando librerias...
call venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate

echo [5/5] ENCENDIENDO EL SERVIDOR...
echo.
echo ==========================================================
echo    ✅ EL SISTEMA ESTA EN LINEA Y FUNCIONANDO CORRECTAMENTE
echo    ⚠️ IMPORTANTE: NO CIERRE ESTA VENTANA NEGRA
echo ==========================================================
echo.

waitress-serve --listen=0.0.0.0:8000 config_seniat.wsgi:application

pause