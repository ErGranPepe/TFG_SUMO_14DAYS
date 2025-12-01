"""
Utility functions for the CFD simulation.
"""

import numpy as np
import argparse
from urban_cfd.core.config import *

def parse_args():
    p = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument('--center-lat', type=float, default=DEF_CENTER[0])
    p.add_argument('--center-lon', type=float, default=DEF_CENTER[1])
    p.add_argument('--dist', type=float, default=DEF_DIST)
    p.add_argument('--res', type=float, default=DEF_RES)
    p.add_argument('--steps', type=int,   default=DEF_T_STEPS)
    p.add_argument('--dt', type=float,    default=DEF_DT_BASE)
    p.add_argument('--wind', '--wind-speed', type=float,  default=DEF_U_MEAN, 
                   dest='wind_speed', help='Velocidad del viento (m/s)')
    p.add_argument('--dir', '--wind-dir', type=float,   default=DEF_DIR_DEG,
                   dest='wind_dir', help='Dirección del viento (grados)')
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
    p.add_argument('--auto-equilibrium', type=int, default=0, help='0/1 calcular fondo de equilibrio automáticamente')
    p.add_argument('--equilibrium-time', type=float, default=600.0, help='Tiempo para calcular equilibrio (s)')
    # Qué mapa pintar
    p.add_argument('--map', type=str, default='no2',
                   choices=['no2_excess','no2','nox','nox_excess','arf'])
    # Salidas
    p.add_argument('--save-mp4', type=int, default=0)
    p.add_argument('--mp4', type=str, default='cfd_los_rosales.mp4')
    p.add_argument('--dpi', type=int, default=130)
    p.add_argument('--csv', type=str, default='')
    # Modo headless
    p.add_argument('--headless', type=int, default=0, help='0/1 ejecutar sin visualización')
    p.add_argument('--record-file', type=str, default='simulation.dat', help='Archivo binario para grabar')
    p.add_argument('--record-interval', type=int, default=1, help='Grabar cada N frames (1=todos)')
    p.add_argument('--playback', type=str, default='', help='Archivo para reproducir')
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
    # Monitor dashboard
    p.add_argument('--show-monitor', type=int, default=1, help='0/1 mostrar dashboard de monitorización')
    return p.parse_args()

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

def stable_dt(U,V,dx,nu_t_max,dt_base, jmax, knoo3, vd_no, vd_no2, hmix_min):
    Umax = float(np.nanmax(np.abs(U))); Vmax = float(np.nanmax(np.abs(V)))
    if not np.isfinite(Umax): Umax = 1.0
    if not np.isfinite(Vmax): Vmax = 1.0
    dt_adv = 0.7*dx / max(1e-6, max(Umax, Vmax))
    dt_dif = 0.24*dx*dx / max(1e-9, nu_t_max + DEF_NU)
    dt_chem = 0.25 / max(1e-9, max(jmax, knoo3*O3_BG, vd_no/ hmix_min, vd_no2/ hmix_min))
    return max(DEF_DT_MIN, float(min(dt_base, dt_adv, dt_dif, dt_chem)))

def make_sponge(H,W,pad=10):
    S = np.zeros((H,W), np.float32)
    for j in range(H):
        for i in range(W):
            d = min(i, j, W-1-i, H-1-j)
            if d < pad:
                S[j,i] = (1.0 - d/pad)
    return S