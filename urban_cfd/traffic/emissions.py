"""
Emissions and atmospheric chemistry module.
"""

import numpy as np
from urban_cfd.core.config import CHEM_ON

def ef_nox_copert_like(v_kmh: float) -> float:
    """µg/s de NOx por vehículo (flota mixta) aproximado desde g/km.
    CALIBRADO con datos A-5: 80-90% ligeros, 10-20% pesados, Euro 6 híbridos
    """
    v = max(0.0, v_kmh)
    # Factores COPERT ajustados para flota Euro 6 híbrida Móstoles
    gkm_cars_gas  = 0.08 + 0.0010*(v-50.0)**2/50.0  # -33% Euro 6 híbridos
    gkm_cars_dsl  = 0.30 + 0.0015*(v-50.0)**2/50.0  # -33% Euro 6
    gkm_vans      = 0.50 + 0.0020*(v-50.0)**2/40.0  # -29% Euro 6
    gkm_heavy     = 2.50 + 0.0040*(v-50.0)**2/40.0  # -17% Euro 6
    # Composición flota A-5: 85% ligeros, 15% pesados
    share = dict(cgas=0.60, cdsl=0.25, vans=0.10, heavy=0.05)
    gkm = (share['cgas']*gkm_cars_gas + share['cdsl']*gkm_cars_dsl +
           share['vans']*gkm_vans     + share['heavy']*gkm_heavy)          # g/km
    ugps = gkm * v * (1e6/3600.0)  # g/km * km/h -> g/s -> µg/s
    return ugps

def leighton_step(N_NO, N_NO2, dt, Hmix_field, o3_bg, t_sim, jmax, k_no_o3, vd_no, vd_no2):
    """Química atmosférica optimizada"""
    if not CHEM_ON:
        return N_NO, N_NO2
        
    # CPU vectorizado ultra-rápido
    dayfrac = max(0.0, np.sin(2*np.pi*(t_sim % 86400)/86400))
    J = jmax * dayfrac
    H = np.maximum(5.0, Hmix_field).astype(np.float32)
    
    c_NO  = N_NO  / H
    c_NO2 = N_NO2 / H
    
    r1 = k_no_o3 * c_NO * o3_bg
    r2 = J * c_NO2
    dc_NO  = (-r1 + r2) * dt
    dc_NO2 = ( r1 - r2) * dt
    
    sink_NO  = (vd_no  / H) * N_NO  * dt
    sink_NO2 = (vd_no2 / H) * N_NO2 * dt
    
    N_NO  += dc_NO  * H - sink_NO
    N_NO2 += dc_NO2 * H - sink_NO2
    
    np.clip(N_NO,  0.0, 1e12, out=N_NO)
    np.clip(N_NO2, 0.0, 1e12, out=N_NO2)
    return N_NO, N_NO2