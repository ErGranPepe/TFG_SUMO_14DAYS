"""
Extractor de Datos Reales del CAT
==================================

Extrae datos de NO2 de la hoja "Datos NOx" del Excel CAT
y genera CSV limpio para validacion
"""

import pandas as pd
import numpy as np
from pathlib import Path

def extract_cat_real_data(excel_path, output_csv="CAT_data.csv", hours=6, start_hour=9):
    """
    Extrae datos reales del CAT desde Excel (periodo diurno)
    
    Args:
        excel_path: Ruta al Excel CAT
        output_csv: Nombre del CSV de salida
        hours: Horas de datos a extraer (default: 6h)
        start_hour: Hora de inicio (default: 9 = 9:00 AM)
    """
    print("="*70)
    print("EXTRACTOR DE DATOS REALES DEL CAT")
    print("="*70)
    print()
    
    # Leer hoja "Datos NOx" con header correcto
    print(f"[1/4] Leyendo Excel: {excel_path}")
    try:
        # Leer primero para encontrar header
        df_raw = pd.read_excel(excel_path, sheet_name="Datos NOx", engine='openpyxl', header=None)
        
        # Buscar fila con "Date_Time" y "NO2 Avg"
        header_row = None
        for i in range(min(20, len(df_raw))):
            row_str = ' '.join([str(x) for x in df_raw.iloc[i].values if pd.notna(x)])
            if 'Date_Time' in row_str or 'NO2 Avg' in row_str:
                header_row = i
                print(f"      Header encontrado en fila {i}")
                break
        
        if header_row is None:
            print("[ERROR] No se encontro header con Date_Time y NO2 Avg")
            return False
        
        # Leer con header correcto
        df = pd.read_excel(excel_path, sheet_name="Datos NOx", engine='openpyxl', header=header_row)
        print(f"      Filas cargadas: {len(df)}")
        print(f"      Columnas: {list(df.columns[:5])}...")
    except Exception as e:
        print(f"[ERROR] No se pudo leer Excel: {e}")
        return False
    
    # Buscar columnas correctas
    print()
    print("[2/4] Identificando columnas...")
    
    date_col = None
    no2_col = None
    
    # Buscar columna de fecha
    for col in df.columns:
        if 'date' in str(col).lower() and 'time' in str(col).lower():
            date_col = col
            break
    
    # Buscar columna de NO2
    for col in df.columns:
        if 'no2' in str(col).lower() and 'avg' in str(col).lower():
            no2_col = col
            break
    
    if not date_col or not no2_col:
        print(f"[ERROR] No se encontraron columnas necesarias")
        print(f"  Fecha encontrada: {date_col}")
        print(f"  NO2 encontrada: {no2_col}")
        return False
    
    print(f"      Columna fecha: '{date_col}'")
    print(f"      Columna NO2: '{no2_col}'")
    
    # Limpiar y filtrar datos
    print()
    print("[3/4] Limpiando y filtrando datos diurnos...")
    
    # Crear DataFrame limpio
    df_clean = df[[date_col, no2_col]].copy()
    df_clean.columns = ['datetime', 'NO2']
    
    # Convertir a datetime
    df_clean['datetime'] = pd.to_datetime(df_clean['datetime'], errors='coerce')
    
    # Eliminar NaN
    df_clean = df_clean.dropna()
    
    # Ordenar por fecha
    df_clean = df_clean.sort_values('datetime')
    
    # Filtrar periodo diurno (start_hour a start_hour+hours)
    df_clean['hour'] = df_clean['datetime'].dt.hour
    df_clean = df_clean[(df_clean['hour'] >= start_hour) & 
                        (df_clean['hour'] < start_hour + hours)]
    df_clean = df_clean.drop('hour', axis=1)
    
    # Tomar primeras N horas de datos diurnos
    n_samples = hours * 60  # minutos
    df_clean = df_clean.head(n_samples)
    
    print(f"      Filtrado: {start_hour}:00 - {start_hour+hours}:00 (periodo diurno)")
    
    print(f"      Muestras limpias: {len(df_clean)}")
    print(f"      Periodo: {df_clean['datetime'].iloc[0]} a {df_clean['datetime'].iloc[-1]}")
    print(f"      NO2 medio: {df_clean['NO2'].mean():.2f} ug/m3")
    print(f"      NO2 std: {df_clean['NO2'].std():.2f} ug/m3")
    print(f"      NO2 rango: [{df_clean['NO2'].min():.2f}, {df_clean['NO2'].max():.2f}] ug/m3")
    
    # Guardar CSV
    print()
    print("[4/4] Guardando CSV...")
    
    output_path = Path(excel_path).parent.parent / output_csv
    df_clean.to_csv(output_path, index=False)
    
    print(f"      Archivo guardado: {output_path}")
    print(f"      Formato: datetime,NO2")
    print(f"      Listo para validacion!")
    
    print()
    print("="*70)
    print("[OK] EXTRACCION COMPLETADA")
    print("="*70)
    print()
    print("Siguiente paso:")
    print("  cd TFG_SUMO_14DAYS")
    print("  set PYTHONPATH=%CD% && py urban_cfd\\scripts\\validation_cat_enhanced.py")
    print()
    
    return True

if __name__ == '__main__':
    # Ruta al Excel CAT
    excel_path = Path(__file__).parent.parent.parent / "CAT Data Log - Marzo 4 (1).xlsx"
    
    if not excel_path.exists():
        print(f"[ERROR] No se encontro archivo: {excel_path}")
        print("Colocar el Excel en la raiz del proyecto")
    else:
        # Extraer 6 horas de datos diurnos (9:00-15:00, 360 muestras)
        extract_cat_real_data(str(excel_path), hours=6, start_hour=9)
