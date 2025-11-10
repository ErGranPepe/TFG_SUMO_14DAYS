@echo off
REM Simulacion MUY LARGA con 4 vehiculos y parametros optimizados para visualizacion
REM - 30000 pasos (~10 minutos simulados = 600 segundos reales)
REM - 4 vehiculos (como solicitado)
REM - ef-scale=1200 (emisiones MUY altas para compensar pocos vehiculos)
REM - hmix=30 (altura de mezcla MUY baja para concentrar contaminacion)
REM - wind-speed=1.0 (viento LENTO para acumular contaminacion)
REM - map=no2 (mostrar NO2 total, no solo exceso)

set PYTHONPATH=%CD%
py urban_cfd\scripts\simulation_modular.py --steps 30000 --nveh 4 --ef-scale 1200 --hmix 30 --wind-speed 1.0 --map no2 --show-monitor 1
