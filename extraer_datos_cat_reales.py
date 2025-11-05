"""
EXTRACCIÓN DE DATOS REALES CAT MÓSTOLES
========================================
Extrae NO, NO2, NOx de la hoja "Datos NOx"
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

print("="*80)
print("EXTRACCIÓN DATOS REALES CAT MÓSTOLES - NO2")
print("="*80)

# Leer hoja Datos NOx
df = pd.read_excel('CAT Data Log - Marzo 4 (1).xlsx', sheet_name='Datos NOx', header=7)

print(f"\n✓ Datos cargados")
print(f"  Filas: {len(df)}")
print(f"  Periodo: {df['Date_Time'].iloc[0]} → {df['Date_Time'].iloc[-1]}")

# Limpiar datos
df['NO2'] = pd.to_numeric(df['NO2 Avg'], errors='coerce')
df['NO'] = pd.to_numeric(df['NO Avg'], errors='coerce')
df['NOx'] = pd.to_numeric(df['NOx Avg'], errors='coerce')
df['DateTime'] = pd.to_datetime(df['Date_Time'])

# Eliminar NaN
df_clean = df.dropna(subset=['NO2'])

print(f"\n✓ Datos limpios")
print(f"  Filas válidas: {len(df_clean)}")
print(f"  NO2 min: {df_clean['NO2'].min():.2f} µg/m³")
print(f"  NO2 max: {df_clean['NO2'].max():.2f} µg/m³")
print(f"  NO2 promedio: {df_clean['NO2'].mean():.2f} µg/m³")
print(f"  NO2 std: {df_clean['NO2'].std():.2f} µg/m³")

# Agrupar por hora para obtener promedios horarios
df_clean['Hour'] = df_clean['DateTime'].dt.hour
hourly = df_clean.groupby('Hour').agg({
    'NO2': ['mean', 'std', 'min', 'max', 'count'],
    'NO': 'mean',
    'NOx': 'mean'
}).round(2)

print(f"\n=== ESTADÍSTICAS HORARIAS NO2 (µg/m³) ===")
print(hourly['NO2'])

# Calcular estadísticas para configuración de simulación
print(f"\n=== VALORES PARA SIMULACIÓN ===")

# Periodo diurno (10:00-18:00) - cuando hay más tráfico
diurno = df_clean[(df_clean['Hour'] >= 10) & (df_clean['Hour'] <= 18)]
print(f"Periodo diurno (10:00-18:00):")
print(f"  NO2 promedio: {diurno['NO2'].mean():.2f} µg/m³")
print(f"  NO promedio: {diurno['NO'].mean():.2f} µg/m³")
print(f"  NOx promedio: {diurno['NOx'].mean():.2f} µg/m³")

# Serie temporal para validación (primeras 5 minutos como ejemplo)
serie_5min = df_clean.iloc[:300]  # ~5 horas a 1 min/muestra

print(f"\n=== DATOS PARA VALIDACIÓN ===")
print(f"Serie temporal: {len(serie_5min)} muestras")
print(f"Duración: {(serie_5min['DateTime'].iloc[-1] - serie_5min['DateTime'].iloc[0]).total_seconds() / 60:.0f} minutos")

# Guardar CSV para usar en validación
output_csv = 'cat_mostoles_no2_real.csv'
df_clean[['DateTime', 'NO', 'NO2', 'NOx']].to_csv(output_csv, index=False)
print(f"\n✓ Guardado: {output_csv}")

# Crear gráfica de series temporales
fig, axes = plt.subplots(3, 1, figsize=(14, 10), dpi=150)

# Panel 1: NO2
ax = axes[0]
ax.plot(df_clean['DateTime'], df_clean['NO2'], linewidth=0.5, alpha=0.7, color='red')
ax.set_ylabel('NO₂ (µg/m³)', fontsize=12, fontweight='bold')
ax.set_title('Datos Reales CAT Móstoles - Marzo 2024', fontsize=14, fontweight='bold')
ax.grid(True, alpha=0.3)
ax.axhline(df_clean['NO2'].mean(), color='red', linestyle='--', linewidth=2, 
           label=f'Promedio: {df_clean["NO2"].mean():.1f} µg/m³')
ax.legend(loc='best')

# Panel 2: NO
ax = axes[1]
ax.plot(df_clean['DateTime'], df_clean['NO'], linewidth=0.5, alpha=0.7, color='blue')
ax.set_ylabel('NO (µg/m³)', fontsize=12, fontweight='bold')
ax.grid(True, alpha=0.3)
ax.axhline(df_clean['NO'].mean(), color='blue', linestyle='--', linewidth=2,
           label=f'Promedio: {df_clean["NO"].mean():.1f} µg/m³')
ax.legend(loc='best')

# Panel 3: NOx
ax = axes[2]
ax.plot(df_clean['DateTime'], df_clean['NOx'], linewidth=0.5, alpha=0.7, color='green')
ax.set_ylabel('NOₓ (µg/m³)', fontsize=12, fontweight='bold')
ax.set_xlabel('Fecha/Hora', fontsize=12, fontweight='bold')
ax.grid(True, alpha=0.3)
ax.axhline(df_clean['NOx'].mean(), color='green', linestyle='--', linewidth=2,
           label=f'Promedio: {df_clean["NOx"].mean():.1f} µg/m³')
ax.legend(loc='best')

plt.tight_layout()
plt.savefig('figuras_memoria/CAT_serie_temporal_real.png', dpi=300, bbox_inches='tight')
print(f"✓ Guardado: figuras_memoria/CAT_serie_temporal_real.png")
plt.close()

# Gráfica de distribución horaria
fig, ax = plt.subplots(figsize=(12, 6), dpi=150)

hours = hourly.index
no2_mean = hourly['NO2']['mean'].values
no2_std = hourly['NO2']['std'].values

ax.errorbar(hours, no2_mean, yerr=no2_std, fmt='o-', linewidth=2, markersize=8,
            capsize=5, capthick=2, color='red', label='NO₂ promedio ± std')
ax.fill_between(hours, no2_mean - no2_std, no2_mean + no2_std, alpha=0.3, color='red')

ax.set_xlabel('Hora del día', fontsize=12, fontweight='bold')
ax.set_ylabel('NO₂ (µg/m³)', fontsize=12, fontweight='bold')
ax.set_title('Variación Horaria de NO₂ - CAT Móstoles (Marzo 2024)',
             fontsize=14, fontweight='bold')
ax.set_xticks(range(24))
ax.grid(True, alpha=0.3)
ax.legend(fontsize=11)

# Marcar periodo diurno
ax.axvspan(10, 18, alpha=0.2, color='yellow', label='Periodo diurno (10-18h)')

plt.tight_layout()
plt.savefig('figuras_memoria/CAT_variacion_horaria.png', dpi=300, bbox_inches='tight')
print(f"✓ Guardado: figuras_memoria/CAT_variacion_horaria.png")
plt.close()

# Resumen para memoria
print("\n" + "="*80)
print("RESUMEN PARA MEMORIA DEL TFG")
print("="*80)
print(f"""
DATOS REALES CAT MÓSTOLES (Marzo 2024)

Fuente: Estación de calidad del aire CAT, Los Rosales, Móstoles
Periodo: {df_clean['DateTime'].iloc[0].strftime('%Y-%m-%d %H:%M')} → {df_clean['DateTime'].iloc[-1].strftime('%Y-%m-%d %H:%M')}
Frecuencia: 1 minuto
Muestras válidas: {len(df_clean)}

CONCENTRACIONES MEDIAS (µg/m³):
  NO₂:  {df_clean['NO2'].mean():.2f} ± {df_clean['NO2'].std():.2f}
  NO:   {df_clean['NO'].mean():.2f} ± {df_clean['NO'].std():.2f}
  NOₓ:  {df_clean['NOx'].mean():.2f} ± {df_clean['NOx'].std():.2f}

PERIODO DIURNO 10-18h (µg/m³):
  NO₂:  {diurno['NO2'].mean():.2f} ± {diurno['NO2'].std():.2f}

PARA CONFIGURACIÓN DE SIMULACIÓN:
  - Usar NO₂_obs = {diurno['NO2'].mean():.1f} µg/m³ como referencia
  - Periodo de validación: cualquier día/hora del dataset
  - Disponible serie temporal completa en: cat_mostoles_no2_real.csv

ARCHIVOS GENERADOS:
  1. cat_mostoles_no2_real.csv (datos para validación)
  2. CAT_serie_temporal_real.png (figura para memoria)
  3. CAT_variacion_horaria.png (figura para memoria)
""")

print("="*80)
print("✓ EXTRACCIÓN COMPLETADA")
print("="*80)
