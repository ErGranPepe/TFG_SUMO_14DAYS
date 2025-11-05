@echo off
echo ================================================================================
echo SIMULACION HEADLESS (Sin visualizacion, con grabacion)
echo ================================================================================
echo.

python simulation_modular.py ^
  --center-lat 40.3316 ^
  --center-lon -3.8752 ^
  --dist 650 ^
  --resolution 2.0 ^
  --steps 300 ^
  --nveh 30 ^
  --wind 2.8 ^
  --dir 45 ^
  --headless 1 ^
  --record-file simulation_headless.dat ^
  --csv results_headless.csv ^
  --seed 42

echo.
echo ================================================================================
echo Simulacion completada!
echo ================================================================================
echo.
echo Archivos generados:
echo   - simulation_headless.dat (grabacion binaria)
echo   - results_headless.csv (metricas)
echo.
echo Para reproducir:
echo   python simulation_modular.py --playback simulation_headless.dat
echo.
pause
