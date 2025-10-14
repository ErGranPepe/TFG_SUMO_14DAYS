"""
Configuration constants and parameters for the CFD urban simulation.
"""

import numpy as np

# ===================== PARÁMETROS BASE (AJUSTADOS A CLIMATOLOGÍA LOCAL) =====================
DEF_CENTER   = (40.3316, -3.8752)  # Los Rosales – Móstoles
DEF_DIST     = 650.0
DEF_RES      = 2.0
DEF_DT_BASE  = 0.5
DEF_T_STEPS  = 1000

# Flujo base (ajustado a octubre 2025: ~5 m/s de oeste, basado en datos climáticos)
DEF_U_MEAN   = 2.3  # m/s - velocidad real del viento Madrid (AEMET)
DEF_DIR_DEG  = 225  # SW (225°), dirección real predominante otoño
DEF_NU       = 0.35
DEF_VCONF    = 8.0  # Aumentado para turbulencia visible
DEF_NO_SLIP  = True

# k-epsilon RANS (reemplaza LES) - FORZAR ACTIVACIÓN
RANS_ON      = True
# DES (Detached Eddy Simulation) - NUEVO para innovación
DES_ON       = True
C_DES        = 0.65
C_MU         = 0.09
C1_EPS       = 1.44
C2_EPS       = 1.92
SIG_K        = 1.0
SIG_EPS      = 1.3
I_TURB       = 0.15  # 15% intensidad turbulenta realista urbana
L_CHAR       = 8.0   # Escala longitud realista calles urbanas
K_BG_SOURCE  = 0.08  # Fuente fondo m²/s²/τ
TAU_K_BG     = 15.0  # Escala inyección [s]

# Ráfagas
GUSTS_ON      = 1
GUST_RMS      = 2.5  # Ráfagas más fuertes
GUST_TAU      = 2.0  # Más frecuentes
GUST_L        = 20.0  # Escala más pequeña

# Brinkman + paredes (mejorado con altura típica ~12m para interacción edificios)
BRINKMAN_ON   = 1
BL_THICK      = 12.0  # Ajustado a altura media edificios residenciales Móstoles
BRINK_LAMBDA  = 2.5      # Resistencia de los edificios al viento
WALL_SLIP     = 0.70

# Inlet "real"
MEANDER_ON    = 1
MEANDER_DEG   = 10.0
MEANDER_T     = 180.0
INLET_RMS     = 0.7
INLET_MODES_N = 6

# Visual viento
QUIVER_STEP   = 12

# Integrador robusto
DEF_DT_MIN     = 0.02
DEF_WARM_STEPS = 5
DEF_WARM_DT    = 0.2
U_CAP = 15.0
V_CAP = 15.0

# Sponge más fuerte
SPONGE_PAD   = 22
SPONGE_STR   = 0.5

# Tráfico interno
DEF_N_VEH    = 35       # Número realista vehículos área urbana
IDM_a, IDM_b = 1.6, 2.0
IDM_T, IDM_s0= 1.5, 3.0 # T más largo y s0 más grande para más espacio
TURN_PENALTY = 0.6
A_LAT_MAX    = 1.8
STOP_PROB    = 0.0
STOP_TMEAN   = 3.5
NODE_STOP_BASE = 0.0
TLS_DEGREE_MIN = 4
CYCLE_LEN    = 60.0
GREEN_NS     = 30.0
GREEN_EW     = 30.0

# Dimensiones de vehículos y plumas de escape
AVG_VEHICLE_LEN = 4.5      # m (longitud promedio vehículo)
AVG_VEHICLE_WIDTH = 1.8    # m (ancho promedio vehículo)
EXHAUST_VEL = 12.0         # m/s (velocidad de escape)
INITIAL_PLUME_SIGMA = 0.05 # m (sigma inicial pragmático, ~5cm)
ALPHA_JET           = 0.10 # Coeficiente de entrainment del chorro (jet redondo)
K_TURB_PLUME        = 0.5  # Difusividad turbulenta para penachos (m^2/s, calibrable)

# Emisiones (calibrables)
EF_SCALE_NOX = 500.0     # λ — factor calibrado para penachos visibles pero realistas
IDLE_BOOST   = 1.10     # extra a ralentí

# Química/depósito
CHEM_ON     = 1
O3_BG       = 20.0      # µg/m³ - valor CAT anticorrelado con NO2
J_NO2_MAX   = 0.007     # s^-1
K_NO_O3     = 1.4e-3    # m³/(µg·s)
VD_NO       = 0.002     # m/s
VD_NO2      = 0.0015    # m/s

# Fondo NO2 (NO lo inyectamos como masa por defecto)
NO2_BG      = 32.0      # µg/m³ - media observada CAT Móstoles
BG_AS_MASS  = 0         # 0 → sin "alfombra roja"

# Render
CMAP        = "magma"
ALPHA_FIELD = 0.92

# Velocidades según normativa española (Real Decreto 1428/2003)
DEFAULT_SPEED = {
    'motorway': 120/3.6,      # Autopistas: 120 km/h
    'trunk': 90/3.6,          # Autovías: 90 km/h
    'primary': 50/3.6,        # Vías principales urbanas: 50 km/h
    'secondary': 50/3.6,      # Vías secundarias: 50 km/h
    'tertiary': 50/3.6,       # Vías terciarias: 50 km/h
    'residential': 30/3.6,    # Residenciales: 30 km/h (nueva normativa)
    'unclassified': 30/3.6,   # Sin clasificar: 30 km/h
    'living_street': 20/3.6,  # Calles residenciales: 20 km/h
    'service': 20/3.6         # Vías de servicio: 20 km/h
}

PRIORITY = {
    'motorway': 6, 'trunk': 5, 'primary': 4, 'secondary': 3, 
    'tertiary': 2, 'residential': 1, 'unclassified': 1, 
    'service': 0, 'living_street': 0
}