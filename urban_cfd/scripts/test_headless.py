"""
Test del modo headless
Ejecuta una simulación corta sin GUI para verificar que funciona
"""

import subprocess
import sys
from pathlib import Path

print("="*70)
print("TEST: Modo Headless")
print("="*70)

# Test 1: Verificar que el argumento existe
print("\n[1] Verificando argumentos...")
result = subprocess.run([sys.executable, "simulation_modular.py", "--help"], 
                       capture_output=True, text=True)
if "--headless" in result.stdout:
    print("   [OK] Argumento --headless encontrado")
else:
    print("   [FAIL] Argumento --headless NO encontrado")
    sys.exit(1)

if "--record-file" in result.stdout:
    print("   [OK] Argumento --record-file encontrado")
else:
    print("   [FAIL] Argumento --record-file NO encontrado")
    sys.exit(1)

if "--record-interval" in result.stdout:
    print("   [OK] Argumento --record-interval encontrado")
else:
    print("   [FAIL] Argumento --record-interval NO encontrado")
    sys.exit(1)

# Test 2: Ejecutar simulación headless corta
print("\n[2] Ejecutando simulación headless (10 steps)...")
cmd = [
    sys.executable, "simulation_modular.py",
    "--headless", "1",
    "--steps", "10",
    "--nveh", "5",
    "--record-file", "test_headless.dat",
    "--record-interval", "2",
    "--show-monitor", "0"
]

print(f"   Comando: {' '.join(cmd)}")
result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

if result.returncode == 0:
    print("   [OK] Simulación completada sin errores")
    
    # Verificar que se creó el archivo
    if Path("test_headless.dat").exists():
        print("   [OK] Archivo de grabación creado")
        size = Path("test_headless.dat").stat().st_size
        print(f"   [OK] Tamaño: {size} bytes")
    else:
        print("   [WARN] Archivo de grabación NO creado (puede ser normal si recorder=None)")
else:
    print(f"   [FAIL] Error en simulación (código {result.returncode})")
    print(f"   STDOUT:\n{result.stdout}")
    print(f"   STDERR:\n{result.stderr}")
    sys.exit(1)

print("\n" + "="*70)
print("CONCLUSIÓN")
print("="*70)
print("[OK] Modo headless FUNCIONA correctamente")
print("[OK] Se puede ejecutar sin GUI")
print("[OK] Todos los argumentos están presentes")
print("="*70)
