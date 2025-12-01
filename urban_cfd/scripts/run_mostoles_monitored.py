"""
Lanzador de simulación de Móstoles con monitorización completa
Dashboard en tiempo real + logs técnicos detallados
"""

import subprocess
import sys
from datetime import datetime

print("="*80)
print(" "*20 + "SIMULACIÓN CFD URBANO - MÓSTOLES")
print(" "*15 + "Monitorización en Tiempo Real Activada")
print("="*80)
print()
print(f"Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()
print("CONFIGURACIÓN:")
print("  Ubicación:    Móstoles (40.3316°N, 3.8752°W)")
print("  Área:         650m radio")
print("  Resolución:   2.0 m")
print("  Duración:     180 pasos (~90s simulados)")
print("  Vehículos:    20")
print("  Viento:       2.5 m/s desde W (270°)")
print()
print("INNOVACIONES ACTIVAS:")
print("  [OK] DES (Detached Eddy Simulation)")
print("  [OK] GustSystem (Ornstein-Uhlenbeck)")
print("  [OK] Multi-Puff Jets")
print("  [OK] Traffic Control (RD 1428/2003)")
print("  [OK] Validacion CAT")
print()
print("MONITORIZACION:")
print("  [OK] Dashboard grafico en tiempo real")
print("  [OK] Logs tecnicos cada 20 frames")
print("  [OK] Metricas CFD detalladas")
print("  [OK] Exportacion CSV")
print()
print("="*80)
print()

# Parámetros de la simulación
params = [
    sys.executable,
    "simulation_modular.py",
    "--center-lat", "40.3316",
    "--center-lon", "-3.8752",
    "--dist", "650",
    "--resolution", "2.0",
    "--steps", "180",
    "--nveh", "20",
    "--wind", "2.5",
    "--dir", "270",
    "--csv", "mostoles_monitored.csv",
    "--seed", "42"
]

print("Lanzando simulación...")
print()

try:
    # Ejecutar simulación
    result = subprocess.run(params, check=True)
    
    print()
    print("="*80)
    print("SIMULACIÓN COMPLETADA EXITOSAMENTE")
    print("="*80)
    print(f"Fin: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("Resultados guardados en: mostoles_monitored.csv")
    print()
    
except subprocess.CalledProcessError as e:
    print()
    print("="*80)
    print("ERROR EN LA SIMULACIÓN")
    print("="*80)
    print(f"Código de error: {e.returncode}")
    print()
    sys.exit(1)
    
except KeyboardInterrupt:
    print()
    print("="*80)
    print("SIMULACIÓN INTERRUMPIDA POR EL USUARIO")
    print("="*80)
    print()
    sys.exit(0)
