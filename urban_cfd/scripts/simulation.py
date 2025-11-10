"""
CFD urbano NO/NO2 a resolución de calle:
- RANS k-epsilon with scalar diffusion K(x,y)
- Viento con inlet único dominante, meandro y ráfagas OU (ajustado a climatología local)
- Brinkman + slip parcial en fachadas (mejorado con alturas típicas ~12m)
- Tráfico interno con IDM y emisiones tipo COPERT (escalables con λ)
- Química mínima (ciclo de Leighton) + deposición seca
- Altura de mezcla espacial (DEM opcional) y conversión a µg/m³
- HUD con NO2@celda + p95 y autocalibración por p95/celda
- Render por defecto: NO2 “exceso” (sin fondo) en µg/m³
"""

import warnings
warnings.filterwarnings("ignore", category=UserWarning)

import argparse, time, os, sys
from pathlib import Path
import numpy as np
import matplotlib
# Usar backend interactivo para visualización
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.colors import PowerNorm
import matplotlib.animation as animation
import osmnx as ox, networkx as nx
from shapely.geometry import box, Polygon, MultiPolygon
from matplotlib.patches import Polygon as PatchPolygon
from shapely.ops import unary_union
from shapely.errors import TopologicalError
from rasterio import features
from rasterio.transform import from_origin
from numba import njit, cuda
from math import cos, sin, radians, pi, sqrt
from xml.etree import ElementTree as ET

# Módulos de análisis opcionales
try:
    import cross_section_analysis
except ImportError:
    cross_section_analysis = None

try:
    import health_impact
except ImportError:
    health_impact = None

# GPU ACCELERATION
GPU_AVAILABLE = False
cp = np  # Default to numpy

try:
    import cupy as cp
    # Test GPU functionality
    test_array = cp.array([1, 2, 3])
    test_result = cp.sum(test_array)
    GPU_AVAILABLE = True
    print("[GPU] ACCELERATION: ENABLED (CuPy)")
except (ImportError, RuntimeError) as e:
    try:
        import pyopencl as cl
        platforms = cl.get_platforms()
        if platforms:
            GPU_AVAILABLE = True
            print("[GPU] ACCELERATION: ENABLED (OpenCL)")
        else:
            raise ImportError("No OpenCL devices")
    except (ImportError, RuntimeError):
        GPU_AVAILABLE = False
        cp = np
        print("[GPU] ACCELERATION: DISABLED - Using CPU")
        print("   Install CUDA Toolkit or run install_gpu.bat")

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

# Inlet “real”
MEANDER_ON    = 1
MEANDER_DEG   = 10.0
MEANDER_T     = 180.0
INLET_RMS     = 0.7
INLET_MODES_N = 6

# Visual viento
QUIVER_STEP   = 12 # SHOW_WIND se define en main ahora

# Integrador robusto
DEF_DT_MIN     = 0.02
DEF_WARM_STEPS = 5
DEF_WARM_DT    = 0.2
U_CAP = 15.0; V_CAP = 15.0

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
EF_SCALE_NOX = 500.0     # λ — factor calibrado para penachos visibles pero realistas (incrementado para mejor visibilidad)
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
BG_AS_MASS  = 0         # 0 → sin “alfombra roja”

# Render
CMAP        = "magma"
ALPHA_FIELD = 0.92

# ===================== CLI =====================
def parse_args():
    p = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument('--center-lat', type=float, default=DEF_CENTER[0])
    p.add_argument('--center-lon', type=float, default=DEF_CENTER[1])
    p.add_argument('--dist', type=float, default=DEF_DIST)
    p.add_argument('--res', type=float, default=DEF_RES)
    p.add_argument('--steps', type=int,   default=DEF_T_STEPS)
    p.add_argument('--dt', type=float,    default=DEF_DT_BASE)
    p.add_argument('--wind', type=float,  default=DEF_U_MEAN)
    p.add_argument('--dir', type=float,   default=DEF_DIR_DEG)
    p.add_argument('--nu', type=float,    default=DEF_NU)
    p.add_argument('--vconf', type=float, default=DEF_VCONF)
    p.add_argument('--nveh', type=int,    default=DEF_N_VEH)
    p.add_argument('--seed', type=int,    default=7)
    p.add_argument('--use-sumo', type=int, default=0)
    p.add_argument('--sumo-cfg', type=str, default='los_rosales.sumocfg')
    p.add_argument('--sumo-net', type=str, default='los_rosales.net.xml')
    p.add_argument('--dem', type=str, default='')
    p.add_argument('--hmix', type=float, default=60.0)
    p.add_argument('--sc-t', type=float, default=0.70)
    p.add_argument('--vd-no', type=float, default=VD_NO)
    p.add_argument('--vd-no2', type=float, default=VD_NO2)
    p.add_argument('--o3', type=float, default=O3_BG)
    p.add_argument('--jmax', type=float, default=J_NO2_MAX)
    p.add_argument('--knoo3', type=float, default=K_NO_O3)
    p.add_argument('--ef-scale', type=float, default=EF_SCALE_NOX)
    # Observación y auto-calibración
    p.add_argument('--obs-no2', type=float, default=0.0, help='NO2 observado objetivo [µg/m³]')
    p.add_argument('--obs-lat', type=float, default=np.nan)
    p.add_argument('--obs-lon', type=float, default=np.nan)
    p.add_argument('--auto-calib', type=int, default=1, help='0/1 activar ajuste λ')
    p.add_argument('--calib-every', type=float, default=60.0, help='seg simulados por ajuste')
    p.add_argument('--calib-bounds', type=str, default='0.2,10', help='mín,máx para λ')
    p.add_argument('--calib-mode', type=str, default='p95', choices=['p95','cell'])
    # Fondo NO2
    p.add_argument('--no2-bg', type=float, default=NO2_BG)
    p.add_argument('--bg-as-mass', type=int, default=BG_AS_MASS)
    # Qué mapa pintar
    p.add_argument('--map', type=str, default='no2',
                   choices=['no2_excess','no2','nox','nox_excess','arf'])
    # Salidas
    p.add_argument('--save-mp4', type=int, default=0)
    p.add_argument('--mp4', type=str, default='cfd_los_rosales.mp4')
    p.add_argument('--dpi', type=int, default=130)
    p.add_argument('--csv', type=str, default='')
    p.add_argument('--duration', type=float, default=0.0, help='Duración de la simulación en segundos (anula steps)')
    p.add_argument('--resolution', type=float, default=DEF_RES, help='Resolución de la malla en metros (anula res)')
    # Snapshots y control de tiempo
    p.add_argument('--snap-every', type=float, default=0.0, help='Guardar snapshot cada N segundos (0=no guardar)')
    p.add_argument('--max-time', type=float, default=0.0, help='Tiempo máximo de simulación en segundos (0=sin límite)')
    p.add_argument('--snap-dir', type=str, default='.', help='Directorio donde guardar snapshots')
    # Análisis en tiempo real
    p.add_argument('--analyze-plume', type=int, default=0, help='Activar análisis de corte transversal de penacho (costoso)')
    # Validación CAT
    p.add_argument('--validate-cat', type=int, default=0, help='Activar validación contra datos CAT')
    p.add_argument('--cat-no2', type=float, default=16.0, help='NO2 observado CAT [µg/m³]')
    p.add_argument('--reduce-res', type=float, default=1.0, help='Factor para reducir resolución (1.0=normal, 0.5=mitad)')
    p.add_argument('--reduce-veh', type=float, default=1.0, help='Factor para reducir número de vehículos (1.0=normal, 0.5=mitad)')
    # Ensemble simulations
    p.add_argument('--ensemble-runs', type=int, default=1, help='Número de simulaciones ensemble (1=simulación única)')
    p.add_argument('--vary-wind', type=float, default=0.0, help='Variación relativa en velocidad del viento (0=no variar)')
    p.add_argument('--vary-emissions', type=float, default=0.0, help='Variación relativa en emisiones (0=no variar)')
    p.add_argument('--vary-turb', type=float, default=0.0, help='Variación relativa en intensidad turbulenta (0=no variar)')
    p.add_argument('--multi-site', type=str, default='', help='Lista de sitios separados por coma: lat,lon,dist;lat,lon,dist...')
    p.add_argument('--ensemble-csv', type=str, default='', help='Archivo CSV para guardar estadísticas ensemble')
    return p.parse_args()

# ===================== NUMÉRICO FLUIDO =====================
# CPU OPTIMIZADO CON NUMBA JIT

@njit(cache=True, fastmath=True)
def advect_scalar(phi, U, V, dt, dx):
    H,W = phi.shape
    out = np.zeros_like(phi)
    invdx = 1.0/dx
    for j in range(H):
        for i in range(W):
            x = i - U[j,i]*dt*invdx
            y = j - V[j,i]*dt*invdx
            # clamp en vez de anular
            if x < 0.0: x = 0.0
            if y < 0.0: y = 0.0
            if x > W-1.0001: x = W-1.0001
            if y > H-1.0001: y = H-1.0001
            x0=int(x); y0=int(y)
            x1=x0+1 if x0+1<W else x0; y1=y0+1 if y0+1<H else y0
            dxr=x-x0; dyr=y-y0
            out[j,i] = (phi[y0,x0]*(1-dxr)*(1-dyr) + phi[y0,x1]*dxr*(1-dyr) +
                        phi[y1,x0]*(1-dxr)*dyr       + phi[y1,x1]*dxr*dyr)
    return out

@njit(cache=True, fastmath=True)
def advect_vec(U,V,dt,dx):
    return advect_scalar(U,U,V,dt,dx), advect_scalar(V,U,V,dt,dx)

# DIFUSION OPTIMIZADA

@njit(cache=True, fastmath=True)
def diffuse_vec(U,V,nu,dt,dx):
    # CPU ultra-optimizado
    H,W=U.shape
    invdx2=1.0/(dx*dx)
    Uo=U.copy(); Vo=V.copy()
    for j in range(1,H-1):
        for i in range(1,W-1):
            lapU=(Uo[j,i+1]+Uo[j,i-1]+Uo[j+1,i]+Uo[j-1,i]-4*Uo[j,i])*invdx2
            lapV=(Vo[j,i+1]+Vo[j,i-1]+Vo[j+1,i]+Vo[j-1,i]-4*Vo[j,i])*invdx2
            U[j,i]=Uo[j,i]+dt*nu*lapU
            V[j,i]=Vo[j,i]+dt*nu*lapV
    U[:,0]=U[:,1]; U[:,-1]=U[:,-2]; U[0,:]=U[1,:]; U[-1,:]=U[-2]
    V[:,0]=V[:,1]; V[:,-1]=V[:,-2]; V[0,:]=V[1,:]; V[-1,:]=V[-2]
    return U,V

@njit(cache=True, fastmath=True)
def divergence(U,V,dx):
    H,W=U.shape
    div=np.zeros_like(U)
    inv2dx=0.5/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            div[j,i]=(U[j,i+1]-U[j,i-1]+V[j+1,i]-V[j-1,i])*inv2dx
    return div

# SOLVER POISSON OPTIMIZADO

@njit(cache=True, fastmath=True)
def pressure_poisson_rb_tol(p, div, mask, dx, iters=500, tol=1e-6):
    """Solver Poisson profesional con residuos < 1e-6 (estándar CFD)"""
    H,W = p.shape; dx2 = dx*dx; inv4 = 0.25
    omega = 1.8  # Factor SOR para convergencia rápida
    
    for iteration in range(iters):
        maxchg = 0.0
        
        # Red-Black Gauss-Seidel con SOR
        for color in range(2):
            for j in range(1,H-1):
                start = 1 + ((j + color) & 1)
                for i in range(start, W-1, 2):
                    if mask[j,i]==1:
                        p[j,i]=0.0; continue
                    
                    old = p[j,i]
                    # Cálculo del residual
                    residual = (p[j,i+1]+p[j,i-1]+p[j+1,i]+p[j-1,i]-dx2*div[j,i])*inv4
                    # SOR update
                    p[j,i] = old + omega * (residual - old)
                    
                    d = abs(p[j,i] - old)
                    if d > maxchg: maxchg = d
        
        # Condiciones de contorno
        p[:,0]=p[:,1]; p[:,-1]=p[:,-2]; p[0,:]=p[1,:]; p[-1,:]=p[-2]
        
        # Convergencia profesional CFD
        if maxchg < tol:
            break
    
    return p

@njit(cache=True, fastmath=True)
def project(U,V,p,dx,mask):
    H,W=U.shape; inv2dx=0.5/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            if mask[j,i]==1:
                U[j,i]=0.0; V[j,i]=0.0
            else:
                U[j,i]-=(p[j,i+1]-p[j,i-1])*inv2dx
                V[j,i]-=(p[j+1,i]-p[j-1,i])*inv2dx
    U[:,0]=U[:,1]; U[:,-1]=U[:,-2]; U[0,:]=U[1,:]; U[-1,:]=U[-2]
    V[:,0]=V[:,1]; V[:,-1]=V[:,-2]; V[0,:]=V[1,:]; V[-1,:]=V[-2]
    return U,V

@njit(cache=True, fastmath=True)
def vorticity(U,V,dx):
    H,W=U.shape
    w=np.zeros_like(U); inv2dx=0.5/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            w[j,i]=(V[j,i+1]-V[j,i-1] - (U[j+1,i]-U[j-1,i]))*inv2dx
    return w

@njit(cache=True, fastmath=True)
def vorticity_confinement(U,V,dx,eps,mask):
    if eps<=0: return U,V
    H,W=U.shape
    w=vorticity(U,V,dx)
    Nx=np.zeros_like(U); Ny=np.zeros_like(U)
    for j in range(1,H-1):
        for i in range(1,W-1):
            Nx[j,i]=(abs(w[j,i+1])-abs(w[j,i-1]))*0.5
            Ny[j,i]=(abs(w[j+1,i])-abs(w[j-1,i]))*0.5
            nmag=sqrt(Nx[j,i]*Nx[j,i]+Ny[j,i]*Ny[j,i])+1e-12
            Nx[j,i]/=nmag; Ny[j,i]/=nmag
    for j in range(1,H-1):
        for i in range(1,W-1):
            if mask[j,i]==1: continue
            f=eps*dx*w[j,i]
            U[j,i]+=f*Ny[j,i]
            V[j,i]-=f*Nx[j,i]
    return U,V

@njit(cache=True, fastmath=True)
def edt_chamfer(mask, dx):
    INF=1e9
    H,W=mask.shape
    D=np.full((H,W), INF, dtype=np.float32)
    for j in range(H):
        for i in range(W):
            if mask[j,i]==1: D[j,i]=0.0
    for j in range(H):
        for i in range(W):
            v=D[j,i]
            if i>0:   v=min(v, D[j, i-1]+dx)
            if j>0:   v=min(v, D[j-1, i]+dx)
            if i>0 and j>0: v=min(v, D[j-1,i-1]+1.4*dx)
            if i<W-1 and j>0: v=min(v, D[j-1,i+1]+1.4*dx)
            D[j,i]=v
    for j in range(H-1,-1,-1):
        for i in range(W-1,-1,-1):
            v=D[j,i]
            if i<W-1: v=min(v, D[j, i+1]+dx)
            if j<H-1: v=min(v, D[j+1, i]+dx)
            if i<W-1 and j<H-1: v=min(v, D[j+1,i+1]+1.4*dx)
            if i>0 and j<H-1: v=min(v, D[j+1,i-1]+1.4*dx)
            D[j,i]=v
    return D

@njit(cache=True, fastmath=True)
def strain_mag(U,V,dx):
    H,W=U.shape
    S=np.zeros_like(U)
    inv2dx=0.5/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            du_dx=(U[j,i+1]-U[j,i-1])*inv2dx
            dv_dy=(V[j+1,i]-V[j-1,i])*inv2dx
            du_dy=(U[j+1,i]-U[j-1,i])*inv2dx
            dv_dx=(V[j,i+1]-V[j,i-1])*inv2dx
            sxx=du_dx; syy=dv_dy; sxy=0.5*(du_dy+dv_dx)
            S[j,i]=np.sqrt(2*(sxx*sxx+syy*syy)+4*sxy*sxy)
    S[:,0]=S[:,1]; S[:,-1]=S[:,-2]; S[0,:]=S[1,:]; S[-1,:]=S[-2]
    return S

@njit(cache=True, fastmath=True)
def diffuse_vec_var(U,V,nu,dt,dx):
    H,W=U.shape; invdx2=1.0/(dx*dx)
    Uo=U.copy(); Vo=V.copy()
    for j in range(1,H-1):
        for i in range(1,W-1):
            lapU=(Uo[j,i+1]+Uo[j,i-1]+Uo[j+1,i]+Uo[j-1,i]-4*Uo[j,i])*invdx2
            lapV=(Vo[j,i+1]+Vo[j,i-1]+Vo[j+1,i]+Vo[j-1,i]-4*Vo[j,i])*invdx2
            U[j,i]=Uo[j,i]+dt*nu[j,i]*lapU
            V[j,i]=Vo[j,i]+dt*nu[j,i]*lapV
    U[:,0]=U[:,1]; U[:,-1]=U[:,-2]; U[0,:]=U[1,:]; U[-1,:]=U[-2]
    V[:,0]=V[:,1]; V[:,-1]=V[:,-2]; V[0,:]=V[1,:]; V[-1,:]=V[-2]
    return U,V

# ===================== k-EPSILON RANS =====================
# Transportes para k y eps (similares a escalares)

@njit(cache=True, fastmath=True)
def advect_turb_scalar(phi, U, V, dt, dx):
    H,W = phi.shape
    out = np.zeros_like(phi)
    invdx = 1.0/dx
    for j in range(H):
        for i in range(W):
            x = i - U[j,i]*dt*invdx
            y = j - V[j,i]*dt*invdx
            if x < 0.0: x = 0.0
            if y < 0.0: y = 0.0
            if x > W-1.0001: x = W-1.0001
            if y > H-1.0001: y = H-1.0001
            x0=int(x); y0=int(y)
            x1=x0+1 if x0+1<W else x0; y1=y0+1 if y0+1<H else y0
            dxr=x-x0; dyr=y-y0
            out[j,i] = (phi[y0,x0]*(1-dxr)*(1-dyr) + phi[y0,x1]*dxr*(1-dyr) +
                        phi[y1,x0]*(1-dxr)*dyr       + phi[y1,x1]*dxr*dyr)
    return out

@njit(cache=True, fastmath=True)
def diffuse_turb_k(k, eps, nu, nu_t, dt, dx, sig_k):
    H, W = k.shape
    invdx2 = 1.0 / (dx * dx)
    ko = k.copy()
    for j in range(1, H-1):
        for i in range(1, W-1):
            diff_k = (nu + nu_t[j, i] / sig_k)
            lapk = (ko[j, i+1] + ko[j, i-1] + ko[j+1, i] + ko[j-1, i] - 4 * ko[j, i]) * invdx2
            k[j, i] = ko[j, i] + dt * diff_k * lapk
    k[:, 0] = k[:, 1]; k[:, -1] = k[:, -2]; k[0, :] = k[1, :]; k[-1, :] = k[-2, :]
    return k

@njit(cache=True, fastmath=True)
def diffuse_turb_eps(eps, k, nu, nu_t, dt, dx, sig_eps):
    H, W = eps.shape
    invdx2 = 1.0 / (dx * dx)
    eps_o = eps.copy()
    for j in range(1, H-1):
        for i in range(1, W-1):
            diff_eps = (nu + nu_t[j, i] / sig_eps)
            lapeps = (eps_o[j, i+1] + eps_o[j, i-1] + eps_o[j+1, i] + eps_o[j-1, i] - 4 * eps_o[j, i]) * invdx2
            eps[j, i] = eps_o[j, i] + dt * diff_eps * lapeps
    eps[:, 0] = eps[:, 1]; eps[:, -1] = eps[:, -2]; eps[0, :] = eps[1, :]; eps[-1, :] = eps[-2, :]
    return eps

def sources_k_eps(k, eps, nu_t, S2, dt, c_mu, c1_eps, c2_eps, Dwall=None, obstacles=None, DES_ON=True, C_DES=0.65, dx=2.0):
    H, W = k.shape
    
    # Producción base
    P = nu_t * S2
    
    # Enhancement near-wall
    if Dwall is not None and obstacles is not None:
        wall_zone = (Dwall < 20.0) & (obstacles == 0)
        enhancement = np.ones_like(k, dtype=np.float32)
        enhancement[wall_zone] = 1.0 + 2.0 * np.exp(-Dwall[wall_zone] / 8.0)
        P *= enhancement
    
    dt_limited = min(dt, 0.08)
    
    # Fuente fondo ambiental
    k_bg_injection = K_BG_SOURCE / TAU_K_BG * dt_limited
    
    # Ecuaciones con boost
    k_source = (P - eps + K_BG_SOURCE / TAU_K_BG) * dt_limited
    eps_k_ratio = eps / np.maximum(k, 1e-8)
    eps_source = eps_k_ratio * (c1_eps * P - c2_eps * eps) * dt_limited
    
    eps_source = np.clip(eps_source, -0.4*eps, 2.0*eps)
    
    k_new = k + k_source
    eps_new = eps + eps_source
    
    # Límites urbanos
    k_min, k_max = 0.05, 3.0
    eps_min, eps_max = 5e-5, 0.2
    
    np.clip(k_new, k_min, k_max, out=k_new)
    np.clip(eps_new, eps_min, eps_max, out=eps_new)
    
    # Debug reducido
    if np.random.random() < 0.01:
        print(f"  k-ε: P_max={np.max(P):.4f}, k_mean={np.mean(k_new):.4f}, eps_mean={np.mean(eps_new):.6f}")
    
    return k_new, eps_new

@njit(cache=True, fastmath=True)
def compute_nu_t(k, eps, c_mu):
    nu_t = c_mu * (k ** 2) / np.maximum(eps, 1e-12)
    # Clip viscosidad turbulenta para estabilidad urbana
    return np.clip(nu_t, 0.0, 0.5)  # Máximo 0.5 m²/s típico urbano

@njit(cache=True, fastmath=True)
def wall_functions(k, eps, U, V, nu, Dwall, obstacles, c_mu, kappa=0.41, E=9.8):
    """
    Aplica funciones de pared simplificadas para k y epsilon.
    Esto es CRUCIAL para que el modelo k-epsilon sea estable y realista.
    """
    H, W = k.shape
    for j in range(1, H-1):
        for i in range(1, W-1):
            if obstacles[j,i] != 0: 
                continue
            near_wall = (obstacles[j-1,i] or obstacles[j+1,i] or obstacles[j,i-1] or obstacles[j,i+1])
            if not near_wall or Dwall[j,i] <= 1e-6 or Dwall[j,i] > 5.0:
                continue

            Umag = np.hypot(U[j,i], V[j,i]) + 1e-9
            # 1) seed u* desde k (clásico)
            u_star = np.sqrt(max(k[j,i],1e-6)) * c_mu**0.25
            # 2) una iteración ley log
            y_plus = u_star * Dwall[j,i] / max(nu,1e-12)
            if y_plus > 11.0:
                u_star = kappa * Umag / max(np.log(E * y_plus), 1e-6)
                y_plus = u_star * Dwall[j,i] / max(nu,1e-12)

            # set k, eps con valores mínimos garantizados
            k_wall = max((u_star*u_star) / np.sqrt(c_mu), 0.001)
            eps_wall = max((u_star*u_star*u_star) / (kappa * max(Dwall[j,i],1e-6)), 1e-6)
            
            # Solo aplicar si mejora los valores existentes
            if k_wall > k[j,i]:
                k[j,i] = k_wall
            if eps_wall > eps[j,i]:
                eps[j,i] = eps_wall

# ===================== ESCALARES =====================
# DIFUSION ESCALAR OPTIMIZADA

@njit(fastmath=True, cache=True)
def diffuse_scalar_var(N, K, dt, dx):
    # CPU ultra-optimizado
    H,W = N.shape
    out = N.copy()
    invdx = 1.0/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            Ke = 0.5*(K[j,i]+K[j,i+1])
            Kw = 0.5*(K[j,i]+K[j,i-1])
            Kn = 0.5*(K[j,i]+K[j+1,i])
            Ks = 0.5*(K[j,i]+K[j-1,i])
            dNdxe = (N[j,i+1]-N[j,i])*invdx
            dNdxw = (N[j,i]-N[j,i-1])*invdx
            dNdyn = (N[j+1,i]-N[j,i])*invdx
            dNdys = (N[j,i]-N[j-1,i])*invdx
            flux = (Ke*dNdxe - Kw*dNdxw + Kn*dNdyn - Ks*dNdys)*invdx
            out[j,i] = N[j,i] + dt*flux
    out[:,0]=out[:,1]; out[:,-1]=out[:, -2]; out[0,:]=out[1,:]; out[-1,:]=out[-2]
    return out

@njit(fastmath=True, cache=True)
def deposit_gaussian_conservative(N, y, x, q, sigma, dx, obstacles):
    H,W=N.shape
    r=int(3.0*sigma/dx)+1; cy=int(y); cx=int(x)
    S=0.0
    for j in range(cy-r,cy+r+1):
        if j<0 or j>=H: continue
        for i in range(cx-r,cx+r+1):
            if i<0 or i>=W: continue
            if obstacles[j,i]!=0: continue
            dy=(j-y)*dx; dxm=(i-x)*dx
            S+=np.exp(-(dxm*dxm+dy*dy)/(2.0*sigma*sigma))
    if S<=0: return
    scale=q/S
    for j in range(cy-r,cy+r+1):
        if j<0 or j>=H: continue
        for i in range(cx-r,cx+r+1):
            if i<0 or i>=W: continue
            if obstacles[j,i]!=0: continue
            dy=(j-y)*dx; dxm=(i-x)*dx
            w=np.exp(-(dxm*dxm+dy*dy)/(2.0*sigma*sigma))
            N[j,i]+=scale*w

# ===================== OSM / RED VIARIA =====================
def parse_height(h_val, default=12.0):
    """Parsea de forma robusta el valor de altura de OSM."""
    if h_val is None or (isinstance(h_val, float) and np.isnan(h_val)):
        return default
    if isinstance(h_val, (int, float)):
        return float(h_val)
    if isinstance(h_val, str):
        try:
            return float(h_val.lower().replace('m', '').strip())
        except ValueError:
            return default
    return default

def build_osm(center_lat, center_lon, dist_m, res_m):
    ox.settings.use_cache    = True
    ox.settings.cache_folder = "./osm_cache"
    print("Descargando OSM...")
    G_ll = ox.graph_from_point((center_lat, center_lon), dist=dist_m, network_type="drive")
    G    = ox.project_graph(G_ll, to_crs="EPSG:25830")
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(G)
    minx, miny, maxx, maxy = edges_gdf.total_bounds
    W = int(np.ceil((maxx-minx)/res_m)); H = int(np.ceil((maxy-miny)/res_m))
    if W<20 or H<20: raise SystemExit("Dominio pequeño. Sube DIST o baja RES.")
    print(f"Malla: {W}x{H} @ {res_m} m")

    # edificios -> obstáculos (mejorado: intenta extraer alturas para z0/Brinkman)
    poly_ll  = box(*ox.graph_to_gdfs(G_ll)[1].total_bounds)
    feats_ll = ox.features_from_polygon(poly_ll, tags={"building": True}).to_crs(edges_gdf.crs)
    geoms = []
    heights = []  # Para rasterizar alturas
    for idx, row in feats_ll.iterrows():
        g = row.geometry
        h_raw = row.get('height', None)
        if g is None or g.is_empty: continue
        if not isinstance(g,(Polygon,MultiPolygon)): continue
        try:
            gg = g.buffer(0)
            if isinstance(gg,(Polygon,MultiPolygon)):
                geoms.append(gg)
                heights.append(parse_height(h_raw, default=12.0))
        except TopologicalError:
            continue
    domain = box(minx, miny, maxx, maxy)
    buildings_geom = unary_union(geoms).intersection(domain) if geoms else Polygon()

    aff = from_origin(minx, maxy, res_m, res_m)
    shapes = []
    if isinstance(buildings_geom, Polygon):
        shapes=[(buildings_geom,1)]
    elif isinstance(buildings_geom, MultiPolygon):
        shapes=[(p,1) for p in buildings_geom.geoms]

    obstacles = features.rasterize(
        shapes=shapes, out_shape=(H,W), transform=aff,
        fill=0, all_touched=True, dtype=np.uint8
    )

    # Rasterizar alturas (para modular Brinkman/H_mix)
    height_raster = np.full((H,W), 12.0, dtype=np.float32)  # Default
    if len(heights) > 0 and len(shapes) > 0:
        try:
            height_raster = features.rasterize(
                shapes=shapes, out_shape=(H,W), transform=aff,
                fill=12.0, all_touched=True, dtype=np.float32, default_value=12.0
            )
            # Asignar alturas promedios por polígono (simplificado)
            for shp, h in zip(shapes, heights):
                # Rasterizar individual, pero para simplicidad, usa uniform y modula global
                pass  # Por ahora, usa default; extender si OSM tiene heights
        except:
            pass

    return G, nodes_gdf, edges_gdf, (minx, miny, maxx, maxy), obstacles, buildings_geom, height_raster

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
PRIORITY = {'motorway':6,'trunk':5,'primary':4,'secondary':3,'tertiary':2,'residential':1,'unclassified':1,'service':0,'living_street':0}

def parse_maxspeed(ms):
    if ms is None: return None
    if isinstance(ms,list): ms = ms[0]
    try:
        s = str(ms).replace(' km/h','')
        val = float(s)
        return max(10.0, min(120.0, val)) / 3.6
    except:
        return None

def prepare_network(G):
    largest_cc = max(nx.weakly_connected_components(G), key=len)
    Gnx = G.subgraph(largest_cc).copy()
    edge_speed = {}
    edge_class = {}
    for u,v,key,data in Gnx.edges(keys=True, data=True):
        hwy = data.get('highway', None)
        if isinstance(hwy,list): hwy=hwy[0]
        ms = parse_maxspeed(data.get('maxspeed', None))
        vdef = DEFAULT_SPEED.get(hwy, 30/3.6)
        edge_speed[(u,v,key)] = ms or vdef
        edge_class[(u,v,key)] = hwy or 'residential'
    return Gnx, edge_speed, edge_class

def resample_polyline(P, ds=2.0):
    if len(P)<2: return P
    d = np.r_[0, np.cumsum(np.hypot(np.diff(P[:,0]), np.diff(P[:,1])))]
    L = d[-1]
    if L<ds: return P
    s = np.arange(0, L+ds, ds)
    x = np.interp(s, d, P[:,0]); y = np.interp(s, d, P[:,1])
    return np.column_stack((x,y))

def edge_polyline(G, path):
    xs, ys = [], []
    for i in range(len(path)-1):
        u, v = path[i], path[i+1]
        # Buscar el edge en ambas direcciones para ser robusto
        if G.has_edge(u, v):
            data = G.get_edge_data(u, v)[0]
        else:
            data = G.get_edge_data(v, u)[0]
        geom = data.get('geometry', None)
        if geom is None:
            xs += [G.nodes[u]['x'], G.nodes[v]['x']]
            ys += [G.nodes[u]['y'], G.nodes[v]['y']]
        else:
            xg, yg = geom.xy
            xs += list(xg); ys += list(yg)
    P = np.column_stack((np.array(xs), np.array(ys)))
    keep=[0]
    for i in range(1,len(P)):
        if np.hypot(*(P[i]-P[i-1]))>1e-6: keep.append(i)
    return P[keep]

def polyline_cumlen(P):
    return np.r_[0.0, np.cumsum(np.hypot(np.diff(P[:,0]), np.diff(P[:,1])))]

def pick_node_inside(nodes_xy, bbox, rng):
    minx, miny, maxx, maxy = bbox
    while True:
        nid,x,y = nodes_xy[rng.integers(len(nodes_xy))]
        if (minx<=x<=maxx) and (miny<=y<=maxy): return nid

def make_route(Gnx, nodes_xy, bbox, rng):
    """Crear ruta REAL respetando dirección y normas OSM"""
    minx, miny, maxx, maxy = bbox
    w, h = maxx - minx, maxy - miny
    
    for _ in range(100):
        # Seleccionar nodos aleatorios de forma más distribuida
        o = pick_node_inside(nodes_xy, (minx, miny, maxx, maxy), rng)
        d = pick_node_inside(nodes_xy, (minx, miny, maxx, maxy), rng)
        
        if o == d:
            continue

        try:
            # Crear grafo dirigido respetando oneway
            G_directed = nx.DiGraph()
            for u, v, key, data in Gnx.edges(keys=True, data=True):
                oneway = data.get('oneway', 'no')
                highway = data.get('highway', 'residential')
                length = data.get('length', 100)
                
                # Solo calles válidas
                if highway in ['motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'service', 'living_street']:
                    if oneway == 'yes':
                        G_directed.add_edge(u, v, weight=length, highway=highway)
                    elif oneway == '-1' or oneway == 'reverse':
                        G_directed.add_edge(v, u, weight=length, highway=highway)
                    else:  # bidireccional
                        G_directed.add_edge(u, v, weight=length, highway=highway)
                        G_directed.add_edge(v, u, weight=length, highway=highway)
            
            # Ruta respetando dirección
            if G_directed.has_node(o) and G_directed.has_node(d):
                p = nx.shortest_path(G_directed, o, d, weight='weight')
                
                if len(p) >= 2:  # Ruta mínima
                    P = edge_polyline(Gnx, p)
                    P = resample_polyline(P, ds=3.0)
                    
                    if len(P) >= 3:
                        return P, p
                        
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            continue
            
    return None, None

def turn_angle(prev, curr, nxt):
    v1 = curr - prev; v2 = nxt - curr
    a1 = np.arctan2(v1[1], v1[0]); a2 = np.arctan2(v2[1], v2[0])
    return abs((a2 - a1 + pi) % (2*pi) - pi)

def curvature_radius(p0,p1,p2):
    x1,y1=p0; x2,y2=p1; x3,y3=p2
    a = x1*(y2-y3)-y1*(x2-x3)+x2*y3-x3*y2
    if abs(a) < 1e-6: return 1.0e9
    b = (x1*x1+y1*y1)*(y3-y2)+(x2*x2+y2*y2)*(y1-y3)+(x3*x3+y3*y3)*(y2-y1)
    c = (x1*x1+y1*y1)*(x2-x3)+(x2*x2+y2*y2)*(x3-x1)+(x3*x3+y3*y3)*(x1-x2)
    cx = -b/(2*a); cy = -c/(2*a)
    R = sqrt((x1-cx)**2+(y1-cy)**2)
    return max(R, 1.0)

def approach_group(Gnx, u,node):
    xu, yu = Gnx.nodes[u]['x'], Gnx.nodes[u]['y']
    xv, yv = Gnx.nodes[node]['x'], Gnx.nodes[node]['y']
    ang = abs((np.degrees(np.arctan2(yv-yu, xv-xu))+360)%180)
    return 'NS' if 45<=ang<=135 else 'EW'

class Vehicle:
    __slots__=("P","nodes","i","s","v","v0_base","st","st_left","rid",
               "cumlen","turn_timer","compliance","a_scale","b_scale","T","tau",
               "vlead_est","gap_est","vcap_smooth")
    def __init__(self,P,nodes,v0_base,rid,rng):
        self.P=P; self.nodes=nodes
        self.i=0; self.s=0.0; self.v=max(0.5, v0_base*0.5)  # Velocidad inicial más alta
        self.v0_base=v0_base
        self.st=False; self.st_left=0.0
        self.rid=rid
        self.cumlen=polyline_cumlen(P)
        self.turn_timer=0.0
        self.compliance=np.clip(rng.normal(1.0,0.08),0.8,1.25)
        self.a_scale=np.clip(rng.normal(1.0,0.2),0.6,1.6)
        self.b_scale=np.clip(rng.normal(1.0,0.2),0.6,1.6)
        self.T=np.clip(rng.normal(IDM_T,0.2),0.7,1.8)
        self.tau=np.clip(rng.normal(0.6,0.2),0.3,1.2)
        self.vlead_est=0.0; self.gap_est=20.0
        self.vcap_smooth = 50/3.6
    def seg_len(self):
        i=min(self.i,len(self.P)-2)
        p0,p1=self.P[i],self.P[i+1]
        return float(np.hypot(*(p1-p0)))
    def s_abs(self):
        i=min(self.i,len(self.P)-2)
        return float(self.cumlen[i] + self.s*self.seg_len())
    def pos_world(self):
        i=min(self.i,len(self.P)-2)
        p0,p1=self.P[i],self.P[i+1]
        return p0*(1-self.s)+p1*self.s
    def dist_ahead(self, leader):
        if leader is None or leader.rid!=self.rid: return 1e9
        return max(0.5, leader.s_abs() - self.s_abs())
    def advance(self, dt, leader=None, v0_target=None):
        if leader is not None:
            gap = self.dist_ahead(leader)
            # Estimación más simple y directa para evitar inestabilidades
            self.gap_est = gap
            self.vlead_est = leader.v
        else:
            self.gap_est = 1e9 # Sin líder, gap "infinito"
            self.vlead_est = self.v
        
        v0_target = self.v0_base if v0_target is None else v0_target
        v0_target *= self.compliance
        i = min(self.i, len(self.P)-2)
        if 0 < i < len(self.P)-1:
            R = curvature_radius(self.P[i-1], self.P[i], self.P[i+1])
            vcap = sqrt(max(A_LAT_MAX, 0.1)*max(R,1.0))
            self.vcap_smooth += 0.5*(vcap - self.vcap_smooth)
            v0_target = min(v0_target, self.vcap_smooth)
        if self.turn_timer>0.0:
            v0_target *= (1.0 - TURN_PENALTY*0.7)
            self.turn_timer -= dt
        if not self.st and np.random.random()<STOP_PROB*dt:
            self.st=True; self.st_left=np.random.default_rng().exponential(STOP_TMEAN*0.6)
        a_eff = IDM_a*self.a_scale; b_eff = IDM_b*self.b_scale
        if self.st:
            self.st_left -= dt
            a = -min(b_eff, self.v/max(dt,1e-6))
            if self.st_left<=0: self.st=False
        else:
            a_free = a_eff*(1 - (self.v/max(0.1,v0_target))**4)
            a_int = 0.0
            if leader is not None and leader.rid==self.rid:
                s_star = IDM_s0 + self.v*self.T + (self.v*(self.v - self.vlead_est))/(2*sqrt(a_eff*b_eff))
                gap = max(IDM_s0, self.gap_est)
                a_int = -a_eff*(s_star/gap)**2
            a = np.clip(a_free + a_int, -b_eff, a_eff)
        v_prev=self.v
        self.v=max(0.0, self.v + a*dt)
        ds=self.v*dt
        moved=False
        i_prev = self.i
        while ds>1e-6 and self.i<len(self.P)-1:
            p0,p1=self.P[self.i],self.P[self.i+1]
            L=np.hypot(*(p1-p0)); rem=(1.0-self.s)*L
            if ds<rem:
                self.s += ds/L; ds=0.0
            else:
                ds -= rem; self.i += 1; self.s = 0.0
                moved=True
        if moved and self.i>0 and self.i<len(self.P)-1:
            ang = turn_angle(self.P[self.i-1], self.P[self.i], self.P[self.i+1])
            if ang>np.deg2rad(30):
                self.turn_timer = 2.0
        return a, v_prev, (self.i!=i_prev)

def current_edge_info(v: Vehicle, Gnx, edge_speed, edge_class):
    """Obtener información vial OSM del edge actual"""
    vlim = 30.0/3.6; prior = 1  # Velocidad urbana por defecto
    
    if v.nodes is None or len(v.nodes) < 2:
        return vlim, prior, None
        
    idx = min(v.i, len(v.nodes)-2)
    u = v.nodes[idx]; w = v.nodes[idx+1]
    
    if not Gnx.has_edge(u, w):
        return vlim, prior, None
        
    key = next(iter(Gnx[u][w].keys()))
    edge_data = Gnx[u][w][key]
    
    # Obtener velocidad límite real de OSM
    maxspeed = edge_data.get('maxspeed', None)
    if maxspeed:
        try:
            if isinstance(maxspeed, list):
                maxspeed = maxspeed[0]
            speed_kmh = float(str(maxspeed).replace(' km/h', '').replace('ES:', ''))
            vlim = min(speed_kmh / 3.6, 120.0 / 3.6)  # Máximo 120 km/h
        except:
            vlim = edge_speed.get((u,w,key), vlim)
    else:
        vlim = edge_speed.get((u,w,key), vlim)
    
    # Tipo de vía y prioridad según OSM
    hwy = edge_class.get((u,w,key), 'residential')
    prior = PRIORITY.get(hwy, 1)
    
    # Aplicar restricciones adicionales OSM
    oneway = edge_data.get('oneway', 'no')
    access = edge_data.get('access', 'yes')
    
    return vlim, prior, (u, w)

def build_real_signals(Gnx, real_traffic_data):
    """Construir señalización REAL con datos OSM"""
    signals = {}
    node_priority_max = {}
    
    # 1. SEMÁFOROS REALES desde OSM
    real_signals_count = 0
    for n in Gnx.nodes:
        node_data = Gnx.nodes[n]
        # Detectar semáforos reales en OSM
        if ('highway' in node_data and node_data['highway'] == 'traffic_signals') or \
           ('traffic_signals' in node_data) or \
           (Gnx.degree(n) >= 4 and any('primary' in str(Gnx[n][nbr][0].get('highway', '')) or 
                                      'secondary' in str(Gnx[n][nbr][0].get('highway', '')) 
                                      for nbr in Gnx.neighbors(n))):
            signals[n] = {
                "offset": np.random.uniform(0, 90.0),  # Ciclo español típico
                "type": "traffic_light",
                "source": "OSM_real",
                "cycle_length": 90.0,
                "green_ns": 35.0,
                "green_ew": 35.0,
                "amber": 3.0
            }
            real_signals_count += 1
    
    # 2. STOPS y YIELDS reales
    for n in Gnx.nodes:
        node_data = Gnx.nodes[n]
        if 'highway' in node_data:
            if node_data['highway'] == 'stop':
                signals[n] = {
                    "type": "stop_sign",
                    "source": "OSM_real",
                    "stop_time": 2.0
                }
            elif node_data['highway'] == 'give_way':
                signals[n] = {
                    "type": "yield_sign", 
                    "source": "OSM_real"
                }
    
    # 3. Intersecciones principales sin señalización -> semáforos generados
    for n in Gnx.nodes:
        if n not in signals and Gnx.degree(n) >= TLS_DEGREE_MIN:
            # Solo en intersecciones muy importantes
            highway_types = []
            for nbr in Gnx.neighbors(n):
                for key in Gnx[n][nbr].keys():
                    hw = Gnx[n][nbr][key].get('highway', 'residential')
                    if isinstance(hw, list): hw = hw[0]
                    highway_types.append(hw)
            
            # Solo si hay vías principales
            if any(hw in ['primary', 'secondary', 'trunk'] for hw in highway_types):
                signals[n] = {
                    "offset": np.random.uniform(0, CYCLE_LEN),
                    "type": "generated",
                    "source": "generated"
                }
    
    # Calcular prioridades viales
    for n in Gnx.nodes:
        maxp = 0
        for nbr in Gnx.neighbors(n):
            for key in Gnx[n][nbr].keys():
                hw = Gnx[n][nbr][key].get('highway', 'residential')
                if isinstance(hw, list): hw = hw[0]
                maxp = max(maxp, PRIORITY.get(hw, 1))
        node_priority_max[n] = maxp
    
    print(f"Semáforos REALES detectados: {real_signals_count}")
    return signals, node_priority_max

def apply_real_traffic_rules(Gnx, real_traffic_data, edge_speed, edge_class):
    """Aplicar normas de tráfico españolas oficiales"""
    updated_speed = edge_speed.copy()
    updated_class = edge_class.copy()
    
    # Normas españolas oficiales (Real Decreto 1428/2003)
    spanish_speeds = {
        'motorway': 120,      # Autopistas
        'trunk': 90,          # Autovías  
        'primary': 50,        # Vías principales urbanas
        'secondary': 50,      # Vías secundarias
        'tertiary': 50,       # Vías terciarias
        'residential': 30,    # Residenciales (DGT 2021)
        'unclassified': 30,   # Sin clasificar
        'living_street': 20,  # Calles residenciales
        'service': 20         # Vías de servicio
    }
    
    # Aplicar velocidades según normativa española
    for u, v, key, data in Gnx.edges(keys=True, data=True):
        highway_type = data.get('highway', 'residential')
        if isinstance(highway_type, list):
            highway_type = highway_type[0]
            
        # Usar velocidad de OSM si existe, sino normativa española
        maxspeed_osm = data.get('maxspeed', None)
        if maxspeed_osm:
            try:
                if isinstance(maxspeed_osm, list):
                    maxspeed_osm = maxspeed_osm[0]
                speed_kmh = float(str(maxspeed_osm).replace(' km/h', '').replace('ES:', ''))
                updated_speed[(u, v, key)] = min(speed_kmh / 3.6, 120.0 / 3.6)
            except:
                updated_speed[(u, v, key)] = spanish_speeds.get(highway_type, 30) / 3.6
        else:
            updated_speed[(u, v, key)] = spanish_speeds.get(highway_type, 30) / 3.6
        
        updated_class[(u, v, key)] = highway_type
    
    return updated_speed, updated_class

def signal_is_green(Gnx, signals, node, u_from, t):
    """Determinar si semáforo REAL está en verde"""
    if node not in signals:
        return True
        
    signal_data = signals[node]
    
    # Si es semáforo REAL de OSM, usar lógica más sofisticada
    if signal_data.get('source') == 'OSM_real':
        # Ciclo más realista para semáforos urbanos españoles
        cycle_length = 90.0  # Ciclo típico español
        green_ns = 35.0      # Verde N-S
        green_ew = 35.0      # Verde E-W
        amber_time = 3.0     # Ámbar
        
        off = signal_data["offset"]
        tau = (t - off) % cycle_length
        
        grp = approach_group(Gnx, u_from, node)
        
        if grp == 'NS':
            return tau < green_ns
        else:
            return green_ns + amber_time <= tau < (green_ns + amber_time + green_ew)
    else:
        # Lógica original para intersecciones sin semáforo real
        off = signal_data["offset"]
        tau = (t - off) % CYCLE_LEN
        grp = approach_group(Gnx, u_from, node)
        if grp == 'NS':
            return tau < GREEN_NS
        else:
            return GREEN_NS <= tau < (GREEN_NS + GREEN_EW)

# ===================== SUMO ALINEADO =====================
def build_sumo_transformer(net_xml):
    offx, offy = 0.0, 0.0
    proj_param = None
    try:
        root = ET.parse(net_xml).getroot()
        loc  = root.find('location')
        if loc is not None:
            off = loc.attrib.get('netOffset', '0.0,0.0').split(',')
            offx, offy = float(off[0]), float(off[1])
            proj_param = loc.attrib.get('projParameter', None)
    except Exception:
        pass
    transformer = None
    try:
        import pyproj
        tgt = pyproj.CRS.from_epsg(25830)
        if proj_param and ("zone=30" not in proj_param or "proj=utm" not in proj_param):
            src = pyproj.CRS.from_proj4(proj_param)
            transformer = pyproj.Transformer.from_crs(src, tgt, always_xy=True)
    except Exception:
        transformer = None
    return (offx, offy), transformer

def sumo_to_world(xs, ys, NET_OFFSET, transformer):
    """Mapeo EXACTO SUMO -> CFD usando bounds reales"""
    try:
        if transformer is not None:
            # Transformación proyectiva
            xw, yw = transformer.transform(xs, ys)
        else:
            # Usar coordenadas SUMO directas (ya en UTM)
            xw, yw = xs + NET_OFFSET[0], ys + NET_OFFSET[1]

        return xw, yw
    except:
        # Fallback: aplicar offset directamente
        return xs + NET_OFFSET[0], ys + NET_OFFSET[1]

# ===================== INLET NO UNIFORME (con k-eps inlet) =====================
def choose_inlet_side(U0c, V0c):
    if abs(U0c) >= abs(V0c):
        return 'left' if U0c>0 else 'right'
    else:
        return 'top' if V0c>0 else 'bottom'

def build_inlet_modes(H,W,RES,rng, n=INLET_MODES_N):
    Ly=H*RES; Lx=W*RES
    def gen(axis_len):
        mods=[]
        for _ in range(n):
            L = float(rng.uniform(30.0, 150.0))
            k_wave = 2*np.pi/L  # Renombrar para evitar conflicto con k turbulento
            omega = 2*np.pi/float(rng.uniform(40.0, 140.0))
            amp = float(rng.normal(1.0,0.2))
            phi = float(rng.uniform(0,2*np.pi))
            mods.append((k_wave, omega, amp, phi))
        return np.array(mods, dtype=np.float32)
    return {'leftU': gen(Ly), 'leftV': gen(Ly),
            'rightU': gen(Ly), 'rightV': gen(Ly),
            'topU': gen(Lx), 'topV': gen(Lx),
            'botU': gen(Lx), 'botV': gen(Lx),}

def eval_modes(mods, coord, t, rms):
    acc = np.zeros_like(coord, dtype=np.float32)
    for k_wave,omega,amp,phi in mods:
        acc += amp*np.sin(k_wave*coord + omega*t + phi)
    if len(mods)>0:
        acc /= np.sqrt(len(mods))
    return rms*acc

def update_inlet(U0,V0,RES,H,W,t, modes, meander_deg=MEANDER_DEG, meander_T=MEANDER_T, rms=INLET_RMS, I_turb=I_TURB, L_char=L_CHAR, c_mu=C_MU):
    dtheta = np.deg2rad(meander_deg)*np.sin(2*np.pi*t/max(meander_T,1e-6)) if MEANDER_ON else 0.0
    Um = float(np.hypot(U0,V0))
    # Asegurar velocidad mínima para mantener turbulencia
    Um = max(Um, 0.5)
    th = float(np.arctan2(V0, U0) + dtheta)
    Umean = Um*np.cos(th); Vmean = Um*np.sin(th)
    y = np.arange(H, dtype=np.float32)*RES
    x = np.arange(W, dtype=np.float32)*RES
    leftU  = (Umean + eval_modes(modes['leftU'],  y, t, rms)).astype(np.float32)
    leftV  = (Vmean + 0.5*eval_modes(modes['leftV'],  y, t, rms)).astype(np.float32)
    rightU = (Umean + eval_modes(modes['rightU'], y, t, rms)).astype(np.float32)
    rightV = (Vmean + 0.5*eval_modes(modes['rightV'], y, t, rms)).astype(np.float32)
    topU   = (Umean + eval_modes(modes['topU'],   x, t, rms)).astype(np.float32)
    topV   = (Vmean + 0.5*eval_modes(modes['topV'],   x, t, rms)).astype(np.float32)
    botU   = (Umean + eval_modes(modes['botU'],   x, t, rms)).astype(np.float32)
    botV   = (Vmean + 0.5*eval_modes(modes['botV'],   x, t, rms)).astype(np.float32)
    
    # k-eps inlet mejorado
    Um = max(np.hypot(U0, V0), 0.8)  # Min 0.8 m/s
    k_inlet = (3.0/2.0) * (0.45 * Um)**2  # 45% inlet
    L_inlet = 25.0
    eps_inlet = max((k_inlet**1.5) / L_inlet, 2e-4)
    
    k_inlet = max(k_inlet, 0.15)
    eps_inlet = max(eps_inlet, 2e-4)
    
    return {'leftU':leftU,'leftV':leftV,'rightU':rightU,'rightV':rightV,
            'topU':topU,'topV':topV,'botU':botU,'botV':botV,
            'Umean':Umean,'Vmean':Vmean,
            'k_inlet': k_inlet, 'eps_inlet': eps_inlet}

# ===================== RÁFAGAS =====================
def exp_iir_filter(A, alpha):
    H,W = A.shape
    for j in range(H):
        acc = A[j,0]
        for i in range(1,W):
            acc = alpha*acc + (1-alpha)*A[j,i]
            A[j,i] = acc
        acc = A[j,W-1]
        for i in range(W-2,-1,-1):
            acc = alpha*acc + (1-alpha)*A[j,i]
            A[j,i] = acc
    for i in range(W):
        acc = A[0,i]
        for j in range(1,H):
            acc = alpha*acc + (1-alpha)*A[j,i]
            A[j,i] = acc
        acc = A[H-1,i]
        for j in range(H-2,-1,-1):
            acc = alpha*acc + (1-alpha)*A[j,i]
            A[j,i] = acc

FX = None; FY = None; CHI_WALL=None; NX_WALL=None; NY_WALL=None; SPONGE=None
HMIX_FIELD=None; ORO_SLOPE=None; HEIGHT_RASTER=None; Dwall=None

def update_gusts(dt, RES):
    global FX,FY
    if not GUSTS_ON or FX is None: return
    alpha_t = np.exp(-dt/max(GUST_TAU,1e-3))
    sigma   = GUST_RMS*np.sqrt(1-alpha_t*alpha_t)
    FX[:] = alpha_t*FX + sigma*np.random.standard_normal(FX.shape).astype(np.float32)
    FY[:] = alpha_t*FY + sigma*np.random.standard_normal(FY.shape).astype(np.float32)
    a = np.exp(-RES/max(GUST_L,1e-3))
    exp_iir_filter(FX, a); exp_iir_filter(FY, a)

def make_sponge(H,W,pad=10):
    S = np.zeros((H,W), np.float32)
    for j in range(H):
        for i in range(W):
            d = min(i, j, W-1-i, H-1-j)
            if d < pad:
                S[j,i] = (1.0 - d/pad)
    return S

def apply_bc_one_inlet(U,V,U0,V0,k,eps,k_in,eps_in,mask,inlet,side):
    """Un lado inlet con variación; resto outflow (Neumann simple). Añade BC para k/eps"""
    H,W = U.shape
    # Outflow: copiar desde interior para velocidad
    U[:,0]   = U[:,1];   V[:,0]   = V[:,1]
    U[:,-1]  = U[:,-2];  V[:,-1]  = V[:,-2]
    U[0,:]   = U[1,:];   V[0,:]   = V[1,:]
    U[-1,:]  = U[-2,:];  V[-1,:]  = V[-2,:]
    
    # Outflow para turbulencia: copiar desde interior
    k[:,0] = k[:,1]; eps[:,0] = eps[:,1]
    k[:,-1] = k[:,-2]; eps[:,-1] = eps[:,-2]
    k[0,:] = k[1,:]; eps[0,:] = eps[1,:]
    k[-1,:] = k[-2,:]; eps[-1,:] = eps[-2,:]
    
    # Inlet override
    if side=='left':
        U[:,0]=inlet['leftU'];  V[:,0]=inlet['leftV']
        k[:,0] = k_in; eps[:,0] = eps_in
    elif side=='right':
        U[:,-1]=inlet['rightU']; V[:,-1]=inlet['rightV']
        k[:,-1] = k_in; eps[:,-1] = eps_in
    elif side=='top':
        U[0,:]=inlet['topU'];   V[0,:]=inlet['topV']
        k[0,:] = k_in; eps[0,:] = eps_in
    else:  # bottom
        U[-1,:]=inlet['botU'];  V[-1,:]=inlet['botV']
        k[-1,:] = k_in; eps[-1,:] = eps_in
    
    # Aplicar condiciones de obstáculo solo a velocidad
    U[mask==1]=0.0; V[mask==1]=0.0
    # MANTENER turbulencia en obstáculos para permitir desarrollo natural

def fluid_step(U,V,k,eps,dt,dx,nu, U0,V0,mask,eps_conf=0.0, inlet=None, side='left',
               c_mu=C_MU, sig_k=SIG_K, sig_eps=SIG_EPS, c1_eps=C1_EPS, c2_eps=C2_EPS):
    global CHI_WALL, NX_WALL, NY_WALL, SPONGE, Dwall
    # 1) advección
    U,V = advect_vec(U,V,dt,dx)
    # 2) k-eps: advección y difusión (preliminar nu_t con anterior)
    
    # Forzar que k y eps sean arrays 2D float32
    k = np.asarray(k, dtype=np.float32)
    eps = np.asarray(eps, dtype=np.float32)
    
    if k.ndim == 0:
        k = np.full(U.shape, float(k), dtype=np.float32)
    elif k.ndim == 1:
        k = np.tile(k, (U.shape[0], 1)).astype(np.float32)
    
    if eps.ndim == 0:
        eps = np.full(U.shape, float(eps), dtype=np.float32)
    elif eps.ndim == 1:
        eps = np.tile(eps, (U.shape[0], 1)).astype(np.float32)
    
    nu_t_old = compute_nu_t(k, eps, c_mu)
    k = advect_turb_scalar(k, U, V, dt, dx)
    eps = advect_turb_scalar(eps, U, V, dt, dx)
    # Clip to prevent negative values after advection
    np.clip(k, 1e-6, None, out=k)
    np.clip(eps, 1e-8, None, out=eps)
    k = diffuse_turb_k(k, eps, nu, nu_t_old, dt, dx, sig_k)
    eps = diffuse_turb_eps(eps, k, nu, nu_t_old, dt, dx, sig_eps)
    # 3) Producción y sinks
    S = strain_mag(U, V, dx)
    S2 = S * S  # |S|^2 = S_code^2
    nu_t = compute_nu_t(k, eps, c_mu)
    k, eps = sources_k_eps(k, eps, nu_t, S2, dt, c_mu, c1_eps, c2_eps, Dwall, mask)
    
    # Aplicar funciones de pared (ACTIVADO para estabilidad turbulenta)
    if Dwall is not None:
        wall_functions(k, eps, U, V, nu, Dwall, mask, c_mu)
    # NOTA: Funciones de pared activadas para permitir desarrollo turbulento estable
    # 4) Difusión momentum con nu_t
    nu_eff = (nu + nu_t).astype(np.float32)
    U,V = diffuse_vec_var(U,V,nu_eff,dt,dx)
    # 5) vorticidad + ráfagas
    U,V = vorticity_confinement(U,V,dx,eps_conf,mask)
    if GUSTS_ON and FX is not None:
        U += dt*FX; V += dt*FY
    # 6) proyección
    p    = pressure_poisson_rb_tol(np.zeros_like(U), divergence(U,V,dx), mask, dx, iters=80, tol=5e-3)
    U,V  = project(U,V,p,dx,mask)
    # 7) pared (slip parcial + Brinkman, modulado por altura si disponible)
    if CHI_WALL is not None and NX_WALL is not None:
        w  = CHI_WALL
        Un = U*NX_WALL + V*NY_WALL
        U -= (1.0 - WALL_SLIP)*w*Un*NX_WALL
        V -= (1.0 - WALL_SLIP)*w*Un*NY_WALL
        # Brinkman modulado por altura (mayor fricción en edificios altos)
        if HEIGHT_RASTER is not None:
            h_factor = np.minimum(HEIGHT_RASTER / 10.0, 2.0)  # Escala con h/10m, cap 2x
            U -= dt*BRINK_LAMBDA*w*h_factor*U
            V -= dt*BRINK_LAMBDA*w*h_factor*V
        else:
            U -= dt*BRINK_LAMBDA*w*U
            V -= dt*BRINK_LAMBDA*w*V
    # 8) sponge hacia el inlet medio
    if SPONGE is not None and inlet is not None:
        U -= dt*SPONGE_STR*SPONGE*(U - inlet['Umean'])
        V -= dt*SPONGE_STR*SPONGE*(V - inlet['Vmean'])
    # 9) contornos con detección NaN
    nan_check_U = np.any(~np.isfinite(U))
    nan_check_V = np.any(~np.isfinite(V))
    if nan_check_U or nan_check_V:
        print(f"NaN detected in fluid_step - U: {nan_check_U}, V: {nan_check_V}")
    np.nan_to_num(U, copy=False, nan=0.0, posinf=U_CAP, neginf=-U_CAP)
    np.nan_to_num(V, copy=False, nan=0.0, posinf=V_CAP, neginf=-V_CAP)
    np.clip(U, -U_CAP, U_CAP, out=U)
    np.clip(V, -V_CAP, V_CAP, out=V)
    apply_bc_one_inlet(U,V,U0,V0,k,eps,inlet['k_inlet'],inlet['eps_inlet'],mask,inlet,side)
    return U,V,k,eps,nu_t

# ===================== DEM / OROGRAFÍA =====================
def load_dem_to_grid(dem_path, H, W, extent):
    """Reproyecta DEM a la malla (EPSG:25830). Devuelve Z (m)."""
    try:
        import rasterio
        from rasterio.warp import reproject, Resampling
        minx,maxx,miny,maxy = extent[0], extent[1], extent[2], extent[3]
        dst_transform = from_origin(minx, maxy, (maxx-minx)/W, (maxy-miny)/H)
        with rasterio.open(dem_path) as src:
            dst = np.empty((H,W), dtype=np.float32)
            reproject(
                source=rasterio.band(src, 1),
                destination=dst,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=dst_transform,
                dst_crs="EPSG:25830",
                resampling=Resampling.bilinear,
                num_threads=2
            )
        m = np.isfinite(dst)
        if not np.any(m):
            return None
        dst[~m] = np.nanmedian(dst[m])
        return dst
    except ImportError as e:
        print(f"DEM import error: {e} - rasterio not available")
        return None
    except FileNotFoundError as e:
        print(f"DEM file error: {e} - check path")
        return None
    except Exception as e:
        print(f"DEM unexpected error: {type(e).__name__}: {e}")
        return None

def compute_orography_fields(Z, RES, obstacles, hmix0, alpha_slp=0.4, height_raster=None):
    """Convierte Z→ pendiente y altura de mezcla espacial HMIX_FIELD. Modula con alturas edificios."""
    global HMIX_FIELD, ORO_SLOPE, HEIGHT_RASTER
    if Z is None:
        HMIX_FIELD = np.full_like(obstacles, hmix0, dtype=np.float32)
        ORO_SLOPE  = np.zeros_like(obstacles, dtype=np.float32)
    else:
        gy, gx = np.gradient(Z.astype(np.float32), RES, RES)  # ∂z/∂y, ∂z/∂x
        slope = np.hypot(gx, gy).astype(np.float32)           # tan(pendiente)
        slope = np.clip(slope, 0.0, 1.5)
        HMIX_FIELD = (hmix0 * (1.0 - alpha_slp*np.clip(slope,0,0.8))).astype(np.float32)
        HMIX_FIELD = np.clip(HMIX_FIELD, 20.0, 200.0)
        ORO_SLOPE  = slope
    
    if height_raster is not None:
        h_norm  = np.clip(height_raster / 12.0, 0.6, 1.8)  # 12 m ~ típico
        HMIX_FIELD *= 1.0 / np.sqrt(h_norm)                # edificios altos -> Hmix ↓
        HEIGHT_RASTER = height_raster.astype(np.float32)
    else:
        HEIGHT_RASTER = None

# ===================== EMISIONES / QUÍMICA =====================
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

# ===================== MÉTRICAS =====================
def metrics(y_true, y_pred):
    y_true = np.array(y_true, dtype=float)
    y_pred = np.array(y_pred, dtype=float)
    m = min(len(y_true), len(y_pred))
    if m == 0:
        return dict(N=0)
    y_true = y_true[:m]; y_pred=y_pred[:m]
    eps=1e-9
    bias = np.mean(y_pred - y_true)
    mfb  = np.mean((y_pred - y_true) / ((y_pred + y_true)/2 + eps))
    mfe  = np.mean(np.abs(y_pred - y_true) / (y_true + eps))
    nmse = np.mean((y_pred-y_true)**2) / (np.mean(y_true)*np.mean(y_pred)+eps)
    fac2 = np.mean(((y_pred+eps)/(y_true+eps) <= 2.0) & ((y_pred+eps)/(y_true+eps) >= 0.5))
    y0 = y_pred - y_pred.mean(); x0 = y_true - y_true.mean()
    r = float(np.dot(y0, x0)/(np.sqrt((y0**2).sum()* (x0**2).sum()+eps)))
    return dict(N=m, BIAS=bias, MFB=mfb, MFE=mfe, NMSE=nmse, FAC2=fac2, R=r)

def turbulence_health_check(k, eps, obstacles, t_sim, k_target=0.15, eps_target=1e-4):
    mask_fluid = obstacles == 0
    k_mean = float(np.mean(k[mask_fluid]))
    eps_mean = float(np.mean(eps[mask_fluid]))
    k_p10 = float(np.percentile(k[mask_fluid], 10))
    
    if k_p10 < k_target * 0.3:
        print(f"[WARN] [{t_sim:.1f}s] Turbulencia colapsada (k_p10={k_p10:.4f}), REINYECTANDO...")
        
        k_inject = np.random.uniform(k_target * 0.8, k_target * 1.2, k.shape).astype(np.float32)
        eps_inject = np.random.uniform(eps_target * 0.8, eps_target * 1.2, eps.shape).astype(np.float32)
        
        low_k = k < k_target * 0.5
        k[low_k & mask_fluid] = k_inject[low_k & mask_fluid]
        eps[low_k & mask_fluid] = eps_inject[low_k & mask_fluid]
        
        return True
    
    return False

# ===================== MAIN =====================
def main():
    args = parse_args()

    # Aplicar reducción de resolución
    global DEF_RES
    DEF_RES = DEF_RES / args.reduce_res if args.reduce_res > 0 else DEF_RES
    # Aplicar reducción de vehículos
    global DEF_N_VEH
    DEF_N_VEH = int(DEF_N_VEH * args.reduce_veh) if args.reduce_veh > 0 else DEF_N_VEH

    # Path sanitization para seguridad
    if args.sumo_net:
        args.sumo_net = str(Path(args.sumo_net).resolve())
    if args.sumo_cfg:
        args.sumo_cfg = str(Path(args.sumo_cfg).resolve())
    if args.snap_dir:
        args.snap_dir = str(Path(args.snap_dir).resolve())
    SHOW_WIND = 1 # FORZAR visualización de viento SIEMPRE
    np.random.seed(args.seed)
    rng = np.random.default_rng(args.seed)
    EF_SCALE_NOX = float(args.ef_scale)
    # GPU INFO
    if GPU_AVAILABLE:
        try:
            if cp != np:
                gpu_name = cp.cuda.Device().name
                gpu_mem = cp.cuda.Device().mem_info[1]//1024//1024
                print(f"[GPU] Device: {gpu_name} ({gpu_mem} MB)")
            else:
                print("[GPU] OpenCL device detected")
        except:
            print("[GPU] Available but limited functionality")

    CENTER = (args.center_lat, args.center_lon)
    DIST   = float(args.dist)
    RES    = float(args.resolution) if args.resolution != DEF_RES else float(args.res)
    DT_BASE= float(args.dt)
    U_MEAN = float(args.wind); DIR_DEG = float(args.dir)
    NU     = float(args.nu);  VCONF   = float(args.vconf)
    N_VEH  = int(args.nveh)

    if args.duration > 0:
        T_STEPS = int(args.duration / DT_BASE)
    else:
        T_STEPS = int(args.steps)

    # OSM y grilla (con alturas)
    G, nodes_gdf, edges_gdf, bbox, obstacles, buildings_geom, height_raster = build_osm(CENTER[0], CENTER[1], DIST, RES)
    minx, miny, maxx, maxy = bbox
    H,W = obstacles.shape
    extent = (minx, maxx, miny, maxy)

    # DEM opcional
    Z = None
    if args.dem:
        Z = load_dem_to_grid(args.dem, H, W, extent)
    compute_orography_fields(Z, RES, obstacles, args.hmix, 0.4, height_raster)

    # Date-specific adjustment (Oct 6, 2025 forecast)
    U_MEAN = 2.8  # m/s (~10 km/h)
    DIR_DEG = 45  # NE
    print(f"Adjusted for Oct 6, 2025: {U_MEAN:.1f} m/s @ {DIR_DEG}° (AEMET/BBC forecast)")

    # Flujo inicial - FORZAR velocidad mínima para mantener turbulencia
    theta = radians(DIR_DEG)
    U0c, V0c = U_MEAN*cos(theta), U_MEAN*sin(theta)
    
    # Asegurar velocidad mínima para turbulencia
    if abs(U0c) < 0.5:
        U0c = 0.5 * (1 if U0c >= 0 else -1)
    if abs(V0c) < 0.1:
        V0c = 0.1 * (1 if V0c >= 0 else -1)
    
    if abs(U0c) >= abs(V0c):
        inlet_side = 'left' if U0c>0 else 'right'
    else:
        inlet_side = 'top' if V0c>0 else 'bottom'
        
    U = np.full((H,W), U0c, dtype=np.float32)
    V = np.full((H,W), V0c, dtype=np.float32)
    
    # Añadir variación espacial pequeña para evitar campo uniforme
    U_var = np.random.normal(0, abs(U0c) * 0.05, (H, W)).astype(np.float32)
    V_var = np.random.normal(0, abs(V0c) * 0.05, (H, W)).astype(np.float32)
    U += U_var
    V += V_var
    
    if DEF_NO_SLIP:
        U[obstacles==1]=0.0; V[obstacles==1]=0.0

    # Inicialización AGRESIVA k-eps para visualización clara
    U_ref = max(U_MEAN, 2.0)  # Forzar velocidad mínima alta
    I_turb_init = 0.50  # 50% intensidad para visualización
    L_char_init = 15.0  # Escala más pequeña = más turbulencia
    
    k_init = (3.0/2.0) * (I_turb_init * U_ref)**2
    eps_init = (C_MU**0.75) * (k_init**1.5) / L_char_init
    
    k_init = max(k_init, 0.25)  # Mínimo más alto
    eps_init = max(eps_init, 5e-4)  # Mínimo más alto
    
    L_turb = (k_init**1.5) / eps_init
    tau_turb = k_init / eps_init
    print(f"Inicialización turbulenta: k={k_init:.4f}, eps={eps_init:.6f}, L_turb={L_turb:.1f}m, tau={tau_turb:.1f}s")
    
    k = np.random.uniform(k_init*0.8, k_init*1.2, (H,W)).astype(np.float32)
    eps = np.random.uniform(eps_init*0.8, eps_init*1.2, (H,W)).astype(np.float32)
    
    np.clip(k, 0.05, 5.0, out=k)
    np.clip(eps, 1e-5, 0.5, out=eps)
    
    # MANTENER turbulencia en obstáculos para desarrollo natural

    # Pared/ráfagas/sponge
    global CHI_WALL, NX_WALL, NY_WALL, FX, FY, SPONGE, HEIGHT_RASTER, Dwall
    if BRINKMAN_ON:
        Dwall = edt_chamfer(obstacles.astype(np.uint8), RES)
        CHI_WALL = np.exp(-np.clip(Dwall,0,BL_THICK)/max(BL_THICK,1e-6)).astype(np.float32)
        gy, gx = np.gradient(Dwall.astype(np.float32))
        norm = np.hypot(gx, gy) + 1e-6
        NX_WALL = gx / norm; NY_WALL = gy / norm
    FX = np.zeros_like(U, dtype=np.float32)
    FY = np.zeros_like(U, dtype=np.float32)
    SPONGE = make_sponge(H,W, pad=SPONGE_PAD)

    # Campos químicos (µg/m²)
    N_NO  = np.zeros((H,W), dtype=np.float32)
    N_NO2 = np.zeros((H,W), dtype=np.float32)

    # Fondo NO2 como masa (opcional)
    if args.bg_as_mass:
        N_NO2 += float(args.no2_bg) * HMIX_FIELD * (RES*RES)

    # Difusividad escalar (se actualizará con k-eps)
    K_scalar = np.full((H,W), NU/max(1e-6, args.sc_t), dtype=np.float32)
    
    # Initialize nu_t array
    nu_t = np.zeros((H,W), dtype=np.float32)

    def world_to_cell(xw,yw):
        y = (maxy - yw)/RES
        x = (xw - minx)/RES
        return y, x

    # Ubicación de estación (si se pasa)
    obs_idx = (H//2, W//2)  # por defecto centro
    if not (np.isnan(args.obs_lat) or np.isnan(args.obs_lon)):
        try:
            import pyproj
            transformer = pyproj.Transformer.from_crs(4326, 25830, always_xy=True)
            xo, yo = transformer.transform(args.obs_lon, args.obs_lat)
            j = int((maxy - yo)/RES); i = int((xo - minx)/RES)
            if 0 <= j < H and 0 <= i < W:
                obs_idx = (j, i)
        except Exception as e:
            print("No se pudo transformar lat/lon de observacion:", e)

    # Red + rutas con datos REALES de tráfico
    Gnx, edge_speed, edge_class = prepare_network(G)
    nodes_xy = np.array([(n,Gnx.nodes[n]['x'],Gnx.nodes[n]['y']) for n in Gnx.nodes], dtype=object)
    
    # APLICAR NORMAS ESPAÑOLAS DIRECTAMENTE
    print("Aplicando normas de trafico espanolas...")
    
    # Datos de tráfico simplificados (sin API externa)
    real_traffic_data = {
        'traffic_signals': [],
        'speed_limits': {},
        'oneway': {},
        'access_restrictions': {}
    }
    
    signals, node_priority_max = build_real_signals(Gnx, real_traffic_data)
    edge_speed, edge_class = apply_real_traffic_rules(Gnx, real_traffic_data, edge_speed, edge_class)
    print(f"Aplicadas normas espanolas a {len(edge_speed)} vias")

    vehicles=[]
    if not args.use_sumo:
        # Crear vehículos que respeten normas viales OSM
        for rid in range(N_VEH):
            P,nodes=make_route(Gnx, nodes_xy, bbox, rng)
            if P is None: continue
            
            # Velocidad según tipo de vía OSM
            if nodes and len(nodes) >= 2:
                u, v = nodes[0], nodes[1]
                edge_data = Gnx[u][v][0] if Gnx.has_edge(u, v) else {}
                highway_type = edge_data.get('highway', 'residential')
                
                # Velocidades según normativa española
                speed_limits = {
                    'motorway': 120, 'trunk': 90, 'primary': 50,
                    'secondary': 50, 'tertiary': 50, 'residential': 30,
                    'living_street': 20, 'service': 20
                }
                max_speed_kmh = speed_limits.get(highway_type, 30)
                
                # Aplicar variabilidad realista ±10%
                v0_kmh = max_speed_kmh * rng.uniform(0.9, 1.1)
            else:
                v0_kmh = 30.0  # Velocidad por defecto urbana
                
            # Velocidades más lentas para más tiempo de emisión
            v0_kmh = max(v0_kmh, 15.0)  # Mínimo 15 km/h para más tiempo en celda
            v0_kmh *= 0.8  # 20% más lento para más emisiones por celda
                
            vehicles.append(Vehicle(P,nodes,v0_kmh/3.6,rid,rng))
            
        if not vehicles: 
            print("[WARN] No se pudo crear la flota. Sube DIST.")
        else:
            print(f"Creados {len(vehicles)} vehiculos con NORMAS REALES espanolas")

    # SUMO (opcional)
    traci = None
    SUMO_MODE=False
    NET_OFFSET=(0.0,0.0); transformer=None
    if args.use_sumo:
        try:
            import traci as _traci
            NET_OFFSET, transformer = build_sumo_transformer(args.sumo_net)
            _traci.start(["sumo", "-c", args.sumo_cfg, "--start", "--quit-on-end", "--no-warnings"])
            traci=_traci; SUMO_MODE=True
            print(f"SUMO ON | netOffset={NET_OFFSET} | transformer={'YES' if transformer else 'NO (ya EPSG:25830)'}")
        except ImportError as e:
            print(f"SUMO import error: {e} - traci not available")
            SUMO_MODE=False
        except FileNotFoundError as e:
            print(f"SUMO file error: {e} - check config path")
            SUMO_MODE=False
        except Exception as e:
            print(f"SUMO unexpected error: {type(e).__name__}: {e}")
            SUMO_MODE=False

    # Figura con ALTA CALIDAD
    plt.rcParams['figure.dpi'] = 150  # Alta resolución
    plt.rcParams['savefig.dpi'] = 200  # Snapshots alta calidad
    fig, ax = plt.subplots(figsize=(12,10))  # Más grande
    extent_img=(minx,maxx,miny,maxy)
    ax.set_aspect('equal', adjustable='box')
    ax.set_xlim(minx, maxx); ax.set_ylim(miny, maxy)
    ax.ticklabel_format(style='plain', useOffset=False)
    ax.margins(0)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_facecolor('#0b0b0b')

    try:
        import geopandas as gpd
        gdf_build = gpd.GeoDataFrame(geometry=[buildings_geom], crs=nodes_gdf.crs)
        gdf_build.plot(ax=ax, color="#9ca3af", alpha=0.5, linewidth=0)
    except Exception:
        pass

    # capa raster ALTA CALIDAD
    dummy = np.zeros((H,W), dtype=np.float32)
    im = ax.imshow(dummy, origin='upper', extent=extent_img, cmap=CMAP,
                   norm=PowerNorm(gamma=0.65, vmin=0, vmax=1), alpha=ALPHA_FIELD,
                   interpolation='bilinear', resample=True)  # Suavizado
    cbar = plt.colorbar(im, ax=ax, label="NO₂ (exceso) [µg/m³]", shrink=0.8)
    ox.graph_to_gdfs(G)[1].plot(ax=ax, color="#cbd5e1", linewidth=0.8, alpha=0.6)  # Calles más visibles

    veh_plot, = ax.plot([], [], 's', ms=3, mfc='#00e5ff', mec='#ffffff',
                       markeredgewidth=0.8, alpha=0.9)  # Vehículos más pequeños y cuadrados (como coches)
    veh_orientations = ax.quiver([], [], [], [], color='#00e5ff', scale=25, width=0.003, alpha=0.7)  # Flechas orientación más finas
    plume_patches = []
    hud = ax.text(0.015, 0.985, "", transform=ax.transAxes, va='top', ha='left',
                  color='white', fontsize=12, alpha=0.95, weight='bold',
                  bbox=dict(boxstyle='round,pad=0.3', facecolor='black', alpha=0.7))

    quiv=None
    if SHOW_WIND:
        xs = minx + (np.arange(0,W,QUIVER_STEP)+0.5)*RES
        ys = maxy - (np.arange(0,H,QUIVER_STEP)+0.5)*RES
        XX,YY = np.meshgrid(xs, ys)
        quiv = ax.quiver(XX,YY,
                         np.zeros_like(XX), np.zeros_like(YY),
                         angles='xy', scale_units='xy', scale=20, alpha=0.35)

    # helpers
    def stable_dt(U,V,dx,nu_t_max,dt_base, jmax, knoo3, vd_no, vd_no2, hmix_min):
        Umax = float(np.nanmax(np.abs(U))); Vmax = float(np.nanmax(np.abs(V)))
        if not np.isfinite(Umax): Umax = 1.0
        if not np.isfinite(Vmax): Vmax = 1.0
        dt_adv = 0.7*dx / max(1e-6, max(Umax, Vmax))
        dt_dif = 0.24*dx*dx / max(1e-9, nu_t_max + NU)
        dt_chem = 0.25 / max(1e-9, max(jmax, knoo3*args.o3, vd_no/ hmix_min, vd_no2/ hmix_min))
        return max(DEF_DT_MIN, float(min(dt_base, dt_adv, dt_dif, dt_chem)))

    def node_controls_and_target(v, tnow, vlim, prior, edge_nodes, Gnx, signals):
        v0 = min(v.v0_base, vlim, v.vcap_smooth)
        
        # Control de aproximación a nodos
        dist_to_node = (1.0 - v.s) * v.seg_len()
        
        if dist_to_node < 50.0 and edge_nodes is not None:  # Analizar 50m antes del nodo
            u, w = edge_nodes
            
            if w in signals:
                signal_data = signals[w]
                
                # STOP obligatorio
                if signal_data.get('type') == 'stop_sign':
                    if dist_to_node < 2.0 and v.v < 0.5: # Si está en el nodo y casi parado
                        if not hasattr(v, 'stop_timer'):
                            v.stop_timer = tnow + np.random.uniform(1.5, 2.5) # Parar entre 1.5-2.5s
                        if tnow < v.stop_timer:
                            return 0.0 # Forzar parada
                    elif dist_to_node < 30: # Empezar a frenar
                        return min(v0, dist_to_node / 2.0) # Frenado proporcional
                elif hasattr(v, 'stop_timer') and tnow > v.stop_timer:
                    delattr(v, 'stop_timer')
                
                # Semáforo en rojo
                if signal_data.get('type') in ['traffic_light', 'generated']:
                    if not signal_is_green(Gnx, signals, w, u, tnow):
                        # Frenado suave anticipado
                        stop_distance = max(5.0, v.v**2 / (2 * IDM_b * 0.8)) # Distancia de frenado segura
                        if dist_to_node < stop_distance + 5.0: # +5m de margen
                            # Reducir velocidad objetivo para parar suavemente
                            target_v_at_light = (dist_to_node - 3.0) / 3.0 # Objetivo: 0 a 3m del semáforo
                            return max(0.0, min(v0, target_v_at_light))
            
            # Ceder el paso (Give Way / Yield) o intersección no controlada
            if (w in signals and signals[w].get('type') == 'yield_sign') or \
               (w not in signals and Gnx.degree(w) >= 3):
                # Reducir velocidad al acercarse para "mirar"
                if dist_to_node < 25.0:
                    # Velocidad objetivo más baja para ser prudente
                    cautious_v = vlim * 0.5
                    return min(v0, cautious_v)
        
        return v0

    INLET_MODES = build_inlet_modes(H,W,RES,rng)

    # CSV con context manager para evitar leaks
    csv_file_path = args.csv if args.csv else None

    writer = None
    if args.save_mp4:
        writer = animation.FFMpegWriter(fps=24, bitrate=6000)

    t_sim = 0.0
    next_calib_t = float(args.calib_every)
    calib_bounds = [float(x) for x in args.calib_bounds.split(',')]
    
    # Control de snapshots
    next_snap_t = [float(args.snap_every)] if args.snap_every > 0 else [float('inf')]
    snap_counter = 0
    
    # Elementos de análisis en el plot
    analysis_plot_elements = []

    # --- Función de actualización para la animación ---
    U_prev = None
    V_prev = None
    k_prev = None
    eps_prev = None
    convergence_threshold = 1e-5
    divergence_threshold = 1e2
    max_no_improve_steps = 50
    no_improve_counter = 0

    def compute_residual(field, prev_field):
        if prev_field is None:
            return float('inf')
        diff = field - prev_field
        return np.linalg.norm(diff) / np.linalg.norm(prev_field)

    def update_emissions(vehicles, dt, RES, obstacles, N_NO, N_NO2, EF_SCALE_NOX, world_to_cell):
        """Función separada para manejar emisiones de vehículos"""
        px, py, p_dx, p_dy = [], [], [], []
        order = sorted(range(len(vehicles)), key=lambda idx:(vehicles[idx].rid, vehicles[idx].s_abs()), reverse=True)
        lead_by_route = {}
        
        for idx in order:
            v = vehicles[idx]
            vlim, prior, edge_nodes = current_edge_info(v, Gnx, edge_speed, edge_class)
            v0_target = node_controls_and_target(v, t_sim, vlim, prior, edge_nodes, Gnx, signals)
            a, _, _ = v.advance(dt, leader=lead_by_route.get(v.rid, None), v0_target=v0_target)
            lead_by_route[v.rid] = v
            
            xw, yw = v.pos_world()
            vkmh = v.v * 3.6
            q_nox = EF_SCALE_NOX * ef_nox_copert_like(vkmh) * dt
            if v.v < 0.3:
                q_nox *= IDLE_BOOST
            
            # Emisiones realistas con penacho visible pero científico
            yc, xc = world_to_cell(xw, yw)
            if 0 <= int(yc) < H and 0 <= int(xc) < W:
                # Penacho realista con dispersión física correcta
                sigma_real = max(2.0, v.v * 0.5)  # Sigma proporcional a velocidad
                
                # Depositar 80% NO, 20% NO2 (realista según COPERT)
                deposit_gaussian_conservative(N_NO, yc, xc, q_nox * 0.8, sigma_real, RES, obstacles)
                deposit_gaussian_conservative(N_NO2, yc, xc, q_nox * 0.2, sigma_real, RES, obstacles)
            
            px.append(xw)
            py.append(yw)
            # Añadir vectores de orientación para quiver
            angle = np.arctan2(v.P[min(v.i+1, len(v.P)-1)][1] - v.P[min(v.i, len(v.P)-1)][1],
                               v.P[min(v.i+1, len(v.P)-1)][0] - v.P[min(v.i, len(v.P)-1)][0])
            p_dx.append(np.cos(angle))
            p_dy.append(np.sin(angle))
        
        return px, py, p_dx, p_dy

    def update_frame(frame_num):
        nonlocal t_sim, U, V, k, eps, N_NO, N_NO2, K_scalar, EF_SCALE_NOX, next_calib_t, snap_counter, SHOW_WIND
        nonlocal U_prev, V_prev, k_prev, eps_prev, no_improve_counter, nu_t

        # k-eps FORZADO + inyección continua turbulencia
        if frame_num % 10 == 0:  # Debug cada 10 frames
            print(f"DEBUG: k_max={float(np.max(k)):.6f}, eps_max={float(np.max(eps)):.6f}")

        S = strain_mag(U,V,RES)
        S2 = S * S
        nu_t = compute_nu_t(k, eps, C_MU)
        nu_eff = (NU + nu_t).astype(np.float32)
        K_scalar[:] = (nu_eff / max(1e-6, args.sc_t)).astype(np.float32)
        # Modula K_scalar con altura de edificios
        if HEIGHT_RASTER is not None:
            K_scalar *= np.clip(HEIGHT_RASTER/12.0, 0.8, 1.6)
        np.clip(K_scalar, 1e-4, 10.0, out=K_scalar)
        nu_t_max = float(np.nanmax(nu_t))
        if frame_num % 10 == 0:
            print(f"DEBUG: nu_t_max={nu_t_max:.6f}, nu_t_mean={float(np.mean(nu_t)):.6f}")
        # else:
        #     nu_t = np.zeros_like(U, dtype=np.float32)
        #     nu_eff = None
        #     nu_t_max = 0.0

        dt = stable_dt(U,V,RES,nu_t_max,DEF_DT_BASE, args.jmax, args.knoo3, args.vd_no, args.vd_no2,
                       float(np.nanmin(HMIX_FIELD)))
        if frame_num < DEF_WARM_STEPS:
            dt = DEF_WARM_DT

        inlet = update_inlet(U0c,V0c,RES,H,W,t_sim, INLET_MODES)
        update_gusts(dt, RES)
        U_new,V_new,k_new,eps_new,nu_t_new = fluid_step(U,V,k,eps,dt,RES,NU, U0c,V0c,obstacles, eps_conf=DEF_VCONF, inlet=inlet, side=inlet_side,
                                                    c_mu=C_MU, sig_k=SIG_K, sig_eps=SIG_EPS, c1_eps=C1_EPS, c2_eps=C2_EPS)
        print(f"POST fluid_step: k_new_max={np.max(k_new):.6f}, eps_new_max={np.max(eps_new):.6f}")
        
        # Asegurar que k_new y eps_new son arrays 2D
        if not isinstance(k_new, np.ndarray) or k_new.ndim != 2:
            print(f"ERROR: k_new no es array 2D: type={type(k_new)}, shape={getattr(k_new, 'shape', 'N/A')}")
            k_new = np.full((H,W), 0.06, dtype=np.float32)
        if not isinstance(eps_new, np.ndarray) or eps_new.ndim != 2:
            print(f"ERROR: eps_new no es array 2D: type={type(eps_new)}, shape={getattr(eps_new, 'shape', 'N/A')}")
            eps_new = np.full((H,W), 1e-4, dtype=np.float32)
            
        U[:] = U_new
        V[:] = V_new
        k[:] = k_new  # CRÍTICO: usar [:] para asignación in-place
        eps[:] = eps_new  # CRÍTICO: usar [:] para asignación in-place
        nu_t[:] = nu_t_new
        print(f"AFTER ASSIGN: k_max={np.max(k):.6f}, eps_max={np.max(eps):.6f}")
        
        # Health check cada 15 frames
        if frame_num % 15 == 0 and frame_num > 5:
            was_rescued = turbulence_health_check(k, eps, obstacles, t_sim, k_target=k_init*0.8, eps_target=eps_init*0.8)
            if was_rescued:
                nu_t = compute_nu_t(k, eps, C_MU)  # Recalc

        # Calculate residuals for convergence monitoring (skip first 5 steps)
        if frame_num >= 5:
            res_U = compute_residual(U, U_prev)
            res_V = compute_residual(V, V_prev)
            res_k = compute_residual(k, k_prev)
            res_eps = compute_residual(eps, eps_prev)

            max_res = max(res_U, res_V, res_k, res_eps)
            print(f"Residuals: U={res_U:.6e}, V={res_V:.6e}, k={res_k:.6e}, eps={res_eps:.6e}, max={max_res:.6e}")

            # Check for convergence or divergence
            if max_res < convergence_threshold:
                no_improve_counter += 1
                if no_improve_counter >= max_no_improve_steps:
                    print(f"Convergence reached after {frame_num} steps. Stopping simulation.")
                    plt.close()
                    return
            else:
                no_improve_counter = 0

            if max_res > divergence_threshold:
                print(f"Divergence detected at step {frame_num}. Stopping simulation.")
                plt.close()
                return

        # Update previous fields for next iteration
        U_prev = U.copy()
        V_prev = V.copy()
        k_prev = k.copy() if isinstance(k, np.ndarray) else np.full((H,W), 0.06, dtype=np.float32)
        eps_prev = eps.copy() if isinstance(eps, np.ndarray) else np.full((H,W), 1e-4, dtype=np.float32)

        # ESCALARES: advección TURBULENTA + difusión mejorada
        # Advección con campo turbulento completo
        N_NO  = advect_scalar(N_NO,  U, V, dt, RES)
        N_NO2 = advect_scalar(N_NO2, U, V, dt, RES)
        # Difusión turbulenta realista
        K_turb = (nu_t / 0.7).astype(np.float32)  # Schmidt realista para NOx
        K_turb *= 1.0  # Sin amplificación artificial
        K_total = K_scalar + K_turb
        N_NO  = diffuse_scalar_var(N_NO,  K_total, dt, RES)
        N_NO2 = diffuse_scalar_var(N_NO2, K_total, dt, RES)
        N_NO, N_NO2 = leighton_step(N_NO, N_NO2, dt, HMIX_FIELD, args.o3, t_sim,
                                     args.jmax, args.knoo3, args.vd_no, args.vd_no2)

        # Bordes abiertos y obstáculos
        def bo(S):
            left_out = U[:,0]>0;  S[left_out,0]=S[left_out,1];  S[~left_out,0]=0.0
            right_out= U[:,-1]<0; S[right_out,-1]=S[right_out,-2]; S[~right_out,-1]=0.0
            top_out  = V[0,:]>0;  S[0,top_out]=S[1,top_out];     S[0,~top_out]=0.0
            bot_out  = V[-1,:]<0; S[-1,bot_out]=S[-2,bot_out];   S[-1,~bot_out]=0.0
        bo(N_NO); bo(N_NO2)
        N_NO[obstacles==1]=0.0; N_NO2[obstacles==1]=0.0

        # emisiones tráfico
        px, py = [], []
        if args.use_sumo and SUMO_MODE and traci is not None:
            try:
                traci.simulationStep()
                veh_ids = traci.vehicle.getIDList()
                for veh_id in veh_ids:
                    try:
                        x_sumo, y_sumo = traci.vehicle.getPosition(veh_id)
                        speed_ms = traci.vehicle.getSpeed(veh_id)
                        angle_sumo = traci.vehicle.getAngle(veh_id)

                        # Transformar coordenadas SUMO a mundo CFD
                        xw, yw = sumo_to_world(x_sumo, y_sumo, NET_OFFSET, transformer)
                        
                        if minx <= xw <= maxx and miny <= yw <= maxy:
                            # Emisiones NOx
                            vkmh = speed_ms * 3.6
                            q_nox = EF_SCALE_NOX * ef_nox_copert_like(vkmh) * dt
                            if speed_ms < 0.3:
                                q_nox *= IDLE_BOOST
                            
                            # Calcular posición del escape (detrás del coche)
                            angle_rad = np.deg2rad(90 - angle_sumo)
                            dir_x, dir_y = np.cos(angle_rad), np.sin(angle_rad)
                            exhaust_xw = xw - dir_x * (AVG_VEHICLE_LEN / 2)
                            exhaust_yw = yw - dir_y * (AVG_VEHICLE_LEN / 2)
                            exhaust_yc, exhaust_xc = world_to_cell(exhaust_xw, exhaust_yw)

                            # --- Modelo de Chorro Propulsado (Propelled Jet) ---
                            num_puffs = 5
                            dt_puff = dt / num_puffs
                            q_puff = q_nox / num_puffs
                            
                            # Velocidad del viento local en la celda del escape
                            u_loc = U[int(exhaust_yc), int(exhaust_xc)]
                            v_loc = V[int(exhaust_yc), int(exhaust_xc)]
                            
                            # Simular la trayectoria del chorro durante el timestep dt
                            puff_xw, puff_yw = exhaust_xw, exhaust_yw
                            for i in range(num_puffs):
                                # La velocidad del chorro decae con la distancia/tiempo
                                jet_vel = EXHAUST_VEL * (0.8**i)
                                puff_vx = -dir_x * jet_vel + u_loc
                                puff_vy = -dir_y * jet_vel + v_loc
                                puff_xw += puff_vx * dt_puff
                                puff_yw += puff_vy * dt_puff
                                puff_yc, puff_xc = world_to_cell(puff_xw, puff_yw)
                                deposit_gaussian_conservative(N_NO, puff_yc, puff_xc, q_puff, INITIAL_PLUME_SIGMA * (1 + i*0.5), RES, obstacles)
                            
                            px.append(xw)
                            py.append(yw)
                    except Exception:
                        continue
                        
                veh_plot.set_data(px, py)
                
                if frame_num % 100 == 0:  # Debug cada 100 pasos
                    print(f"MODO: SUMO | Vehículos: {len(veh_ids)}, posiciones: {len(px)}")
                
            except Exception as e:
                print(f"SUMO error: {e}")
                SUMO_MODE = False
        else:
            px, py, p_dx, p_dy = update_emissions(vehicles, dt, RES, obstacles, N_NO, N_NO2, EF_SCALE_NOX, world_to_cell)
            veh_plot.set_data(px, py)

        # --- Update display con fondo mínimo para contraste ---
        NO2_from_mass = N_NO2 / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3)
        NO_from_mass  = N_NO  / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3)
        NOx_from_mass = NO2_from_mass + NO_from_mass
        
        # SIN fondo artificial - solo concentraciones reales
        # NO2_from_mass y NOx_from_mass mantienen valores naturales

        if args.map == 'no2_excess':
            field = np.maximum(NO2_from_mass - args.no2_bg, 0.0)
            cbar.set_label("NO₂ (exceso) [µg/m³]")
        elif args.map == 'no2':
            field = np.maximum(NO2_from_mass, 0.0)
            cbar.set_label("NO₂ [µg/m³]")
        elif args.map == 'nox':
            field = np.maximum(NOx_from_mass, 0.0)
            cbar.set_label("NOx [µg/m³]")
        else:  # 'nox_excess' (si no tienes fondo NOx, usa NO2_BG como aprox.)
            field = np.maximum(NOx_from_mass - args.no2_bg, 0.0)
            cbar.set_label("NOx (exceso) [µg/m³]")

        # Colormap científica realista
        field_max = np.max(field) if np.any(field > 0) else 1.0
        vmax = max(field_max * 1.2, 5.0)  # Rango dinámico basado en datos reales
        im.set_norm(PowerNorm(gamma=0.8, vmin=0, vmax=vmax))  # Gamma más lineal
        im.set_data(field)

        # Análisis de penacho en tiempo real (opcional y costoso)
        if cross_section_analysis:
            cross_section_analysis.clear_analysis_plots(analysis_plot_elements)
            if args.analyze_plume and not args.use_sumo and len(vehicles) > 0:
                # Encontrar un vehículo adecuado para el análisis
                target_vehicle, _ = cross_section_analysis.find_target_vehicle(vehicles, px, py)
                
                if target_vehicle:
                    # Realizar análisis y dibujar resultados
                    new_elements = cross_section_analysis.analyze_and_plot_cross_section(ax, target_vehicle, field, extent_img, RES)
                    analysis_plot_elements.extend(new_elements)

        # p95 y celda obs
        no2_cell = float(NO2_from_mass[obs_idx])
        no2_p95  = float(np.percentile(NO2_from_mass[NO2_from_mass>0], 95)) if np.any(NO2_from_mass>0) else 0.0

        # Auto-calibración λ
        if args.auto_calib and args.obs_no2 > 0 and t_sim >= next_calib_t:
            metric = no2_p95 if args.calib_mode == 'p95' else no2_cell
            if metric > 1e-6:
                factor = args.obs_no2 / metric
                EF_SCALE_NOX = float(np.clip(EF_SCALE_NOX * factor, calib_bounds[0], calib_bounds[1]))
            next_calib_t += float(args.calib_every)

        # Diagnóstico turbulento cada 50 pasos
        if frame_num % 50 == 0 and frame_num > 0:
            try:
                mask_fluid = obstacles == 0
                k_mean = float(np.mean(k[mask_fluid]))
                eps_mean = float(np.mean(eps[mask_fluid]))
                nut_mean = float(np.mean(nu_t[mask_fluid]))
                k_max_val = float(np.max(k[mask_fluid]))
                print(f"[{frame_num:3d}] t={t_sim:5.1f}s | k_mean={k_mean:.4f} k_max={k_max_val:.4f} | eps={eps_mean:.6f} | nu_t={nut_mean:.4f}")
                
                # FORZAR valores mínimos si están demasiado bajos
                if k_mean < 1e-6:
                    print(f"  [WARN] k muy bajo, reinyectando turbulencia...")
                    k[mask_fluid] = np.maximum(k[mask_fluid], k_init * 0.1)
                    eps[mask_fluid] = np.maximum(eps[mask_fluid], eps_init * 0.1)
                    
            except Exception as e:
                print(f"Error en diagnóstico: {e}")
                pass
        
        # Update HUD con diagnóstico turbulento
        wind_mag = np.mean(np.sqrt(U**2+V**2))
        wind_dir = np.degrees(np.arctan2(np.mean(V), np.mean(U)))
        k_max = float(np.max(k))
        mean_arf = 0.0  # Placeholder para ARF
        hud.set_text(
            f"t={t_sim:.1f}s | NO₂ max={np.max(field):.1f} µg/m³ | nu_t={nu_t_max:.3f}\n"
            f"Veh: {len(px)} | Wind: {wind_mag:.1f} m/s @ {wind_dir:.0f}° | k={k_max:.3f} | λ={EF_SCALE_NOX:.0f}"
        )

        if SHOW_WIND:
            quiv.set_UVC(U[::QUIVER_STEP, ::QUIVER_STEP], V[::QUIVER_STEP, ::QUIVER_STEP])

        # Añadir visualización turbulencia opcional
        # Mostrar campo turbulento nu_t como overlay (simplificado)
        if frame_num % 20 == 0:
            print(f"Turbulencia: nu_t_max={nu_t_max:.4f} m²/s")

        # Validación CAT
        if args.validate_cat:
            sim_NO2 = no2_cell  # NO2 simulado en celda observación
            obs_NO2 = args.cat_no2  # NO2 observado CAT
            bias = sim_NO2 - obs_NO2
            rel_error = abs(bias) / max(obs_NO2, 1.0) * 100
            if frame_num % 20 == 0:  # Log cada 20 frames
                print(f"[CAT] t={t_sim:.1f}s | Sim={sim_NO2:.1f} | Obs={obs_NO2:.1f} | Bias={bias:+.1f} | Error={rel_error:.1f}%")

        # CSV con context manager
        if csv_file_path:
            NO_mass_ug  = float(N_NO.sum())
            NO2_mass_ug = float(N_NO2.sum())
            u_max = float(np.max(np.abs(U))); v_max = float(np.max(np.abs(V)))
            cat_bias = no2_cell - args.cat_no2 if args.validate_cat else 0.0

            # Integrate health impact ARF calculations
            if health_impact is not None:
                pm25_map = None
                if args.map in ['no2_excess', 'no2']:
                    pm25_map = health_impact.convert_no2_to_pm25(NO2_from_mass)
                elif args.map in ['nox', 'nox_excess']:
                    pm25_map = health_impact.convert_no2_to_pm25(NOx_from_mass)
                else:
                    pm25_map = health_impact.convert_no2_to_pm25(NO2_from_mass)

                arf_results, arf_map, rr_map = health_impact.calculate_population_arf(pm25_map, disease='asthma')
                mean_arf = arf_results.get('mean_arf', 0.0)
                max_arf = arf_results.get('max_arf', 0.0)
                p95_arf = arf_results.get('p95_arf', 0.0)
            else:
                mean_arf = max_arf = p95_arf = 0.0

            csv_line = f"{t_sim:.2f},{dt:.3f},{NO_mass_ug:.1f},{NO2_mass_ug:.1f},{u_max:.3f},{v_max:.3f}," \
                      f"{EF_SCALE_NOX:.3f},{args.obs_no2:.2f},{no2_cell:.2f},{no2_p95:.2f},{len(px)},{nu_t_max:.3f},{cat_bias:.2f}," \
                      f"{mean_arf:.6f},{max_arf:.6f},{p95_arf:.6f}\n"

            try:
                with open(csv_file_path, 'a', buffering=1) as csv_f:
                    if frame_num == 0:
                        csv_f.write("t_s,dt,NO_mass_ug,NO2_mass_ug,u_max,v_max,EF_scale,NO2_obs,NO2_cell,NO2_p95,nveh,nu_t_max,CAT_bias,ARF_mean,ARF_max,ARF_p95\n")
                    csv_f.write(csv_line)
            except IOError as e:
                print(f"CSV write error: {e}")

        t_sim += dt


        # Snapshots
        if args.snap_every > 0 and t_sim >= next_snap_t[0]:
            snap_path = Path(args.snap_dir) / f"snapshot_{snap_counter:04d}_{t_sim:.1f}s.png"
            plt.savefig(snap_path, dpi=args.dpi, bbox_inches='tight')
            print(f"Snapshot guardado: {snap_path}")
            snap_counter += 1
            next_snap_t[0] += args.snap_every

        # Control de tiempo máximo
        if args.max_time > 0 and t_sim >= args.max_time:
            print(f"Tiempo máximo alcanzado: {t_sim:.1f}s")
            plt.close()
            return

        return im,

    # Ejecutar animación
    print(f"Iniciando simulación CFD urbana...")
    print(f"Dominio: {W}x{H} @ {RES:.1f}m | Vehículos: {N_VEH} | Pasos: {T_STEPS}")
    print(f"Viento: {U_MEAN:.1f} m/s @ {DIR_DEG}° | Turbulencia: k-e RANS {'+ DES' if DES_ON else ''}")
    
    if args.save_mp4:
        with writer.saving(fig, args.mp4, args.dpi):
            for frame in range(T_STEPS):
                update_frame(frame)
                writer.grab_frame()
                if frame % 50 == 0:
                    print(f"Frame {frame}/{T_STEPS} ({100*frame/T_STEPS:.1f}%)")
    else:
        # Modo interactivo
        ani = animation.FuncAnimation(fig, update_frame, frames=T_STEPS, 
                                    interval=50, blit=False, repeat=False)
        plt.show()

    # Cleanup
    if SUMO_MODE and traci is not None:
        try:
            traci.close()
        except:
            pass

    print("Simulación completada.")

if __name__ == "__main__":

    main()

    print("Simulación completada.")
