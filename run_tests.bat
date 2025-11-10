@echo off
REM Script para ejecutar tests del TFG desde cualquier ubicacion
echo ====================================================================
echo EJECUTANDO TESTS BASICOS DE FISICA - TFG CFD URBANO
echo ====================================================================
echo.

cd /d "%~dp0"
python urban_cfd\tests\test_physics.py

echo.
echo ====================================================================
echo TESTS FINALIZADOS
echo ====================================================================
pause
