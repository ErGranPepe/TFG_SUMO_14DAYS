"""
Test script to verify modular components work correctly.
"""

import sys
import os
sys.path.append(os.path.dirname(__file__))

def test_imports():
    """Test that all modules can be imported successfully"""
    try:
        import config
        print("[OK] Config module imported successfully")
        
        import utils
        print("[OK] Utils module imported successfully")
        
        import numerical_methods
        print("[OK] Numerical methods module imported successfully")
        
        import turbulence
        print("[OK] Turbulence module imported successfully")
        
        import osm_utils
        print("[OK] OSM utils module imported successfully")
        
        import vehicle
        print("[OK] Vehicle module imported successfully")
        
        import emissions
        print("[OK] Emissions module imported successfully")
        
        import fluid_solver
        print("[OK] Fluid solver module imported successfully")
        
        print("\n[OK] All modules imported successfully!")
        return True
        
    except ImportError as e:
        print(f"[ERROR] Import error: {e}")
        return False

def test_basic_functionality():
    """Test basic functionality of key components"""
    try:
        import numpy as np
        from numerical_methods import advect_scalar
        from turbulence import compute_nu_t
        from emissions import ef_nox_copert_like
        from config import C_MU
        
        # Test numerical method
        phi = np.ones((10, 10), dtype=np.float32)
        U = np.ones((10, 10), dtype=np.float32) * 0.1
        V = np.ones((10, 10), dtype=np.float32) * 0.1
        result = advect_scalar(phi, U, V, 0.1, 1.0)
        print("[OK] Advection function works")
        
        # Test turbulence
        k = np.ones((10, 10), dtype=np.float32) * 0.1
        eps = np.ones((10, 10), dtype=np.float32) * 0.001
        nu_t = compute_nu_t(k, eps, C_MU)
        print("[OK] Turbulent viscosity computation works")
        
        # Test emissions
        nox_rate = ef_nox_copert_like(50.0)  # 50 km/h
        print(f"[OK] NOx emission rate at 50 km/h: {nox_rate:.2f} ug/s")
        
        print("\n[OK] Basic functionality tests passed!")
        return True
        
    except Exception as e:
        print(f"[ERROR] Functionality test error: {e}")
        return False

if __name__ == "__main__":
    print("Testing modular CFD simulation components...\n")
    
    import_success = test_imports()
    if import_success:
        func_success = test_basic_functionality()
        
        if func_success:
            print("\n[SUCCESS] All tests passed! The modular simulation is ready to use.")
        else:
            print("\n[FAILED] Some functionality tests failed.")
    else:
        print("\n[FAILED] Import tests failed. Check module dependencies.")