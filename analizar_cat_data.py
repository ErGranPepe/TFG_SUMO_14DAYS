"""
Análisis de datos CAT Móstoles
Extrae información real para validación del TFG
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

print("="*80)
print("ANÁLISIS DE DATOS CAT MÓSTOLES")
print("="*80)

# Leer archivo Excel
file_path = 'CAT Data Log - Marzo 4 (1).xlsx'

# Probar diferentes configuraciones de lectura
print("\n1. Leyendo archivo Excel...")

# Leer todas las hojas
xl_file = pd.ExcelFile(file_path)
print(f"\nHojas disponibles: {xl_file.sheet_names}")

# Leer primera hoja con diferentes skiprows
for skip in [0, 5, 6, 7]:
    print(f"\n--- Con skiprows={skip} ---")
    try:
        df = pd.read_excel(file_path, skiprows=skip, nrows=10)
        print(f"Columnas: {df.columns.tolist()[:10]}")
        print(f"Primera fila:\n{df.iloc[0]}")
    except Exception as e:
        print(f"Error: {e}")

# Intentar lectura óptima
print("\n" + "="*80)
print("LECTURA COMPLETA")
print("="*80)

df = pd.read_excel(file_path, skiprows=6)
print(f"\nForma: {df.shape}")
print(f"Columnas: {df.columns.tolist()}")

# Mostrar primeras filas completas
print("\nPrimeras 5 filas:")
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
print(df.head(5))

# Buscar columnas que contengan NO2, contaminantes, etc
print("\n" + "="*80)
print("BÚSQUEDA DE COLUMNAS RELEVANTES")
print("="*80)

print("\nBuscando columnas con: NO, NO2, O3, PM, CO, SO2...")
for i, col in enumerate(df.columns):
    col_str = str(col).upper()
    if any(keyword in col_str for keyword in ['NO', 'PM', 'O3', 'CO', 'SO2', 'FECHA', 'HORA', 'TIEMPO']):
        print(f"  Columna {i}: {col}")
        # Mostrar algunos valores
        sample = df[col].dropna().head(5).tolist()
        print(f"    Ejemplos: {sample}")

# Analizar la primera columna (probablemente fecha/hora)
print("\n" + "="*80)
print("ANÁLISIS TEMPORAL")
print("="*80)

primera_col = df.columns[0]
print(f"\nPrimera columna: '{primera_col}'")
print(f"Tipo de datos: {df[primera_col].dtype}")
print(f"Primeros valores:")
print(df[primera_col].head(20))

# Si contiene fechas, parsear
if 'fecha' in str(primera_col).lower() or 'Fecha' in str(primera_col):
    try:
        df['timestamp'] = pd.to_datetime(df[primera_col])
        print(f"\nRango temporal:")
        print(f"  Inicio: {df['timestamp'].min()}")
        print(f"  Fin: {df['timestamp'].max()}")
        print(f"  Duración: {df['timestamp'].max() - df['timestamp'].min()}")
    except:
        print("No se pudo parsear como fecha")

# Guardar resumen
print("\n" + "="*80)
print("GUARDANDO INFORMACIÓN")
print("="*80)

with open('CAT_DATA_ANALISIS.txt', 'w', encoding='utf-8') as f:
    f.write("ANÁLISIS DATOS CAT MÓSTOLES\n")
    f.write("="*80 + "\n\n")
    f.write(f"Archivo: {file_path}\n")
    f.write(f"Forma: {df.shape}\n")
    f.write(f"Fecha análisis: {datetime.now()}\n\n")
    f.write("COLUMNAS:\n")
    for i, col in enumerate(df.columns):
        f.write(f"{i}: {col}\n")
    f.write("\nPRIMERAS 20 FILAS:\n")
    f.write(df.head(20).to_string())

print("\n✓ Análisis guardado en: CAT_DATA_ANALISIS.txt")
print("\nPara ver el archivo completo, abre el Excel manualmente")
print("y identifica qué columnas contienen NO2, fecha/hora, etc.")
