"""
Modulo para analizar cortes transversales de penachos de contaminacion.

Hace:
- Busca un vehiculo solo y en recta para analizar.
- Corta el campo de concentracion a distancias fijas.
- Ajusta gaussiana para calcular el sigma (ancho del penacho).
- Dibuja los resultados en la sim.
TODO: mejorar el ajuste gaussiano, a veces falla
"""

import numpy as np
from scipy.optimize import curve_fit
from scipy.interpolate import RegularGridInterpolator
import matplotlib.pyplot as plt

# --- Parámetros de Análisis ---
ANALYSIS_DISTANCES = [5.0, 10.0]  # Distancias para los cortes (m)
ISOLATION_RADIUS = 25.0          # Radio para considerar un vehículo "aislado" (m)
MIN_STRAIGHT_LEN = 30.0          # Longitud mínima de tramo recto para análisis (m)


def gaussian_1d(x, amplitude, xo, sigma, offset):
    """Función gaussiana 1D para el ajuste."""
    return offset + amplitude * np.exp(-0.5 * ((x - xo) / sigma)**2)


def find_target_vehicle(vehicles, px, py):
    """
    Encuentra el mejor vehículo para analizar.
    Criterios: aislado y en un tramo relativamente recto.
    """
    if not vehicles or not px:
        return None, -1

    for i, v in enumerate(vehicles):
        # Criterio 1: Tramo recto
        # Comprobar si el vehículo está en un segmento largo y recto de su ruta.
        path_len = v.cumlen[-1]
        if path_len < MIN_STRAIGHT_LEN:
            continue

        # Criterio 2: Aislamiento
        # Comprobar que no hay otros vehículos demasiado cerca.
        is_isolated = True
        for j, (x2, y2) in enumerate(zip(px, py)):
            if i == j:
                continue
            dist = np.hypot(v.pos_world()[0] - x2, v.pos_world()[1] - y2)
            if dist < ISOLATION_RADIUS:
                is_isolated = False
                break
        
        if is_isolated:
            return v, i # Devuelve el primer vehículo que cumple los criterios

    return None, -1


def analyze_and_plot_cross_section(ax, vehicle, field, extent, res):
    """
    Realiza el análisis de cortes transversales para un vehículo y lo dibuja.
    """
    print("Analizando penacho transversal...")  # debug
    minx, maxx, miny, maxy = extent
    H, W = field.shape
    
    # Crear un interpolador para el campo de concentración
    y_coords = np.linspace(maxy, miny, H)
    x_coords = np.linspace(minx, maxx, W)
    interpolator = RegularGridInterpolator((y_coords, x_coords), field, bounds_error=False, fill_value=0)

    # Dirección del vehículo
    i = min(vehicle.i, len(vehicle.P) - 2)
    p0, p1 = vehicle.P[i], vehicle.P[i+1]
    direction_vector = p1 - p0
    norm = np.hypot(direction_vector[0], direction_vector[1])
    if norm < 1e-6: return [] # No se puede determinar la dirección
    dir_x, dir_y = direction_vector / norm
    
    # Vector perpendicular
    perp_x, perp_y = -dir_y, dir_x

    # Posición del vehículo
    pos_x, pos_y = vehicle.pos_world()

    plot_elements = []
    
    for dist_downstream in ANALYSIS_DISTANCES:
        # Centro del corte transversal
        center_x = pos_x - dir_x * dist_downstream
        center_y = pos_y - dir_y * dist_downstream

        # Muestrear a lo largo de la línea perpendicular
        sample_points_dist = np.linspace(-15.0, 15.0, 100) # Muestrear +/- 15m
        sample_points_x = center_x + perp_x * sample_points_dist
        sample_points_y = center_y + perp_y * sample_points_dist
        
        # Interpolar los valores de concentración
        conc_samples = interpolator(np.column_stack((sample_points_y, sample_points_x)))

        # Ajustar la curva gaussiana
        try:
            # Estimación inicial de parámetros
            p0_guess = [np.max(conc_samples), 0, 2.0, np.min(conc_samples)]
            params, _ = curve_fit(gaussian_1d, sample_points_dist, conc_samples, p0=p0_guess, bounds=([0, -15, 0.1, 0], [np.inf, 15, 15, np.inf]))
            amplitude, xo, sigma, offset = params
            
            # Dibujar el resultado
            line, = ax.plot(sample_points_x, sample_points_y, '-', color='cyan', alpha=0.7, linewidth=1.5)
            text = ax.text(center_x, center_y, f'σ={sigma:.2f}m', color='cyan', fontsize=9, ha='center', va='center')
            plot_elements.extend([line, text])

        except (RuntimeError, ValueError):
            # Si el ajuste falla, solo dibujar la línea de corte
            line, = ax.plot(sample_points_x, sample_points_y, '--', color='red', alpha=0.5, linewidth=1.0)
            plot_elements.append(line)

    return plot_elements


def clear_analysis_plots(elements):
    """Elimina los elementos de análisis del frame anterior."""
    for elem in elements:
        elem.remove()
    elements.clear()