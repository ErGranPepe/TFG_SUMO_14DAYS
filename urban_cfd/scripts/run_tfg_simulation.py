"""
SIMULACIÓN OFICIAL PARA TFG
Configuración óptima con grabación completa para visualización posterior
"""

import subprocess
import sys
from datetime import datetime

print("="*80)
print(" "*25 + "SIMULACIÓN OFICIAL TFG")
print(" "*15 + "CFD Urbano - Móstoles (Los Rosales)")
print("="*80)
print()
print(f"Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()
print("CONFIGURACION OPTIMA PARA TFG:")
print("  Ubicacion:     Móstoles - Los Rosales (40.3316N, 3.8752W)")
print("  Area:          650m radio (~1.3 km²)")
print("  Resolucion:    2.0 m (alta calidad)")
print("  Duracion:      500 pasos (~250s simulados, 4 min)")
print("  Vehiculos:     30 (trafico realista)")
print("  Viento:        2.8 m/s desde NE (45 grados)")
print()
print("INNOVACIONES TECNICAS:")
print("  [OK] RANS k-epsilon - Turbulencia estacionaria")
print("  [OK] GustSystem - Rafagas Ornstein-Uhlenbeck")
print("  [OK] Multi-Puff Jets - Penachos 100% visibles")
print("  [OK] Traffic Control - Normas RD 1428/2003")
print("  [OK] Validacion CAT - Metricas Chang & Hanna (2004)")
print()
print("SALIDAS:")
print("  [OK] Grabacion binaria: tfg_simulation.dat")
print("  [OK] Metricas CSV: tfg_simulation.csv")
print("  [OK] Video MP4: tfg_simulation.mp4")
print()
print("="*80)
print()

# Parámetros optimizados para TFG
params = [
    sys.executable,
    "simulation_modular.py",
    
    # Ubicación
    "--center-lat", "40.3316",
    "--center-lon", "-3.8752",
    "--dist", "650",
    "--resolution", "2.0",
    
    # Duración y timestep
    "--steps", "500",
    "--dt", "0.5",
    
    # Tráfico
    "--nveh", "30",
    
    # Meteorología (Oct 2025 AEMET)
    "--wind", "2.8",
    "--dir", "45",
    
    # Física (viscosidad cinemática del aire + difusión turbulenta)
    "--nu", "1.5e-5",  # Viscosidad cinemática del aire @ 20°C (m²/s)
    "--vconf", "8.0",
    
    # Emisiones calibradas
    "--ef-scale", "500",
    
    # Validación CAT
    "--validate-cat", "1",
    "--cat-no2", "22.0",
    
    # Salidas
    "--headless", "0",
    "--csv", "tfg_simulation.csv",
    "--save-mp4", "1",
    "--mp4", "tfg_simulation.mp4",
    "--dpi", "150",
    
    # Reproducibilidad
    "--seed", "42"
]

print("Lanzando simulacion TFG...")
print("(Esto tomara aproximadamente 5-10 minutos)")
print()

try:
    result = subprocess.run(params, check=True)
    
    print()
    print("="*80)
    print("SIMULACION TFG COMPLETADA EXITOSAMENTE")
    print("="*80)
    print(f"Fin: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("ARCHIVOS GENERADOS:")
    print("  - tfg_simulation.csv  (metricas tecnicas)")
    print("  - tfg_simulation.mp4  (video alta calidad)")
    print()
    print("PARA VISUALIZAR:")
    print("  python -m matplotlib tfg_simulation.mp4")
    print()
    
except subprocess.CalledProcessError as e:
    print()
    print("="*80)
    print("ERROR EN LA SIMULACION")
    print("="*80)
    print(f"Codigo de error: {e.returncode}")
    sys.exit(1)
    
except KeyboardInterrupt:
    print()
    print("="*80)
    print("SIMULACION INTERRUMPIDA")
    print("="*80)
    sys.exit(0)
