@echo off
color 0A
echo ==========================================================
echo        INSTALADOR AUTOMATICO SENIF - SENIAT
echo ==========================================================
echo.
echo [1/5] Creando el cerebro interno (Entorno Virtual)...
python -m venv venv
echo [2/5] Activando el entorno...
call venv\Scripts\activate
echo [3/5] Instalando librerias y dependencias (Requiere Internet)...
pip install -r requirements.txt
echo [4/5] Configurando la Base de Datos...
python manage.py migrate
echo [5/5] Cargando las Coordinaciones del SENIAT...
python manage.py loaddata areas_seniat.json
echo.
echo ==========================================================
echo    ✅ INSTALACION COMPLETADA CON EXITO.
echo ==========================================================
pause