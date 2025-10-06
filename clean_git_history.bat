@echo off
echo ========================================
echo LIMPIANDO HISTORIAL GIT - OPCION 2
echo ========================================
echo.
echo Este script va a:
echo 1. Borrar todo el historial (.git)
echo 2. Crear un commit limpio
echo 3. Forzar push al repo existente
echo.
echo ATENCION: Esto machaca el historial del repo actual
echo.

pause

echo.
echo Paso 1: Eliminando historial anterior...
if exist .git rmdir /s /q .git

echo.
echo Paso 2: Inicializando nuevo repo...
git init

echo.
echo Paso 3: Agregando todos los archivos...
git add .

echo.
echo Paso 4: Creando commit limpio...
git commit -m "TFG COMPLETO: Simulador CFD Urbano Production-Ready"

echo.
echo Paso 5: Cambiando a rama main...
git branch -M main

echo.
echo Paso 6: Agregando remote...
git remote add origin https://github.com/ErGranPepe/TFG_SUMO_14DAYS.git

echo.
echo Paso 7: Push forzando (machaca historial)...
git push -u origin main --force

echo.
echo ========================================
echo ¡HECHO! Tu repo ahora tiene solo 1 commit
echo ========================================
echo.
pause
