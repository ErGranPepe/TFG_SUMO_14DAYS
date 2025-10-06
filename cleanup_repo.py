#!/usr/bin/env python3
"""
Script de limpieza del repositorio TFG para defensa
Elimina archivos temporales, tests y duplicados
"""

import os
import shutil
from pathlib import Path

def cleanup_repo():
    """Limpia el repositorio manteniendo solo archivos esenciales"""
    
    # Archivos y directorios a eliminar
    to_remove = [
        # Archivos temporales y tests
        "*.log", "*.tmp", "*_backup.py", "*test*.py", "*debug*.py",
        "old.py", "TODO.md", "analyze_*.py", "fix_*.py", "run_*.py",
        "simple_*.py", "create_*.py", "generar_*.py", "k_epsilon_*.py",
        
        # Directorios temporales
        "cache/", "osm_cache/", "logs/", ".qodo/", ".zencoder/",
        "snaps_test/", "videos/", "capturas/",
        
        # CSVs de test (mantener solo resultados finales)
        "*test*.csv", "*debug*.csv", "demo_*.csv", "fixed_*.csv",
        "patched_*.csv", "stable_*.csv", "results_*.csv",
        
        # Documentación duplicada (mantener solo README.md y INSTALLATION.md)
        "README_FINAL.md", "DOCUMENTATION.md", "MEMORIA_TFG.md",
        "PRESENTACION_*.md", "GUION_*.md", "SLIDES_*.md", "RESUMEN_*.md",
        "INSTALACION_TFG.md", "CHANGELOG.md",
        
        # Scripts duplicados en urban_cfd/scripts/
        "urban_cfd/scripts/cache/", "urban_cfd/scripts/osm_cache/",
        "urban_cfd/scripts/*test*.py", "urban_cfd/scripts/*demo*.py",
        "urban_cfd/scripts/*backup*.py", "urban_cfd/scripts/old.py",
        "urban_cfd/scripts/SUMO_*.PY", "urban_cfd/scripts/TODO.md",
        "urban_cfd/scripts/*.csv", "urban_cfd/scripts/*.pdf"
    ]
    
    # Archivos esenciales a mantener
    keep_essential = [
        "README.md", "INSTALLATION.md", "LICENSE", "requirements.txt",
        "urban_cfd/scripts/simulation.py",
        "urban_cfd/scripts/cross_section_analysis.py",
        "urban_cfd/modules/experimental_validation.py",
        "data/", "resultados/", "output/"
    ]
    
    print("🧹 Limpiando repositorio TFG...")
    
    base_path = Path(".")
    removed_count = 0
    
    for pattern in to_remove:
        if "/" in pattern:
            # Directorio específico
            dir_path = base_path / pattern.rstrip("/")
            if dir_path.exists():
                shutil.rmtree(dir_path)
                print(f"   Eliminado directorio: {pattern}")
                removed_count += 1
        else:
            # Archivos con patrón
            for file_path in base_path.rglob(pattern):
                if file_path.is_file():
                    file_path.unlink()
                    print(f"   Eliminado archivo: {file_path}")
                    removed_count += 1
    
    print(f"\n✅ Limpieza completada: {removed_count} elementos eliminados")
    print("\n📁 Estructura final del repositorio:")
    
    # Mostrar estructura limpia
    for item in sorted(base_path.iterdir()):
        if item.name.startswith('.'):
            continue
        if item.is_dir():
            print(f"   📂 {item.name}/")
        else:
            print(f"   📄 {item.name}")

if __name__ == "__main__":
    cleanup_repo()