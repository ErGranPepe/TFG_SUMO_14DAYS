@echo off
echo ================================================================================
echo SIMULACION SIN MONITOR (Modo rapido)
echo ================================================================================
echo.

python simulation_modular.py ^
  --center-lat 40.3316 ^
  --center-lon -3.8752 ^
  --dist 650 ^
  --resolution 2.0 ^
  --steps 200 ^
  --nveh 25 ^
  --wind 2.8 ^
  --dir 45 ^
  --show-monitor 0 ^
  --csv results_without_monitor.csv ^
  --seed 42

echo.
echo Simulacion completada. Presiona cualquier tecla para salir...
pause >nul
