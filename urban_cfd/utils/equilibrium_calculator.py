"""
Automatic equilibrium background calculator.
"""

import numpy as np
from urban_cfd.traffic.emissions import leighton_step

def calculate_equilibrium_background(initial_no2, duration=600, verbose=True):
    """
    Calculate atmospheric equilibrium background without vehicles.
    
    Args:
        initial_no2: Initial NO2 concentration (µg/m³)
        duration: Simulation time (seconds)
        verbose: Print progress
    
    Returns:
        float: Equilibrium NO2 concentration (µg/m³)
    """
    
    if verbose:
        print(f"[EQUILIBRIUM] Calculating background equilibrium...")
        print(f"[EQUILIBRIUM] Initial NO2: {initial_no2:.1f} µg/m³")
    
    # Simple atmospheric chemistry test
    H, W = 10, 10
    RES = 5.0
    dt = 1.0
    
    # Initialize fields
    HMIX_FIELD = np.full((H,W), 60.0, dtype=np.float32)
    N_NO = np.zeros((H,W), dtype=np.float32)
    N_NO2 = np.full((H,W), initial_no2 * 60.0 * (RES*RES), dtype=np.float32)
    
    # Chemistry parameters (from config)
    o3_bg = 20.0
    jmax = 0.007
    k_no_o3 = 1.4e-3
    vd_no = 0.002
    vd_no2 = 0.0015
    
    concentrations = []
    
    for t in range(0, int(duration), int(dt)):
        # Atmospheric chemistry only (no transport, no emissions)
        N_NO, N_NO2 = leighton_step(N_NO, N_NO2, dt, HMIX_FIELD, o3_bg, t,
                                   jmax, k_no_o3, vd_no, vd_no2)
        
        # Calculate mean concentration
        NO2_conc = np.mean(N_NO2 / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3))
        concentrations.append(NO2_conc)
        
        # Progress every 2 minutes
        if verbose and t % 120 == 0:
            print(f"[EQUILIBRIUM] t={t:3.0f}s: {NO2_conc:.2f} µg/m³")
            
        # Check for equilibrium (stable for 1 minute)
        if t > 300 and len(concentrations) > 60:
            recent_change = abs(concentrations[-1] - concentrations[-60])
            if recent_change < 0.01:
                if verbose:
                    print(f"[EQUILIBRIUM] Equilibrium reached at t={t}s")
                break
    
    # Final equilibrium value
    final_equilibrium = np.mean(concentrations[-10:])
    change_percent = ((final_equilibrium/initial_no2)-1)*100
    
    if verbose:
        print(f"[EQUILIBRIUM] Final: {final_equilibrium:.2f} µg/m³ ({change_percent:+.1f}%)")
    
    return final_equilibrium