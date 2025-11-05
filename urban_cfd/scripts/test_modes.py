"""
Test de modos de visualizaci\u00f3n y headless
"""

import subprocess
import sys
from datetime import datetime

print("="*80)
print("TEST DE MODOS - SIMULADOR CFD URBANO")
print("="*80)
print()

# Test 1: Modo con monitor (por defecto)
print("[TEST 1] Modo CON monitor (visualizaci\u00f3n completa)")
print("-"*80)
print("Comando: simulation_modular.py --steps 50 --nveh 10 --show-monitor 1")
print()
input("Presiona ENTER para ejecutar Test 1...")

subprocess.run([
    sys.executable, "simulation_modular.py",
    "--steps", "50",
    "--nveh", "10",
    "--show-monitor", "1",
    "--csv", "test_with_monitor.csv"
])

print()
print("="*80)
print()

# Test 2: Modo sin monitor (r\u00e1pido)
print("[TEST 2] Modo SIN monitor (r\u00e1pido)")
print("-"*80)
print("Comando: simulation_modular.py --steps 50 --nveh 10 --show-monitor 0")
print()
input("Presiona ENTER para ejecutar Test 2...")

subprocess.run([
    sys.executable, "simulation_modular.py",
    "--steps", "50",
    "--nveh", "10",
    "--show-monitor", "0",
    "--csv", "test_without_monitor.csv"
])

print()
print("="*80)
print()

# Test 3: Modo headless con grabaci\u00f3n
print("[TEST 3] Modo HEADLESS con grabaci\u00f3n")
print("-"*80)
print("Comando: simulation_modular.py --headless 1 --record-file test.dat")
print()
input("Presiona ENTER para ejecutar Test 3...")

subprocess.run([
    sys.executable, "simulation_modular.py",
    "--steps", "100",
    "--nveh", "15",
    "--headless", "1",
    "--record-file", "test_headless.dat",
    "--csv", "test_headless.csv"
])

print()
print("="*80)
print("TESTS COMPLETADOS")
print("="*80)
print()
print("Archivos generados:")
print("  - test_with_monitor.csv")
print("  - test_without_monitor.csv")
print("  - test_headless.csv")
print("  - test_headless.dat (para reproducci\u00f3n)")
print()
