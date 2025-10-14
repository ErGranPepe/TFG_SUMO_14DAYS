"""
Quick background equilibrium test - simplified version.
"""

import numpy as np
from emissions import leighton_step

def quick_equilibrium_test(initial_no2=32.0, duration=600):
    """Simple test of atmospheric equilibrium without CFD complexity"""
    
    print("=== QUICK BACKGROUND EQUILIBRIUM TEST ===")
    print(f"Initial NO2: {initial_no2} µg/m³")
    print("Testing atmospheric chemistry equilibrium...")
    
    # Simple 1D test
    H, W = 10, 10
    RES = 5.0
    dt = 1.0
    
    # Initialize with background
    HMIX_FIELD = np.full((H,W), 60.0, dtype=np.float32)
    N_NO = np.zeros((H,W), dtype=np.float32)
    N_NO2 = np.full((H,W), initial_no2 * 60.0 * (RES*RES), dtype=np.float32)
    
    # Chemistry parameters
    o3_bg = 20.0
    jmax = 0.007
    k_no_o3 = 1.4e-3
    vd_no = 0.002
    vd_no2 = 0.0015
    
    concentrations = []
    times = []
    
    for t in range(0, int(duration), int(dt)):
        # Only chemistry - no transport
        N_NO, N_NO2 = leighton_step(N_NO, N_NO2, dt, HMIX_FIELD, o3_bg, t,
                                   jmax, k_no_o3, vd_no, vd_no2)
        
        # Calculate concentration
        NO2_conc = np.mean(N_NO2 / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3))
        concentrations.append(NO2_conc)
        times.append(t)
        
        if t % 60 == 0:  # Every minute
            print(f"t={t:3.0f}s: NO2={NO2_conc:.2f} µg/m³")
            
        # Check equilibrium
        if t > 300 and len(concentrations) > 60:
            recent_change = abs(concentrations[-1] - concentrations[-60])
            if recent_change < 0.01:
                print(f"Equilibrium reached at t={t}s")
                break
    
    final_equilibrium = np.mean(concentrations[-10:])
    
    print(f"\n=== RESULTS ===")
    print(f"Initial: {initial_no2:.2f} µg/m³")
    print(f"Final equilibrium: {final_equilibrium:.2f} µg/m³")
    print(f"Change: {((final_equilibrium/initial_no2)-1)*100:.1f}%")
    
    return final_equilibrium

if __name__ == "__main__":
    equilibrium = quick_equilibrium_test(32.0)
    
    print(f"\n=== RECOMMENDATION ===")
    print(f"Use {equilibrium:.1f} µg/m³ as your background pollution")
    print(f"This is your natural equilibrium without vehicles")