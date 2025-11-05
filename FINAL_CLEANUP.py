"""
Limpieza FINAL y DEFINITIVA del repositorio
Elimina TODO lo innecesario
"""

import os
import shutil
from pathlib import Path

# Archivos CORE que se mantienen
KEEP_FILES_SCRIPTS = {
    'simulation.py', 'simulation_modular.py',
    'config.py', 'utils.py', 'numerical_methods.py', 'turbulence.py',
    'fluid_solver.py', 'emissions.py', 'chemistry_utils.py', 'vehicle.py',
    'osm_utils.py', 'wind_system.py', 'traffic_control.py', 'validation.py',
    'equilibrium_calculator.py', 'simulation_recorder.py',
    'convergence_monitor.py', 'monitor_dashboard.py',
    'run_mostoles_monitored.py',
    '__init__.py'
}

KEEP_DIRS_SCRIPTS = {'osm_cache', 'cache'}

# Raíz
ROOT_KEEP = {'README.md', 'requirements.txt', 'LICENSE', '.gitignore', 'FINAL_CLEANUP.py'}

print("="*70)
print("LIMPIEZA FINAL DEL REPOSITORIO")
print("="*70)

# Limpiar scripts
scripts_dir = Path('urban_cfd/scripts')
removed = 0

for item in scripts_dir.iterdir():
    if item.is_file() and item.name not in KEEP_FILES_SCRIPTS:
        print(f"[DEL] scripts/{item.name}")
        item.unlink()
        removed += 1
    elif item.is_dir() and item.name not in KEEP_DIRS_SCRIPTS:
        print(f"[DEL] scripts/{item.name}/")
        shutil.rmtree(item)
        removed += 1

# Limpiar raíz
root_dir = Path('.')
for item in root_dir.iterdir():
    if item.is_file() and item.name not in ROOT_KEEP and item.suffix in ['.md', '.txt', '.py']:
        if item.name != 'FINAL_CLEANUP.py':
            print(f"[DEL] {item.name}")
            item.unlink()
            removed += 1

print(f"\n[OK] Eliminados {removed} elementos")
print("[OK] Repositorio LIMPIO")
print("="*70)
