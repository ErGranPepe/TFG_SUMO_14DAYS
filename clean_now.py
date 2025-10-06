#!/usr/bin/env python3
import os
import shutil
from pathlib import Path

def clean_repo():
    print("[CLEANUP] Eliminando archivos innecesarios...")
    
    # Archivos a eliminar (patrones)
    remove_patterns = [
        "*.log", "*_backup.py", "*test*.py", "*debug*.py", "old.py", 
        "*demo*.py", "*create*.py", "*generar*.py", "*run_*.py",
        "*analyze*.py", "*fix_*.py", "*simple*.py", "k_epsilon_*.py",
        "*test*.csv", "*debug*.csv", "*demo*.csv", "*fixed*.csv",
        "*patched*.csv", "*stable*.csv", "results_*.csv"
    ]
    
    # Directorios a eliminar (no utilizados en simulation.py)
    remove_dirs = [
        "cache", "logs", ".qodo", ".zencoder", 
        "snaps_test", "videos", "capturas", "docu", "output",
        "urban_cfd/improvements", "urban_cfd/modules", 
        "urban_cfd/utils", "urban_cfd/visualization"
    ]
    
    # Archivos específicos a eliminar
    remove_files = [
        "README_FINAL.md", "DOCUMENTATION.md", "MEMORIA_TFG.md",
        "PRESENTACION_TFG.md", "GUION_PRESENTACION.md", "SLIDES_POWERPOINT.md",
        "INSTALACION_TFG.md", "CHANGELOG.md", "RESUMEN_EJECUTIVO_TFG.md",
        "TODO.md", "TFG_ANALISIS_FINAL.pdf", "simulation.log",
        "tfg_final_demo.csv", "validacion_a5.csv", "validacion_cat.csv",
        "validacion_final.csv"
    ]
    
    removed = 0
    
    # Eliminar directorios
    for dir_name in remove_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            shutil.rmtree(dir_path)
            print(f"   [DEL] {dir_name}/")
            removed += 1
    
    # Eliminar archivos específicos
    for file_name in remove_files:
        file_path = Path(file_name)
        if file_path.exists():
            file_path.unlink()
            print(f"   [DEL] {file_name}")
            removed += 1
    
    # Eliminar por patrones
    for pattern in remove_patterns:
        for file_path in Path(".").rglob(pattern):
            if file_path.is_file():
                file_path.unlink()
                print(f"   [DEL] {file_path}")
                removed += 1
    
    # Limpiar urban_cfd/scripts/ (mantener solo archivos esenciales)
    scripts_dir = Path("urban_cfd/scripts")
    if scripts_dir.exists():
        for item in scripts_dir.iterdir():
            if item.name not in ["simulation.py", "cross_section_analysis.py"]:
                if item.is_file():
                    item.unlink()
                    print(f"   [DEL] {item}")
                    removed += 1
                elif item.is_dir():
                    shutil.rmtree(item)
                    print(f"   [DEL] {item}/")
                    removed += 1
    
    # Mantener osm_cache (usado por simulation.py)
    # Eliminar carpetas urban_cfd no utilizadas
    urban_cfd_unused = ["improvements", "modules", "utils", "visualization"]
    for subdir in urban_cfd_unused:
        subdir_path = Path(f"urban_cfd/{subdir}")
        if subdir_path.exists():
            shutil.rmtree(subdir_path)
            print(f"   [DEL] urban_cfd/{subdir}/")
            removed += 1
    
    print(f"\n[SUCCESS] Limpieza completada: {removed} elementos eliminados")
    
    # Mostrar estructura final
    print("\n[FINAL] Estructura limpia:")
    for item in sorted(Path(".").iterdir()):
        if item.name.startswith('.'):
            continue
        if item.is_dir():
            print(f"   [DIR] {item.name}/")
        else:
            print(f"   [FILE] {item.name}")

if __name__ == "__main__":
    clean_repo()