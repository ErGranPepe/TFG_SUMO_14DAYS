"""
Demo completo del modo headless.
"""

import os
from pathlib import Path

def demo_headless():
    """Demostración completa del modo headless"""
    
    print("=== DEMO MODO HEADLESS ===\n")
    
    # 1. Ejecutar simulación headless
    print("1. EJECUTANDO SIMULACIÓN HEADLESS")
    print("   Comando: python simple_headless.py --headless 1 --record-file demo.dat --steps 15 --nveh 6")
    
    os.system("python simple_headless.py --headless 1 --record-file demo.dat --steps 15 --nveh 6")
    
    print("\n2. VERIFICANDO ARCHIVO GENERADO")
    demo_file = Path("demo.dat")
    if demo_file.exists():
        size_kb = demo_file.stat().st_size / 1024
        print(f"   [OK] Archivo creado: demo.dat ({size_kb:.1f} KB)")
    else:
        print("   [ERROR] Error: Archivo no creado")
        return
    
    print("\n3. INFORMACIÓN DEL ARCHIVO")
    print("   - Formato: Binario comprimido (gzip + pickle)")
    print("   - Contenido: Metadata + frames de simulación")
    print("   - Reproducible: Sí, tantas veces como quieras")
    
    print("\n4. COMANDOS DE REPRODUCCIÓN")
    print("   # Método 1: Player dedicado")
    print("   python player.py demo.dat")
    print("")
    print("   # Método 2: Con flag de playback")
    print("   python simple_headless.py --playback demo.dat")
    
    print("\n5. CASOS DE USO REALES")
    print("   [OK] Simulaciones largas en servidores")
    print("   [OK] Batch processing de multiples escenarios")
    print("   [OK] Reproduccion para presentaciones")
    print("   [OK] Analisis post-procesamiento")
    
    print(f"\n=== DEMO COMPLETADO ===")
    print(f"Archivo demo.dat listo para reproducir")
    print(f"Ejecuta: python player.py demo.dat")

if __name__ == "__main__":
    demo_headless()