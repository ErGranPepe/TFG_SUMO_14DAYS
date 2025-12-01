"""
Cargador de datos reales CAT URJC Mostoles
===========================================

Procesa datos de mediciones reales del CAT para validacion
"""

import pandas as pd
import numpy as np
from pathlib import Path

def load_cat_data(filepath=None, resample_minutes=10):
    """
    Carga datos reales del CAT desde CSV limpio o Excel
    
    Args:
        filepath: Ruta al archivo de datos CAT (None = buscar automaticamente)
        resample_minutes: Resampleo temporal (minutos)
    
    Returns:
        dict: Datos procesados para validacion
    """
    # Buscar archivo automaticamente
    if filepath is None:
        base_path = Path(__file__).parent.parent.parent
        # Prioridad: CSV limpio > Excel original
        candidates = [
            base_path / "CAT_data.csv",
            base_path / "CAT Data Log - Marzo 4 (1).xlsx"
        ]
        for candidate in candidates:
            if candidate.exists():
                filepath = str(candidate)
                break
        
        if filepath is None:
            print("[ERROR] No se encontro archivo CAT (buscar: CAT_data.csv o CAT Data Log.xlsx)")
            return None
    
    print(f"[CAT] Cargando datos reales desde {filepath}")
    
    # Leer archivo
    try:
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
            print(f"[CAT] CSV cargado, columnas: {list(df.columns)}")
        elif filepath.endswith('.xlsx') or filepath.endswith('.xls'):
            df = pd.read_excel(filepath, engine='openpyxl', header=3)
            print(f"[CAT] Excel cargado, columnas: {list(df.columns[:5])}...")
        else:
            print(f"[ERROR] Formato no soportado: {filepath}")
            return None
    except ImportError:
        print("[ERROR] openpyxl no instalado (pip install openpyxl)")
        return None
    except Exception as e:
        print(f"[ERROR] No se pudo leer archivo: {e}")
        return None
    
    # Limpiar nombres de columnas
    df.columns = [str(c).strip() for c in df.columns]
    
    # Buscar columnas de fecha y NO2 (mas flexible)
    date_cols = [c for c in df.columns if any(x in str(c).lower() for x in ['fecha/hora', 'date', 'time', 'fecha', 'hora'])]
    no2_cols = [c for c in df.columns if 'no2' in str(c).lower() or 'nox' in str(c).lower()]
    
    if not date_cols or not no2_cols:
        print(f"[ERROR] No se encontraron columnas de fecha o NO2")
        print(f"  Columnas disponibles: {list(df.columns)}")
        print(f"\n[INFO] Mostrando primeras filas del archivo:")
        print(df.head(10))
        return None
    
    date_col = date_cols[0]
    no2_col = no2_cols[0]
    
    print(f"[CAT] Usando columnas: fecha='{date_col}', NO2='{no2_col}'")
    
    # Parsear fechas
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col, no2_col])
    df = df.sort_values(date_col)
    
    # Resamplear
    df = df.set_index(date_col)
    df_resampled = df[[no2_col]].resample(f'{resample_minutes}min').mean()
    df_resampled = df_resampled.dropna()
    
    no2_series = df_resampled[no2_col].values
    
    print(f"[CAT] Datos cargados: {len(no2_series)} muestras")
    print(f"[CAT] Periodo: {df_resampled.index[0]} a {df_resampled.index[-1]}")
    print(f"[CAT] NO2 medio: {np.mean(no2_series):.2f} ug/m3")
    print(f"[CAT] NO2 std: {np.std(no2_series):.2f} ug/m3")
    print(f"[CAT] NO2 rango: [{np.min(no2_series):.2f}, {np.max(no2_series):.2f}] ug/m3")
    
    return {
        'no2_mean': float(np.mean(no2_series)),
        'no2_std': float(np.std(no2_series)),
        'no2_max': float(np.max(no2_series)),
        'no2_min': float(np.min(no2_series)),
        'no2_timeseries': no2_series,
        'time': np.arange(0, len(no2_series) * resample_minutes * 60, resample_minutes * 60),
        'datetime': df_resampled.index.to_numpy(),
        'success': True,
        'synthetic': False,
        'n_samples': len(no2_series)
    }

def load_aemet_data(filepath):
    """
    Carga datos meteorologicos AEMET
    
    Returns:
        dict: Datos meteorologicos procesados
    """
    print(f"[AEMET] Cargando datos desde {filepath}")
    
    try:
        if filepath.endswith('.xlsx') or filepath.endswith('.xls'):
            df = pd.read_excel(filepath, engine='openpyxl')
        else:
            df = pd.read_csv(filepath)
    except ImportError:
        print("[ERROR] openpyxl no instalado")
        return None
    
    # Buscar columnas relevantes
    wind_speed_cols = [c for c in df.columns if 'wind' in c.lower() or 'viento' in c.lower()]
    wind_dir_cols = [c for c in df.columns if 'dir' in c.lower() or 'direccion' in c.lower()]
    
    if wind_speed_cols and wind_dir_cols:
        wind_speed = df[wind_speed_cols[0]].mean()
        wind_dir = df[wind_dir_cols[0]].mean()
        
        print(f"[AEMET] Viento medio: {wind_speed:.2f} m/s @ {wind_dir:.0f}°")
        
        return {
            'wind_speed': float(wind_speed),
            'wind_dir': float(wind_dir),
            'wind_speed_series': df[wind_speed_cols[0]].values,
            'wind_dir_series': df[wind_dir_cols[0]].values
        }
    
    print("[AEMET] No se encontraron datos de viento")
    return None

if __name__ == '__main__':
    # Test con busqueda automatica
    data = load_cat_data(filepath=None)
    if data:
        print("\n[OK] Datos CAT cargados correctamente")
        print(f"[OK] {data['n_samples']} muestras, NO2 medio: {data['no2_mean']:.2f} ug/m3")
    else:
        print("\n[ERROR] No se pudieron cargar datos CAT")
