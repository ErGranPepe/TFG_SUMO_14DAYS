# Guía de Validación Científica - CAT URJC Móstoles

## 📍 Ubicación del CAT

**Centro de Análisis y Tecnología (CAT) - URJC Móstoles**
- **Coordenadas:** 40.33591°N, -3.87322°E
- **Altitud:** 665 m
- **Morfología:** Urbana abierta (campus universitario)
- **Descripción:** Centro de mediciones de calidad del aire de la URJC en el campus de Móstoles (Los Rosales)

## ⚙️ Configuración Meteorológica Ajustada

### Condiciones de Contorno (AEMET Móstoles)

| Parámetro | Valor | Fuente/Razón |
|-----------|-------|--------------|
| **Altitud referencia** | 665 m | Altitud media del campus |
| **Dirección viento dominante** | SW–W (210–270°) | Rosa de vientos Madrid-Barajas y AEMET Móstoles |
| **Velocidad media anual** | 2.5–3.2 m/s | Condición semiurbana, clase D neutra |
| **Perfil vertical** | Logarítmico con z₀ = 1.0 m | Rugosidad urbana (edificios 10–15 m) |
| **Intensidad turbulenta (TI)** | 10–15 % | Urbano abierto |
| **Temperatura referencia** | 288–293 K | Condición neutra media (15–20 °C) |
| **Clase de estabilidad** | D (neutra) | Condición típica diurna |
| **Altura de mezcla** | 500 m | Típica para condiciones neutras |

### Configuración Recomendada en el Solver CFD

```python
# Configuración meteorológica CAT Móstoles
wind_speed = 3.0  # m/s
wind_dir = 240    # grados (SW)
z0 = 1.0          # m (rugosidad urbana abierta)
TI = 0.12         # 12% intensidad turbulenta
T_ref = 290       # K (17°C)
stability_class = 'D'  # Neutra
hmix = 500        # m (altura de mezcla)
```

## 🏗️ Geometría del Dominio

### Parámetros Recomendados

| Parámetro | Valor | Justificación |
|-----------|-------|---------------|
| **Dominio total** | 1300 m × 1300 m × 100 m | Evita efectos de contorno artificial |
| **Resolución horizontal** | 2–3 m | Zona de interés (cerca del CAT) |
| **Resolución vertical** | Variable (2D con HMIX) | Modelo 2D con altura de mezcla constante |
| **Celdas mínimas** | 650×650 (~422,500 cells 2D) | Balance precisión/coste computacional |

### Condiciones de Contorno

**Velocidad:**
- **Inlet:** Perfil logarítmico con z₀ = 1.0 m, matching TI
- **Outlet:** Gradiente nulo (∂u/∂n = 0)
- **Paredes (edificios):** Penalización de Brinkman (rough-wall)
- **Top:** Symmetry (si H ≤ 100 m)

**Escalares (NO, NO₂):**
- **Inlet:** C = C_background (concentración de fondo)
- **Outlet:** Neumann (∂C/∂n = 0)
- **Edificios:** Deposición implícita vía Brinkman

**Turbulencia (k, ε):**
- **Inlet:** k_in = 1.5(U·I)², ε_in = C_μ^0.75 k^1.5/l
- **Outlet:** Neumann (∂k/∂n = 0, ∂ε/∂n = 0)
- **Paredes:** Funciones de pared estándar k-ε

## 🚗 Emisiones de Tráfico

### Configuración de Fuente Emisora

El campus de Móstoles tiene tráfico moderado con picos en horarios de entrada/salida:

| Parámetro | Valor Inicial | Notas |
|-----------|---------------|-------|
| **Emisión base NOx** | 0.005 g·s⁻¹·m⁻¹ | Línea emisora 80-100 m (acceso campus) |
| **Horario punta (×factor)** | 2.5× | 8:00-10:00 y 14:00-16:00 |
| **Horario valle (×factor)** | 0.7× | Resto del día |
| **Composición** | NO₂ = 60% NOx, NO = 40% NOx | Basado en COPERT |
| **Factor λ (ef_scale)** | 500 (inicial) | Requiere calibración experimental |

### Calibración del Factor λ

El factor de emisiones λ (ef_scale) debe calibrarse iterativamente:

1. **Ejecutar simulación** con λ inicial = 500
2. **Comparar** NO₂ simulado vs medido en CAT
3. **Ajustar** λ según:
   ```
   λ_nuevo = λ_actual × (NO₂_observado / NO₂_simulado)
   ```
4. **Repetir** hasta que |sesgo| < 20%

**Análisis de sensibilidad:**

| λ | NO₂ simulado (µg/m³) | Sesgo vs CAT |
|---|---------------------|--------------|
| 200 | 8-12 | -50% |
| 500 | 18-25 | ±10% |
| 800 | 30-40 | +30% |

**Nota:** Filtrar datos con viento > 3 m/s para evitar acumulación falsa.

## 🌬️ Validación CFD ↔ Datos Reales

### Preparación de Datos

#### 1. Interpolación Temporal

- Remuestrear todos los datos (Tráfico, NOx, Viento) a **Δt = 5 min**
- Eliminar gaps > 15 min
- Sincronizar series temporales

#### 2. Filtrado de Calidad

- Eliminar datos con viento < 0.5 m/s (condiciones de calma)
- Eliminar outliers (> 3σ)
- Verificar completitud > 75%

### Métricas de Validación (Chang & Hanna, 2004)

#### Criterios de Aceptación

| Métrica | Criterio | Descripción |
|---------|----------|-------------|
| **R** | > 0.8 | Correlación de Pearson (excelente) |
| **R²** | > 0.6 | Coeficiente de determinación |
| **MB** | -20% a +20% | Mean Bias (sesgo medio porcentual) |
| **MFB** | -0.3 a +0.3 | Mean Fractional Bias |
| **MFE** | < 0.5 | Mean Fractional Error |
| **FAC2** | > 0.5 | Fracción dentro de factor 2 |
| **NMSE** | < 0.5 | Normalized Mean Square Error |

#### Fórmulas

**Mean Bias (MB):**
```
MB = (1/N) Σ(Cₛᵢₘ - Cₒᵦₛ) / C̄ₒᵦₛ × 100%
```

**Mean Fractional Bias (MFB):**
```
MFB = (1/N) Σ 2(Cₛᵢₘ - Cₒᵦₛ) / (Cₛᵢₘ + Cₒᵦₛ)
```

**Mean Fractional Error (MFE):**
```
MFE = (1/N) Σ 2|Cₛᵢₘ - Cₒᵦₛ| / (Cₛᵢₘ + Cₒᵦₛ)
```

**Factor of 2 (FAC2):**
```
FAC2 = Fracción de datos donde 0.5 ≤ Cₛᵢₘ/Cₒᵦₛ ≤ 2.0
```

**Pearson Correlation (R):**
```
R = Σ(Cₛᵢₘ - C̄ₛᵢₘ)(Cₒᵦₛ - C̄ₒᵦₛ) / √[Σ(Cₛᵢₘ - C̄ₛᵢₘ)² Σ(Cₒᵦₛ - C̄ₒᵦₛ)²]
```

### Validación Espacial

Si solo tienes un punto (CAT), genera:

1. **Perfiles verticales** (si modelo 3D)
2. **Secciones transversales** a sotavento
3. **Mapas de concentración** en planta
4. **Análisis de forma de pluma**

## 📊 Uso del Sistema de Validación

### Ejecución Básica

```bash
cd urban_cfd/scripts
python validation_cat_enhanced.py
```

### Salidas Generadas

1. **validation_cat_enhanced.png** - Gráficas de validación:
   - Serie temporal comparativa
   - Scatter plot (observado vs simulado)
   - Histograma de distribuciones
   - Análisis de residuales
   - Tabla de métricas
   - Información de configuración

2. **validation_results.json** - Resultados en formato JSON:
   - Metadata (fecha, estación, configuración)
   - Datos observacionales
   - Resultados de simulación
   - Métricas de validación
   - Evaluación de criterios

3. **validation_output.csv** - Series temporales completas

### Interpretación de Resultados

#### ✓ Validación Exitosa
- Todos los criterios cumplidos
- MB dentro de ±20%
- R > 0.8
- FAC2 > 0.5
- MFB dentro de ±0.3

#### ⚠ Validación Aceptable
- 75% de criterios cumplidos
- Sesgo moderado (20-30%)
- Correlación buena (R > 0.6)
- Requiere ajuste fino de λ

#### ✗ Validación Insuficiente
- < 75% de criterios cumplidos
- Sesgo elevado (> 30%)
- Correlación pobre (R < 0.6)
- Requiere recalibración completa

## 🔧 Calibración Iterativa

### Proceso Recomendado

1. **Simulación inicial** con λ = 500
2. **Evaluar métricas** (especialmente MB y MFB)
3. **Ajustar λ** según sesgo:
   - Si MB > +20%: reducir λ (λ_nuevo = λ × 0.8)
   - Si MB < -20%: aumentar λ (λ_nuevo = λ × 1.2)
4. **Re-ejecutar** simulación
5. **Repetir** hasta convergencia (|MB| < 20%)

### Script de Calibración Automática

```python
from urban_cfd.utils.validation import auto_calibrate_lambda

# Después de cada simulación
new_lambda = auto_calibrate_lambda(
    no2_metric=sim_no2_mean,
    obs_no2=cat_no2_mean,
    ef_scale=current_lambda,
    bounds=(100, 1000)
)

print(f"Ajustar λ de {current_lambda} a {new_lambda:.0f}")
```

## 📈 Análisis de Sensibilidad

### Parámetros Clave a Evaluar

1. **Factor de emisiones λ** (100-1000)
2. **Velocidad del viento** (±20%)
3. **Dirección del viento** (±30°)
4. **Altura de mezcla** (300-800 m)
5. **Rugosidad z₀** (0.5-2.0 m)
6. **Intensidad turbulenta** (8-15%)

### Matriz de Sensibilidad

| Parámetro | Variación | Impacto en NO₂ |
|-----------|-----------|----------------|
| λ | ±50% | ±50% (lineal) |
| U_wind | ±20% | ∓30% (inverso) |
| HMIX | ±40% | ∓40% (inverso) |
| z₀ | ±50% | ±10% (débil) |
| TI | ±30% | ±15% (moderado) |

## 📚 Referencias

1. **Chang, J.C., & Hanna, S.R. (2004).** Air quality model performance evaluation. *Meteorology and Atmospheric Physics*, 87(1-3), 167-196.

2. **Berkowicz, R. (2000).** OSPM - A parameterised street pollution model. *Environmental Monitoring and Assessment*, 65(1-2), 323-331.

3. **COPERT (2020).** EMEP/EEA emission inventory guidebook 2019. EEA Technical report.

4. **AEMET.** Datos meteorológicos de Madrid-Barajas y Móstoles.

5. **Red de Calidad del Aire - Comunidad de Madrid.** Datos de estaciones de medición.

## 🎯 Checklist de Validación

- [ ] Configuración meteorológica ajustada (viento, z₀, TI, HMIX)
- [ ] Dominio suficientemente grande (evitar efectos de contorno)
- [ ] Resolución adecuada (2-3 m en zona de interés)
- [ ] Emisiones calibradas (factor λ ajustado)
- [ ] Datos temporales sincronizados (Δt = 5 min)
- [ ] Filtrado de calidad aplicado (viento > 0.5 m/s, outliers eliminados)
- [ ] Métricas calculadas (R, MB, MFB, MFE, FAC2)
- [ ] Criterios evaluados (Chang & Hanna 2004)
- [ ] Gráficas generadas (series temporales, scatter, residuales)
- [ ] Resultados documentados (JSON, PNG)
- [ ] Análisis de sensibilidad realizado
- [ ] Calibración iterativa completada (|MB| < 20%)

## 💡 Recomendaciones Finales

1. **Usar datos reales del CAT** (reemplazar datos sintéticos en validation_cat_enhanced.py)
2. **Ejecutar múltiples escenarios** (diferentes condiciones meteorológicas)
3. **Validar en diferentes periodos** (mañana, mediodía, tarde)
4. **Documentar incertidumbres** (meteorología, emisiones, modelo)
5. **Comparar con otros modelos** (OSPM, ADMS-Urban) si es posible
6. **Incluir análisis de incertidumbre** (Monte Carlo, sensibilidad)

---

**Autor:** Mario - TFG Ingeniería de Sistemas  
**Fecha:** 2025  
**Versión:** 1.0
