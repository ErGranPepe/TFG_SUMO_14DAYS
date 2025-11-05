"""
Chemistry and emissions utility functions
Extracted from simulation.py for modular use
"""

import numpy as np
from numba import njit


@njit(fastmath=True, cache=True)
def deposit_gaussian_conservative(N, y, x, q, sigma, dx, obstacles):
    """
    Deposit mass q at position (x,y) with Gaussian distribution
    Mass-conservative: ensures total mass deposited equals q
    """
    H, W = N.shape
    r = int(3.0 * sigma / dx) + 1
    cy = int(y)
    cx = int(x)
    
    # Calculate normalization
    S = 0.0
    for j in range(cy - r, cy + r + 1):
        if j < 0 or j >= H:
            continue
        for i in range(cx - r, cx + r + 1):
            if i < 0 or i >= W:
                continue
            if obstacles[j, i] != 0:
                continue
            dy = (j - y) * dx
            dxm = (i - x) * dx
            S += np.exp(-(dxm * dxm + dy * dy) / (2.0 * sigma * sigma))
    
    if S <= 0:
        return
    
    scale = q / S
    
    # Deposit mass
    for j in range(cy - r, cy + r + 1):
        if j < 0 or j >= H:
            continue
        for i in range(cx - r, cx + r + 1):
            if i < 0 or i >= W:
                continue
            if obstacles[j, i] != 0:
                continue
            dy = (j - y) * dx
            dxm = (i - x) * dx
            w = np.exp(-(dxm * dxm + dy * dy) / (2.0 * sigma * sigma))
            N[j, i] += scale * w


def ef_nox_copert_like(v_kmh: float) -> float:
    """
    NOx emission factor (µg/s per vehicle) based on COPERT methodology
    Calibrated for Madrid fleet: 85% light, 15% heavy, Euro 6 hybrids
    
    Args:
        v_kmh: Vehicle speed in km/h
        
    Returns:
        NOx emission rate in µg/s
    """
    v = max(0.0, v_kmh)
    
    # COPERT factors adjusted for Euro 6 hybrid fleet
    gkm_cars_gas = 0.08 + 0.0010 * (v - 50.0)**2 / 50.0  # -33% Euro 6 hybrids
    gkm_cars_dsl = 0.30 + 0.0015 * (v - 50.0)**2 / 50.0  # -33% Euro 6
    gkm_vans = 0.50 + 0.0020 * (v - 50.0)**2 / 40.0  # -29% Euro 6
    gkm_heavy = 2.50 + 0.0040 * (v - 50.0)**2 / 40.0  # -17% Euro 6
    
    # Fleet composition A-5: 85% light, 15% heavy
    share = {
        'cgas': 0.60,   # Gasoline cars
        'cdsl': 0.25,   # Diesel cars
        'vans': 0.10,   # Vans
        'heavy': 0.05   # Heavy vehicles
    }
    
    gkm = (share['cgas'] * gkm_cars_gas + 
           share['cdsl'] * gkm_cars_dsl +
           share['vans'] * gkm_vans + 
           share['heavy'] * gkm_heavy)  # g/km
    
    ugps = gkm * v * (1e6 / 3600.0)  # g/km * km/h -> g/s -> µg/s
    return ugps


def deposit_multi_puff_jet(N_NO, N_NO2, yc, xc, q_nox, v_vec, U, V, dt, RES, obstacles, num_puffs=5, exhaust_vel=12.0, sigma_init=0.05):
    """
    Depositar emisiones con modelo multi-puff jet propulsado
    
    Args:
        N_NO, N_NO2: Campos de masa
        yc, xc: Posición celda escape
        q_nox: Masa total NOx a emitir
        v_vec: Vector velocidad vehículo (vx, vy)
        U, V: Campos de viento
        dt: Timestep
        RES: Resolución
        obstacles: Máscara obstáculos
        num_puffs: Número de puffs
        exhaust_vel: Velocidad escape
        sigma_init: Sigma inicial
    """
    H, W = N_NO.shape
    
    # Dirección del escape (opuesta al movimiento)
    vx, vy = v_vec
    v_mag = np.hypot(vx, vy) + 1e-6
    dir_x, dir_y = vx / v_mag, vy / v_mag
    
    # Dividir en puffs
    dt_puff = dt / num_puffs
    q_puff = q_nox / num_puffs
    
    # Viento local en posición escape
    yi, xi = int(np.clip(yc, 0, H-1)), int(np.clip(xc, 0, W-1))
    u_loc = U[yi, xi]
    v_loc = V[yi, xi]
    
    # Simular trayectoria del chorro
    puff_xw = xc * RES
    puff_yw = yc * RES
    
    for i in range(num_puffs):
        # Velocidad del chorro decae con distancia
        jet_vel = exhaust_vel * (0.8 ** i)
        
        # Velocidad total del puff (chorro + viento)
        puff_vx = -dir_x * jet_vel + u_loc
        puff_vy = -dir_y * jet_vel + v_loc
        
        # Avanzar puff
        puff_xw += puff_vx * dt_puff
        puff_yw += puff_vy * dt_puff
        
        # Convertir a coordenadas celda
        puff_yc = puff_yw / RES
        puff_xc = puff_xw / RES
        
        # Sigma crece con distancia
        sigma = sigma_init * (1 + i * 0.5)
        
        # Depositar 80% NO, 20% NO2
        deposit_gaussian_conservative(N_NO, puff_yc, puff_xc, q_puff * 0.8, sigma, RES, obstacles)
        deposit_gaussian_conservative(N_NO2, puff_yc, puff_xc, q_puff * 0.2, sigma, RES, obstacles)

def leighton_step(N_NO, N_NO2, dt, Hmix_field, o3_bg, t_sim, jmax, k_no_o3, vd_no, vd_no2, chem_on=True):
    """
    Leighton cycle chemistry step with dry deposition
    
    Reactions:
    1. NO + O3 -> NO2 + O2
    2. NO2 + hν -> NO + O
    
    Args:
        N_NO: NO mass field [µg]
        N_NO2: NO2 mass field [µg]
        dt: timestep [s]
        Hmix_field: mixing height field [m]
        o3_bg: background O3 concentration [µg/m³]
        t_sim: simulation time [s]
        jmax: maximum photolysis rate [s⁻¹]
        k_no_o3: NO-O3 reaction rate [m³/(µg·s)]
        vd_no: NO deposition velocity [m/s]
        vd_no2: NO2 deposition velocity [m/s]
        chem_on: enable chemistry
        
    Returns:
        (N_NO, N_NO2): updated mass fields
    """
    if not chem_on:
        return N_NO, N_NO2
    
    # Photolysis rate (diurnal cycle)
    dayfrac = max(0.0, np.sin(2 * np.pi * (t_sim % 86400) / 86400))
    J = jmax * dayfrac
    
    # Mixing height with minimum
    H = np.maximum(5.0, Hmix_field).astype(np.float32)
    
    # Convert mass to concentration
    c_NO = N_NO / H
    c_NO2 = N_NO2 / H
    
    # Reaction rates
    r1 = k_no_o3 * c_NO * o3_bg  # NO + O3 -> NO2
    r2 = J * c_NO2  # NO2 + hν -> NO
    
    # Concentration changes
    dc_NO = (-r1 + r2) * dt
    dc_NO2 = (r1 - r2) * dt
    
    # Dry deposition
    sink_NO = (vd_no / H) * N_NO * dt
    sink_NO2 = (vd_no2 / H) * N_NO2 * dt
    
    # Update masses
    N_NO += dc_NO * H - sink_NO
    N_NO2 += dc_NO2 * H - sink_NO2
    
    # Clip to physical range
    np.clip(N_NO, 0.0, 1e12, out=N_NO)
    np.clip(N_NO2, 0.0, 1e12, out=N_NO2)
    
    return N_NO, N_NO2
