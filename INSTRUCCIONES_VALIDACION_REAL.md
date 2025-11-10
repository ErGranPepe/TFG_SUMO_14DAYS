# Instrucciones para Validación Real - CAT URJC Móstoles

## 🎯 Objetivo

Pasar de **modo demo** (datos sintéticos) a **validación real** con mediciones del CAT.

## 📋 Pasos para Validación Real

### 1. Instalar Dependencias para Excel

```bash
pip install openpyxl
```

### 2. Preparar Datos del CAT

Coloca tu archivo de datos del CAT en la raíz del proyecto:

```
TFG_SUMO_14DAYS/
├── CAT Data Log - Marzo 4 (1).xlsx  ← Tu archivo aquí
├── urban_cfd/
└── ...
```

**Formato esperado del archivo:**
- Columna de fecha/hora (cualquier nombre con "date", "time", "fecha")
- Columna de NO₂ (cualquier nombre con "no2")

Ejemplo:
```
datetime          | NO2
2025-03-04 10:00  | 22.5
2025-03-04 10:10  | 23.1
2025-03-04 10:20  | 21.8
...
```

### 3. Ejecutar Validación con Datos Reales

```bash
cd urban_cfd/scripts
set PYTHONPATH=%CD%\..\.. && py validation_cat_enhanced.py
```

El script automáticamente:
- ✓ Detectará el archivo CAT
- ✓ Cargará los datos reales
- ✓ Resampleará a 5 minutos
- ✓ Calculará métricas científicas
- ✓ Generará gráficas profesionales

### 4. Calibrar Factor λ (Emisiones)

Si el sesgo MB > 20%, ajustar `ef_scale` en `validation_cat_enhanced.py`:

```python
SIM_CONFIG = {
    ...
    'ef_scale': 500,  # Ajustar según recomendación del script
    ...
}
```

El script te dirá el valor óptimo:
```
[WARN] Sesgo elevado (MB = 35.2%)
  Recomendacion: Ajustar factor lambda de 500 a 650
```

### 5. Añadir Datos Meteorológicos AEMET (Opcional)

Si tienes datos de viento reales, crear archivo `AEMET_data.csv`:

```csv
datetime,wind_speed,wind_dir
2025-03-04 10:00,2.8,245
2025-03-04 11:00,3.1,250
...
```

Luego modificar en `validation_cat_enhanced.py`:

```python
from load_cat_data import load_aemet_data

aemet_data = load_aemet_data("../../AEMET_data.csv")
if aemet_data:
    METEO_CONFIG['wind_speed'] = aemet_data['wind_speed']
    METEO_CONFIG['wind_dir'] = aemet_data['wind_dir']
```

## 📊 Interpretación de Resultados

### Métricas Objetivo (Chang & Hanna 2004)

| Métrica | Criterio | Significado |
|---------|----------|-------------|
| **MFB** | ±0.3 | Sesgo fraccional medio |
| **MFE** | <0.5 | Error fraccional medio |
| **FAC2** | >0.5 | % dentro de factor 2 |
| **R** | >0.8 | Correlación temporal |
| **MB** | ±20% | Sesgo porcentual |

### Estados de Validación

- **✓ EXITOSA** (4/4 criterios): Modelo validado científicamente
- **⚠ ACEPTABLE** (3/4 criterios): Requiere ajuste fino
- **✗ INSUFICIENTE** (<3/4): Requiere recalibración

## 🔧 Troubleshooting

### Problema: Correlación R baja (<0.8)

**Causas:**
- Datos sintéticos (modo demo)
- Desincronización temporal
- Viento no representativo

**Solución:**
1. Usar datos reales del CAT
2. Sincronizar series temporales
3. Ajustar condiciones meteorológicas

### Problema: Sesgo MB alto (>20%)

**Causas:**
- Factor λ mal calibrado
- Emisiones subestimadas/sobreestimadas

**Solución:**
1. Ajustar `ef_scale` según recomendación
2. Verificar número de vehículos
3. Revisar factores de emisión COPERT

### Problema: FAC2 bajo (<0.5)

**Causas:**
- Variabilidad temporal no capturada
- Condiciones de contorno incorrectas

**Solución:**
1. Aumentar pasos temporales (`steps`)
2. Reducir `dt` para mejor resolución
3. Revisar altura de mezcla `hmix`

## 📈 Mejoras Avanzadas

### 1. Extender Periodo Temporal

Para mejor estadística, usar al menos 2-6 horas:

```python
SIM_CONFIG = {
    ...
    'steps': 2000,  # 2000 pasos
    'dt': 1.0,      # 1 segundo
    ...
}
```

### 2. Validación Multi-Periodo

Ejecutar validación para diferentes condiciones:
- Mañana (8:00-10:00) - tráfico alto
- Mediodía (12:00-14:00) - tráfico moderado
- Tarde (16:00-18:00) - tráfico alto

### 3. Análisis de Sensibilidad

Variar parámetros clave:

```python
# Test sensibilidad viento
for wind_speed in [2.0, 2.5, 3.0, 3.5, 4.0]:
    SIM_CONFIG['wind_speed'] = wind_speed
    # Ejecutar validación...

# Test sensibilidad λ
for ef_scale in [300, 400, 500, 600, 700]:
    SIM_CONFIG['ef_scale'] = ef_scale
    # Ejecutar validación...
```

### 4. Exportar Reporte PDF

Añadir al final de `validation_cat_enhanced.py`:

```python
# Generar reporte LaTeX/PDF (requiere pdflatex)
from utils.report import generate_latex_report

generate_latex_report(
    val_metrics, 
    SIM_CONFIG, 
    sim_results,
    output='validation_report_CAT.pdf'
)
```

## 📁 Archivos Generados

Después de ejecutar validación:

```
urban_cfd/scripts/
├── validation_cat_enhanced.png  ← Gráficas (6 paneles)
├── validation_results.json      ← Métricas completas
└── validation_output.csv        ← Series temporales (si se ejecuta simulación real)
```

## ✅ Checklist Final para TFG

- [ ] Datos reales del CAT cargados
- [ ] Periodo temporal > 2 horas
- [ ] Factor λ calibrado (|MB| < 20%)
- [ ] Correlación R > 0.8
- [ ] 4/4 criterios cumplidos
- [ ] Gráficas generadas
- [ ] Resultados JSON exportados
- [ ] Análisis de sensibilidad realizado
- [ ] Documentación completa

## 📚 Referencias

1. **Chang & Hanna (2004)** - Criterios de validación
2. **VALIDATION_GUIDE.md** - Guía completa de validación
3. **README.md** - Documentación del modelo

---

**Autor:** Mario - TFG Ingeniería de Sistemas  
**Fecha:** 2025  
**Versión:** 1.0
