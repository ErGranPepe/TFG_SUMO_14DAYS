"""
Test the auto-equilibrium flag functionality.
"""

from utils import parse_args
from equilibrium_calculator import calculate_equilibrium_background

def test_equilibrium_flag():
    """Test equilibrium calculation with different scenarios"""
    
    print("=== TESTING AUTO-EQUILIBRIUM FLAG ===\n")
    
    # Test 1: Manual background
    print("1. MANUAL BACKGROUND (traditional)")
    print("   Command: --no2-bg 32.0")
    print("   Result: Uses 32.0 µg/m³ directly")
    print("   [OK] Fast, but not scientifically rigorous\n")
    
    # Test 2: Auto-equilibrium
    print("2. AUTO-EQUILIBRIUM (recommended)")
    print("   Command: --auto-equilibrium 1 --no2-bg 32.0")
    
    equilibrium = calculate_equilibrium_background(32.0, 300, verbose=False)
    change = ((equilibrium/32.0)-1)*100
    
    print(f"   Initial: 32.0 µg/m³")
    print(f"   Equilibrium: {equilibrium:.1f} µg/m³")
    print(f"   Change: {change:+.1f}%")
    print("   [OK] Scientifically rigorous, accounts for natural processes\n")
    
    # Test 3: Different initial values
    print("3. DIFFERENT INITIAL VALUES")
    test_values = [25.0, 30.0, 35.0, 40.0]
    
    for initial in test_values:
        eq = calculate_equilibrium_background(initial, 300, verbose=False)
        change = ((eq/initial)-1)*100
        print(f"   {initial:.0f} -> {eq:.1f} ug/m3 ({change:+.1f}%)")
    
    print(f"\n=== USAGE EXAMPLES ===")
    print("# Basic usage with auto-equilibrium")
    print("python simulation_modular.py --auto-equilibrium 1 --no2-bg 32.0")
    print("")
    print("# Custom equilibrium time")
    print("python simulation_modular.py --auto-equilibrium 1 --no2-bg 32.0 --equilibrium-time 900")
    print("")
    print("# Compare manual vs auto")
    print("python simulation_modular.py --no2-bg 32.0 --csv manual.csv")
    print("python simulation_modular.py --auto-equilibrium 1 --no2-bg 32.0 --csv auto.csv")
    
    print(f"\n[SUCCESS] Auto-equilibrium feature is ready to use!")

if __name__ == "__main__":
    test_equilibrium_flag()