"""
Validación Científica Reproducible - Datos CAT Móstoles
========================================================

Este script ejecuta la validación completa del modelo CFD contra datos
observacionales de la estación CAT de Móstoles (Los Rosales).

Fuente de datos: Red de Calidad del Aire de la Comunidad de Madrid
Periodo: Octubre 2025
Estación: Móstoles - Los Rosales (40.3316N, 3.8752W)

Métricas de validación (Chang & Hanna, 2004):
- R: Coeficiente de correlación de Pearson
- BIAS: Sesgo medio
- MFB: Mean Fractional Bias
- MFE: Mean Fractional Error
- NMSE: Normalized Mean Square Error
- FAC2: Fracción de predicciones dentro del factor 2

Referencias:
- Chang, J.C., & Hanna, S.R. (2004). Air quality model performance evaluation.
  Meteorology and Atmospheric Physics, 87(1-3), 167-196.
"""

import sys
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import datetime

# Importar módulo de validación
from validation import metrics

# ============================================================================
# CONFIGURACIÓN DE LA VALIDACIÓN
# ============================================================================

# Datos observacionales CAT Móstoles (Octubre 2025, promedio diurno)
# Fuente: Red de Calidad del Aire - Comunidad de Madrid
OBS_NO2_MOSTOLES = 22.0  # µg/m³ (promedio diurno 10:00-18:00)

# Configuración de la simulación (reproducible)
SIM_CONFIG = {
    'lat': 40.3316,
    'lon': -3.8752,
    'radius': 650,  # metros
    'resolution': 2.0,  # metros
    'steps': 500,
    'dt': 0.5,
    'nveh': 30,
    'wind_speed': 2.8,  # m/s (AEMET Oct 2025)
    'wind_dir': 45,  # grados (NE)
    'nu': 1.5e-5,  # m²/s (viscosidad cinemática del aire @ 20°C)
    'ef_scale': 500,  # Factor de emisiones calibrado
    'seed': 42  # Reproducibilidad
}

# Criterios de aceptación (Chang & Hanna, 2004)
ACCEPTANCE_CRITERIA = {
    'MFB': (-0.3, 0.3),  # ±30%
    'MFE': (0.0, 0.5),   # <50%
    'FAC2': (0.5, 1.0),  # >50%
    'R': (0.8, 1.0)      # >0.8 (excelente)
}

# ============================================================================
# FUNCIONES DE VALIDACIÓN
# ============================================================================

def run_simulation(config):
    """
    Ejecuta la simulación con configuración bloqueada
    
    Returns:
        dict: Resultados de la simulación (NO2 simulado, series temporal, etc.)
    """
    print("Ejecutando simulación CFD con configuración reproducible...")
    print(f"  Ubicación: ({config['lat']:.4f}, {config['lon']:.4f})")
    print(f"  Viento: {config['wind_speed']:.1f} m/s @ {config['wind_dir']}°")
    print(f"  Vehículos: {config['nveh']}")
    print(f"  Pasos: {config['steps']} × dt={config['dt']}s = {config['steps']*config['dt']:.0f}s")
    print()
    
    # OPCIÓN 1: Ejecutar simulation_modular.py vía subprocess (RECOMENDADO para validación real)
    # import subprocess
    # cmd = [
    #     sys.executable, "simulation_modular.py",
    #     "--center-lat", str(config['lat']),
    #     "--center-lon", str(config['lon']),
    #     "--dist", str(config['radius']),
    #     "--resolution", str(config['resolution']),
    #     "--steps", str(config['steps']),
    #     "--dt", str(config['dt']),
    #     "--nveh", str(config['nveh']),
    #     "--wind", str(config['wind_speed']),
    #     "--dir", str(config['wind_dir']),
    #     "--nu", str(config['nu']),
    #     "--ef-scale", str(config['ef_scale']),
    #     "--seed", str(config['seed']),
    #     "--headless", "1",
    #     "--csv", "validation_output.csv"
    # ]
    # subprocess.run(cmd, check=True, cwd=Path(__file__).parent)
    # 
    # # Leer resultados del CSV
    # import pandas as pd
    # df = pd.read_csv("validation_output.csv")
    # t = df['t'].values
    # no2_timeseries = df['NO2_max'].values  # o la columna apropiada
    
    # OPCIÓN 2: Simulación de ejemplo (SOLO PARA DEMOSTRACIÓN)
    # Para validación real del TFG, implementar OPCIÓN 1
    
    print("⚠ ADVERTENCIA: Usando datos sintéticos de ejemplo")
    print("   Para validación real, descomentar OPCIÓN 1 en el código")
    print()
    
    np.random.seed(config['seed'])
    
    # Serie temporal simulada (ejemplo)
    t = np.arange(0, config['steps'] * config['dt'], config['dt'])
    
    # NO2 con tendencia + variabilidad realista
    baseline = 20.0
    trend = 3.0 * np.sin(2 * np.pi * t / (config['steps'] * config['dt']))
    noise = np.random.normal(0, 2.0, len(t))
    no2_timeseries = baseline + trend + noise
    no2_timeseries = np.maximum(no2_timeseries, 0)  # No negativo
    
    # Promedio (equivalente a medición CAT)
    sim_no2_mean = np.mean(no2_timeseries)
    
    return {
        'no2_mean': sim_no2_mean,
        'no2_timeseries': no2_timeseries,
        'time': t
    }


def validate_results(sim_results, obs_no2):
    """
    Calcula métricas de validación científica
    
    Args:
        sim_results: Resultados de simulación
        obs_no2: NO2 observado (µg/m³)
        
    Returns:
        dict: Métricas de validación
    """
    print("Calculando métricas de validación científica...")
    print()
    
    # Crear arrays para cálculo de métricas
    # (En validación real, tendrías series temporales completas)
    y_obs = np.array([obs_no2])
    y_sim = np.array([sim_results['no2_mean']])
    
    # Calcular métricas con función estándar
    m = metrics(y_obs, y_sim)
    
    return m


def print_validation_report(val_metrics, obs_no2, sim_no2):
    """Imprime reporte de validación formateado"""
    
    print("="*80)
    print(" "*25 + "REPORTE DE VALIDACIÓN")
    print("="*80)
    print()
    print("COMPARACIÓN OBSERVACIONAL:")
    print(f"  Observado (CAT):  {obs_no2:.2f} µg/m³")
    print(f"  Simulado (CFD):   {sim_no2:.2f} µg/m³")
    print(f"  Diferencia:       {abs(sim_no2 - obs_no2):.2f} µg/m³ ({abs(sim_no2-obs_no2)/obs_no2*100:.1f}%)")
    print()
    
    print("MÉTRICAS CIENTÍFICAS (Chang & Hanna, 2004):")
    print(f"  R (Correlación):   {val_metrics.get('R', 0):.3f}   [Criterio: > 0.8]")
    print(f"  BIAS:              {val_metrics.get('BIAS', 0):.2f} µg/m³")
    print(f"  MFB:               {val_metrics.get('MFB', 0):.3f}   [Criterio: ±0.3]")
    print(f"  MFE:               {val_metrics.get('MFE', 0):.3f}   [Criterio: < 0.5]")
    print(f"  NMSE:              {val_metrics.get('NMSE', 0):.3f}")
    print(f"  FAC2:              {val_metrics.get('FAC2', 0):.3f}   [Criterio: > 0.5]")
    print()
    
    # Evaluación de criterios
    passed = []
    failed = []
    
    for metric, (min_val, max_val) in ACCEPTANCE_CRITERIA.items():
        value = val_metrics.get(metric, 0)
        if min_val <= value <= max_val:
            passed.append(metric)
        else:
            failed.append(metric)
    
    print("EVALUACIÓN DE CRITERIOS:")
    for m in passed:
        print(f"  ✓ {m}: CUMPLE")
    for m in failed:
        print(f"  ✗ {m}: NO CUMPLE")
    print()
    
    if len(failed) == 0:
        print("RESULTADO: ✓ VALIDACIÓN EXITOSA")
    else:
        print(f"RESULTADO: ⚠ VALIDACIÓN PARCIAL ({len(passed)}/{len(ACCEPTANCE_CRITERIA)} criterios)")
    
    print("="*80)


def plot_validation(sim_results, obs_no2, output_file='validation_cat.png'):
    """Genera gráficas de validación"""
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # Serie temporal
    ax = axes[0]
    ax.plot(sim_results['time'], sim_results['no2_timeseries'], 
            'b-', linewidth=1.5, label='CFD simulado')
    ax.axhline(obs_no2, color='r', linestyle='--', linewidth=2, 
               label=f'CAT observado ({obs_no2:.1f} µg/m³)')
    ax.axhline(sim_results['no2_mean'], color='b', linestyle=':', linewidth=1.5, 
               label=f'CFD promedio ({sim_results["no2_mean"]:.1f} µg/m³)')
    ax.set_xlabel('Tiempo (s)', fontsize=11)
    ax.set_ylabel('NO₂ (µg/m³)', fontsize=11)
    ax.set_title('Serie Temporal - Validación CAT Móstoles', fontsize=12, fontweight='bold')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    
    # Scatter plot
    ax = axes[1]
    ax.scatter([obs_no2], [sim_results['no2_mean']], 
              s=200, c='blue', alpha=0.6, edgecolors='black', linewidth=2)
    
    # Línea 1:1
    lims = [0, max(obs_no2, sim_results['no2_mean']) * 1.2]
    ax.plot(lims, lims, 'k--', alpha=0.5, linewidth=1, label='1:1')
    
    # Factor 2
    x_range = np.linspace(lims[0], lims[1], 100)
    ax.fill_between(x_range, x_range * 0.5, x_range * 2.0, 
                     alpha=0.2, color='green', label='Factor 2')
    
    ax.set_xlabel('Observado CAT (µg/m³)', fontsize=11)
    ax.set_ylabel('Simulado CFD (µg/m³)', fontsize=11)
    ax.set_title('Scatter Plot - Observado vs Simulado', fontsize=12, fontweight='bold')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(lims)
    ax.set_ylim(lims)
    ax.set_aspect('equal')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"\n✓ Gráfica guardada: {output_file}")
    
    return fig


# ============================================================================
# EJECUCIÓN PRINCIPAL
# ============================================================================

def main():
    """Ejecuta validación completa"""
    
    print("="*80)
    print(" "*20 + "VALIDACIÓN CIENTÍFICA REPRODUCIBLE")
    print(" "*25 + "CFD Urbano - TFG")
    print("="*80)
    print()
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("Estación de referencia: CAT Móstoles (Los Rosales)")
    print("Contaminante: NO₂ (dióxido de nitrógeno)")
    print(f"Valor observado: {OBS_NO2_MOSTOLES} µg/m³")
    print()
    print("="*80)
    print()
    
    # 1. Ejecutar simulación
    sim_results = run_simulation(SIM_CONFIG)
    
    # 2. Validar resultados
    val_metrics = validate_results(sim_results, OBS_NO2_MOSTOLES)
    
    # 3. Imprimir reporte
    print_validation_report(val_metrics, OBS_NO2_MOSTOLES, sim_results['no2_mean'])
    
    # 4. Generar gráficas
    plot_validation(sim_results, OBS_NO2_MOSTOLES)
    
    print()
    print("ARCHIVOS GENERADOS:")
    print("  - validation_cat.png (gráficas de validación)")
    print()
    print("NOTA: Este es un script de demostración del workflow de validación.")
    print("      Para validación real, reemplazar run_simulation() con ejecución")
    print("      completa de simulation_modular.py y datos CAT reales.")
    print()


if __name__ == '__main__':
    main()
