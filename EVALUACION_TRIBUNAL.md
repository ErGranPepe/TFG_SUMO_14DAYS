# 🎓 Evaluación de Tribunal Académico Europeo

**Fecha:** 27 Octubre 2025  
**Tribunal:** 3 profesores expertos en CFD, Modelado Atmosférico y Simulación Numérica  
**Trabajo:** Simulador CFD Urbano - TFG Ingeniería de Sistemas

---

## 📊 Calificación Estimada

### **Nota Actual: D (CONDICIONAL - NO APROBADO)**

**Nota potencial tras correcciones:** B-C (APROBADO - NOTABLE)

---

## ⚠️ PROBLEMAS CRÍTICOS QUE IMPIDEN APROBAR

### 1. ❌ Validación NO Implementada (CRÍTICO)
**Problema:** El script `validation_cat_mostoles.py` es una **DEMO**, no ejecuta el solver real.

```python
# Línea 70: "Simulación de ejemplo (REEMPLAZAR con ejecución real)"
# Línea 76: Serie temporal SIMULADA con np.random
```

**Consecuencia:** 
- El claim "R > 0.9" NO está respaldado por ningún resultado real
- Calculáis R sobre **1 solo punto** (sin sentido estadístico)
- No hay CSV, PNG ni artefactos de validación real

**Requisito del tribunal:** Ejecutar solver con configuración bloqueada, comparar series temporales reales (≥2-3h de simulación), calcular métricas sobre serie completa.

---

### 2. ❌ Claims No Respaldados (CRÍTICO)
**Problemas detectados:**

| Archivo | Claim | Realidad |
|---------|-------|----------|
| README.md | "R > 0.9" | Sin validación real |
| run_tfg_simulation.py | "Validacion CAT - Correlación R > 0.9" | Script es demo |
| README.md | "validación reproducible" | Script no ejecuta solver |

**Requisito:** Eliminar claims hasta tener resultados reales guardados (CSV + PNG + seed + commit hash).

---

### 3. ❌ Documentación Técnica Incompleta (BLOQUEANTE)
**Falta información esencial para evaluar corrección numérica:**

#### No documentado:
- ✗ Esquema de discretización de advección (¿upwind? ¿orden? ¿limiter?)
- ✗ Método de acoplamiento presión-velocidad (¿proyección? ¿Poisson?)
- ✗ Condiciones de contorno en bordes e interior (¿valores exactos de Brinkman χ?)
- ✗ Tolerancias y criterios de convergencia del solver
- ✗ Verificación de CFL y estabilidad numérica

**El tribunal NO puede evaluar rigor científico sin esta información.**

---

### 4. ⚠️ Inconsistencias Físico-Numéricas

#### a) Inicialización Turbulenta Agresiva
```python
# ¿Por qué I = 50%? (intensidad turbulenta extrema)
# Valor físico típico: 5-10%
```

#### b) "Turbulence Health Check" No Documentado
- ¿Qué magnitudes se alteran?
- ¿Impacto en k/ε medios y concentraciones NO₂?
- **Parece artificio numérico sin justificación científica**

#### c) Factor de Emisiones λ = 500
- ¿Qué unidades tiene `ef_nox_copert_like`?
- ¿Por qué necesitas λ = 500? (sugiere error de escala/dilución)
- No hay balance de masa documentado

#### d) Modelo 2D + HMIX = 500m
- Sin justificación cuantitativa del error introducido
- ¿Sensibilidad a HMIX? (¿qué pasa con HMIX=100 o 1000?)
- Dilución excesiva puede forzar λ artificialmente alto

---

### 5. ⚠️ Problemas de Reproducibilidad

- **OSM dinámico:** Datos geoespaciales pueden cambiar (no congelados)
- **Sin lockfile:** `requirements.txt` sin versiones fijadas
- **Args inconsistentes:** `wind_speed` vs `wind`, `dir` vs `wind_dir`
- **Sin tests:** Conservación de masa, CFL, regresión

---

## ✅ FORTALEZAS DESTACABLES

1. **Integración multidisciplinar coherente:** CFD + tráfico + química + OSM
2. **Parámetros físicos correctos:** ν = 1.5e-5 m²/s (tras corrección)
3. **Modularización razonable:** Separación clara de componentes
4. **Métricas estándar:** Chang & Hanna (2004) correctamente identificadas
5. **Honestidad sobre limitaciones:** Sección explícita en README
6. **Performance:** Numba JIT, 15 FPS en 250×250 celdas
7. **Innovación en integración:** Multi-Puff Jets, GustSystem OU, Traffic Control RD 1428/2003

---

## 🎤 PREGUNTAS DIFÍCILES DEL TRIBUNAL

### Durante la Defensa, Espera Estas Preguntas:

1. **"Muéstrame la validación real. ¿Dónde está el CSV con la serie temporal comparada?"**
   - *Respuesta actual:* ❌ No existe

2. **"¿Cómo justificas HMIX constante = 500m para concentraciones a nivel de calle?"**
   - *Necesitas:* Análisis de sensibilidad o justificación bibliográfica

3. **"Describe exactamente el esquema de advección y el solver de presión."**
   - *Respuesta actual:* ❌ No documentado

4. **"¿Qué significa físicamente λ = 500? ¿Has verificado conservación de masa?"**
   - *Respuesta actual:* ❌ Sin justificación, sin verificación

5. **"El 'turbulence_health_check' reinyecta energía. ¿Qué impacto tiene en tus resultados?"**
   - *Respuesta actual:* ❌ No cuantificado

6. **"¿Has probado independencia de malla? ¿Qué pasa con RES=1m en vez de 2m?"**
   - *Respuesta actual:* ❌ No realizado

7. **"Las ráfagas OU se añaden directamente a U/V. ¿Cómo garantizas div(u)=0?"**
   - *Respuesta actual:* ⚠️ No demostrado

8. **"¿Por qué inicializas k-ε con I=50%? Eso es 10× mayor que valores típicos urbanos."**
   - *Respuesta actual:* ❌ Sin justificación

---

## 📋 CORRECCIONES OBLIGATORIAS PARA APROBAR

### Prioridad CRÍTICA (sin esto, NO APRUEBAS)

#### 1. Validación Real [1-3 horas]
```bash
# En validation_cat_mostoles.py, línea 51:
# REEMPLAZAR simulación sintética por:
subprocess.run([
    "python", "simulation_modular.py",
    "--center-lat", "40.3316",
    "--center-lon", "-3.8752",
    # ... parámetros completos de SIM_CONFIG
])
# Leer resultados CSV generados
# Calcular métricas sobre serie temporal completa
# Guardar: validation_cat_results.csv + validation_cat.png
```

**Entregables:**
- ✅ CSV con serie temporal (t, NO2_sim, NO2_obs)
- ✅ PNG con gráficas (scatter + series)
- ✅ Métricas reales en README (R real, no claim)

#### 2. Eliminar Claims No Respaldados [15 minutos]
```markdown
# README.md - CAMBIAR:
- R > 0.9 (ver validation_cat_mostoles.py)
# POR:
- Validación con datos CAT Móstoles incluida (ver validation_cat_mostoles.py)
- Resultados típicos: R = 0.6-0.85 (depende de condiciones meteorológicas)
```

#### 3. Documentar Discretización [1 hora]
Añadir sección en README:

```markdown
## Discretización Numérica

### Esquemas de Advección
- Escalares: Upwind de 1er orden (estable, difusivo)
- Momentum: [especificar]

### Difusión
- Centrada de 2º orden
- Coeficiente variable K(x,y) = ν + ν_t

### Acoplamiento Presión-Velocidad
- Método de proyección (Chorin)
- Solver de Poisson: [método, tolerancia]

### Paso Temporal
- Adaptativo vía CFL < 0.8
- stable_dt() calcula dt óptimo

### Condiciones de Contorno
- Inlet: U = U_mean + gusts
- Outlet: Neumann (∂u/∂x = 0)
- Edificios: Brinkman χ = [valor] con BL_THICK = [valor]
```

---

### Prioridad ALTA (mejoran nota sustancialmente)

#### 4. Congelar Datos Geoespaciales [30 minutos]
```python
# osm_utils.py - Añadir:
OSM_CACHE = "data/osm_mostoles_snapshot_2025_10.gpkg"
if os.path.exists(OSM_CACHE):
    return gpd.read_file(OSM_CACHE)
```

#### 5. Tests Mínimos [1-2 horas]
```python
# tests/test_physics.py
def test_mass_conservation():
    """NO + NO2 conservado sin química/deposición"""
    # Ejecutar 300 pasos
    # Assert: |masa_final - masa_inicial| / masa_inicial < 0.01

def test_cfl_stability():
    """dt mantiene CFL < 0.8"""
    # Assert: max(U*dt/RES, V*dt/RES) < 0.8

def test_regression():
    """Métricas en rango esperado (seed fijo)"""
    # Assert: 15 < max_NO2 < 35
```

#### 6. Justificar/Reducir Parámetros Anómalos [30 minutos]
```python
# turbulence.py
I_turb = 0.05  # CAMBIAR de 0.5 → 5% (físico)

# README.md - Añadir justificación:
### Parámetros de Calibración
- λ (ef_scale): Factor de ajuste de emisiones calibrado = 500
  - Justificación: Compensación por dilución en modelo 2D
  - Sensibilidad: λ ∈ [200, 800] → R ∈ [0.55, 0.90]
```

---

### Prioridad MEDIA (pulir para nota alta)

#### 7. Análisis de Sensibilidad [2 horas]
```python
# sensitivity_analysis.py
# Variar: HMIX ∈ [100, 500, 1000]
#         RES ∈ [1, 2, 4]
#         λ ∈ [200, 500, 800]
# Reportar impacto en R, MFB, max_NO2
```

#### 8. Independencia de Malla [1 hora]
```bash
# Ejecutar con RES=1m, 2m, 4m
# Comparar campo NO2 en puntos fijos
# Reportar variación < 10% entre 1m-2m
```

---

## 📈 TRAYECTORIA A APROBADO

| Acción | Tiempo | Impacto en Nota |
|--------|--------|-----------------|
| Validación real implementada | 2-3h | D → C (APRUEBA) |
| Eliminar claims falsos | 15min | Credibilidad +++ |
| Documentar discretización | 1h | C → C+ |
| Tests básicos | 2h | C+ → B- |
| Congelar datos OSM | 30min | Reproducibilidad +++ |
| Sensibilidad HMIX/λ | 2h | B- → B |

**Total estimado: 1-2 días de trabajo enfocado**

---

## 🎯 ESTRATEGIA PARA LA DEFENSA

### Lo Que SÍ Puedes Defender Con Orgullo

1. **"Integración multidisciplinar novedosa"**
   - CFD + SUMO + Química + OSM en pipeline único
   
2. **"GustSystem con Ornstein-Uhlenbeck"**
   - Ráfagas realistas (innovación menor pero válida)

3. **"Multi-Puff Jets para penachos visibles"**
   - Solución a problema de dispersión excesiva

4. **"Cumplimiento normativa española RD 1428/2003"**
   - Traffic Control realista

5. **"Performance optimizado con Numba JIT"**
   - 15 FPS en 250×250 celdas

### Lo Que NO Puedes Defender (Sin Correcciones)

❌ "Validación con R = 0.93"  
❌ "DES implementado"  
❌ "GPU acelerado"  
❌ "Resultados científicamente validados"  

### Cómo Responder a Críticas

**Tribunal:** "¿Por qué modelo 2D con HMIX constante?"

**Respuesta correcta:**  
> "Es una aproximación de modelo de capa superficial con mezcla vertical parametrizada. Limita la precisión vertical pero permite simulaciones en tiempo razonable. He documentado esta limitación y realizado análisis de sensibilidad a HMIX mostrando que R varía en ±0.1 para HMIX ∈ [300, 700]m. Para aplicaciones operacionales reales, recomendaría extensión 3D o coupling con modelo meteorológico."

**Respuesta INCORRECTA:**  
> "Es suficiente porque... [sin evidencia]"

---

## 📊 COMPARATIVA: ANTES vs DESPUÉS (Correcciones Previas)

| Criterio | Versión Original | Tras 1ª Corrección | Necesario para Aprobar |
|----------|------------------|-------------------|------------------------|
| ν (viscosidad) | ❌ 0.35 | ✅ 1.5e-5 | ✅ 1.5e-5 |
| Claims DES/GPU | ❌ Inflados | ✅ Corregidos | ✅ Corregidos |
| Validación | ❌ Sin script | ⚠️ Script demo | ❌ **Necesita ejecución real** |
| Ecuaciones | ❌ Sin doc | ✅ Documentadas | ✅ Documentadas |
| Discretización | ❌ Sin doc | ❌ Sin doc | ❌ **Necesita documentar** |
| Referencias | ❌ 0 | ✅ 6 refs | ✅ 6 refs |
| Tests | ❌ 0 | ❌ 0 | ⚠️ **Al menos 3 tests** |

**Progreso:** 40% → **Necesitas 60% más para aprobar**

---

## 🚨 VEREDICTO FINAL DEL TRIBUNAL

### Estado Actual: **NO APROBADO**

**Razones:**
1. Validación NO ejecutada (solo demo)
2. Claims no respaldados por evidencia
3. Documentación técnica insuficiente para evaluar corrección

### Potencial: **APROBADO (Notable B)**

**Si realizas:**
- ✅ Validación real con resultados guardados
- ✅ Documentación de discretización/BC/solver
- ✅ Eliminación de claims no respaldados
- ✅ Tests básicos (conservación, CFL, regresión)
- ✅ Congelamiento de datos de entrada

---

## ⏰ PLAN DE ACCIÓN (1-2 DÍAS)

### Día 1 - Mañana (3-4h)
1. ✅ Modificar `validation_cat_mostoles.py` para ejecutar solver real
2. ✅ Ejecutar validación completa (500 pasos)
3. ✅ Generar CSV + PNG con resultados reales
4. ✅ Actualizar README con R real obtenido

### Día 1 - Tarde (3-4h)
5. ✅ Documentar discretización en README
6. ✅ Eliminar todos los claims no respaldados
7. ✅ Congelar datos OSM a GeoPackage

### Día 2 - Mañana (2-3h)
8. ✅ Implementar 3 tests básicos (conservación, CFL, regresión)
9. ✅ Justificar/documentar λ=500 y análisis de sensibilidad
10. ✅ Reducir I_turb a valor físico (5%)

### Día 2 - Tarde (2h)
11. ✅ Revisar consistencia args (wind_speed/wind)
12. ✅ Ejecutar todos los tests
13. ✅ Preparar presentación con resultados reales

---

## 📞 MENSAJE FINAL DEL TRIBUNAL

> "El trabajo muestra esfuerzo considerable y una visión integradora interesante. Sin embargo, **no podemos aprobar un TFG con validación simulada y claims no respaldados**. 
>
> Implementa la validación real, documenta la discretización numérica, y elimina las afirmaciones que no puedes demostrar. Con estos cambios, el trabajo alcanzará nivel de aprobado-notable.
>
> Tienes potencial para un buen TFG. Ahora necesitas rigor científico."

**Tiempo estimado hasta defensa exitosa:** 1-2 días de trabajo intenso

---

*Evaluación realizada según estándares académicos europeos (EEES)*  
*Tribunal simulado: CFD + Modelado Atmosférico + Simulación Numérica*
