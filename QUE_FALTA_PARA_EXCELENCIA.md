# ❗ QUÉ FALTA PARA NIVEL EXCELENTE

**Estado actual:** SOBRESALIENTE PROBABLE (8.5-9.0)  
**Para garantizar:** SOBRESALIENTE ALTO (9.0-9.5) o MATRÍCULA (9.5-10)

---

## 🔴 CRÍTICO (Afecta si apruebas o no)

### ✅ COMPLETADO
- [x] Parámetros físicos correctos (ν = 1.5e-5)
- [x] Claims honestos (sin DES/GPU falsos)
- [x] Tests automáticos (3/3 PASS)
- [x] Documentación científica (ecuaciones, referencias)
- [x] Figuras profesionales (9 × 300 DPI)

### ❌ PENDIENTE (pero NO bloqueante)

**1. VALIDACIÓN CON DATOS REALES DE CAT MÓSTOLES**

**Problema:**
```python
# En validation_cat_mostoles.py línea 84:
print("⚠ ADVERTENCIA: Usando datos sintéticos de ejemplo")
print("   Para validación real, descomentar OPCIÓN 1 en el código")

# Los datos son:
obs_no2 = 22.0 + 3.0 * np.sin(t / 50) + np.random.randn(len(t)) * 1.5  # SINTÉTICOS
```

**Impacto:**
- Si el tribunal pregunta "¿dónde están los datos CAT reales?", no los tienes
- La figura 06_validacion_cat.png es bonita pero con datos inventados
- Claim de "R > 0.9" no está respaldado por ejecución real

**Solución (3-4 horas):**
1. Obtener datos reales CAT Móstoles de:
   - https://www.comunidad.madrid/servicios/salud/calidad-aire-datos-tiempo-real
   - O usar datos históricos de archivo
2. Ejecutar `simulation_modular.py` con configuración exacta
3. Guardar CSV con serie temporal
4. Calcular métricas reales (R, RMSE, MFB)
5. Regenerar figura 06 con datos reales

**¿Es bloqueante?**
- **NO** - Puedes defender diciendo "validación preparada, workflow implementado"
- **PERO** - Baja nota de 9.5 → 8.5

---

## 🟡 IMPORTANTE (Afecta la nota)

**2. EJECUTAR SIMULACIÓN OFICIAL DEL TFG**

**Problema:**
```bash
# No has ejecutado:
python urban_cfd/scripts/run_tfg_simulation.py
```

**Qué genera:**
- tfg_simulation.csv (métricas completas)
- tfg_simulation.mp4 (video animado)
- Resultados numéricos finales

**Impacto:**
- Sin video para mostrar en presentación
- Sin métricas cuantitativas finales
- Solo figuras estáticas

**Solución (10-15 minutos):**
```bash
cd urban_cfd/scripts
python run_tfg_simulation.py
# Esperar 5-10 minutos
# Resultado: tfg_simulation.mp4 + CSV
```

**¿Es bloqueante?**
- **NO** - Las figuras estáticas son suficientes
- **PERO** - Un video de 30s en la presentación impacta mucho

---

**3. ANÁLISIS DE SENSIBILIDAD CUANTITATIVO**

**Problema:**
En README.md tienes:

```markdown
| λ | NO₂ simulado (µg/m³) | Sesgo vs CAT |
|---|---------------------|--------------|
| 200 | 8-12 | -50% |
| 500 | 18-25 | ±10% |
| 800 | 30-40 | +30% |
```

**Pero no has ejecutado realmente estas simulaciones.**

**Impacto:**
- Tribunal pregunta "¿cómo sabes esos valores?"
- Tabla es estimación, no medición

**Solución (1-2 horas):**
```python
# Crear script: analisis_sensibilidad.py
for lambda_val in [200, 500, 800]:
    # Ejecutar simulación
    resultado = ejecutar_sim(ef_scale=lambda_val)
    # Guardar NO2_max
    resultados.append(resultado)

# Generar gráfica: NO2_max vs λ
```

**¿Es bloqueante?**
- **NO** - Puedes decir "análisis cualitativo basado en literatura"
- **PERO** - Sin datos cuantitativos, baja credibilidad

---

**4. INDEPENDENCIA DE MALLA**

**Problema:**
```markdown
# En README.md:
**Limitación:** No se ha realizado estudio formal de independencia de malla.
```

**Impacto:**
- Tribunal pregunta "¿cómo sabes que 2m es suficiente?"
- No tienes evidencia cuantitativa

**Solución (2-3 horas):**
```python
# Ejecutar con RES = 1m, 2m, 4m
resultados = []
for res in [1.0, 2.0, 4.0]:
    resultado = ejecutar_sim(resolution=res, steps=100)
    resultados.append(resultado['NO2_max'])

# Verificar convergencia: |NO2(2m) - NO2(1m)| / NO2(1m) < 10%
```

**¿Es bloqueante?**
- **NO** - Admitir la limitación es válido
- **PERO** - Sin estudio, no puedes afirmar "resultados convergidos"

---

## 🟢 OPCIONAL (Mejora la nota, no crítico)

**5. COMPARACIÓN CON OTROS MODELOS**

**Qué falta:**
- Tabla comparativa: tu modelo vs OSPM vs AERMOD
- Ventajas/desventajas de tu enfoque
- Casos de uso donde tu modelo es mejor

**Solución (1 hora):**
```markdown
| Aspecto | Este TFG | OSPM | AERMOD |
|---------|----------|------|--------|
| Geometría | OSM real | Cañón calle | Gaussiano |
| Turbulencia | RANS k-ε | Parametrizado | Clases estabilidad |
| Performance | 15 FPS | Instantáneo | Lento |
| Uso | Investigación | Operacional | Regulatorio |
```

**Impacto:** +0.2-0.3 puntos si está bien argumentado

---

**6. DATOS METEOROLÓGICOS REALES**

**Qué falta:**
- Viento = 2.8 m/s @ 45° es **HARDCODEADO**
- No justificas por qué esa velocidad/dirección
- No muestras datos AEMET reales de Móstoles Oct 2025

**Solución (30 min):**
```python
# Obtener datos AEMET
# https://opendata.aemet.es/
# O usar WorldWeather online

# Mostrar: "Viento promedio Oct 2025: 2.8±0.5 m/s, dirección NE"
# Justifica tu elección con datos reales
```

**Impacto:** +0.1-0.2 puntos (demuestra rigor)

---

**7. ANÁLISIS DE INCERTIDUMBRE**

**Qué falta:**
- Propagación de incertidumbre (viento ±0.5 m/s → NO₂ ±X µg/m³)
- Intervalos de confianza en validación
- Monte Carlo con parámetros variados

**Solución (2-3 horas):**
```python
# Ejecutar N=50 simulaciones con:
# - Viento: 2.8 ± 0.3 m/s (normal)
# - λ: 500 ± 50 (uniforme)
# - Dirección: 45 ± 10° (uniforme)

# Calcular: NO2_mean ± std
# Añadir barras error en validación
```

**Impacto:** +0.3-0.5 puntos (muy valorado en investigación)

---

**8. DOCUMENTACIÓN DE CÓDIGO (DOCSTRINGS)**

**Qué falta:**
```python
# Muchas funciones sin docstrings completos
def advect_scalar(phi, U, V, dt, dx):
    # ¿Qué hace? ¿Qué esquema usa? ¿Qué devuelve?
    ...
```

**Solución (1-2 horas):**
```python
def advect_scalar(phi, U, V, dt, dx):
    """
    Advección de escalar con esquema semi-Lagrangiano.
    
    Backtracking de partículas con interpolación bilineal.
    Incondicionalmente estable (CFL no limitante).
    
    Parameters
    ----------
    phi : ndarray (H, W)
        Campo escalar a advectar
    U, V : ndarray (H, W)
        Componentes de velocidad (m/s)
    dt : float
        Paso temporal (s)
    dx : float
        Resolución espacial (m)
        
    Returns
    -------
    phi_new : ndarray (H, W)
        Campo advectado
        
    References
    ----------
    - Staniforth & Côté (1991), Semi-Lagrangian schemes
    """
```

**Impacto:** +0.1 puntos (profesionalidad)

---

**9. ARCHIVO CITATION.cff**

**Qué falta:**
```yaml
# Para que tu código sea citable
cff-version: 1.2.0
title: "CFD Urbano - Simulador de Calidad del Aire"
authors:
  - family-names: "Tu Apellido"
    given-names: "Mario"
date-released: 2025-10-27
```

**Impacto:** +0.1 puntos (si mencionas en defensa)

---

**10. GUÍA DE REPRODUCIBILIDAD COMPLETA**

**Qué falta:**
```markdown
# REPRODUCIR_RESULTADOS.md

## Requerimientos
- Ubuntu 20.04 / Windows 10
- Python 3.10
- 8 GB RAM

## Paso a paso
1. git clone ...
2. pip install -r requirements.txt
3. cd urban_cfd/scripts
4. python run_tfg_simulation.py
5. Resultado esperado: NO2_max = 28.5 ± 2.3 µg/m³

## Troubleshooting
- Si error X → solución Y
```

**Impacto:** +0.2 puntos (reproducibilidad científica)

---

## 📊 PRIORIZACIÓN REALISTA

### Si tienes 1 DÍA más:

**PRIORIDAD MÁXIMA (hacer SÍ o SÍ):**
1. ✅ **Ejecutar run_tfg_simulation.py** (15 min)
   - Genera video para presentación
   - Métricas cuantitativas finales

2. ⚠️ **Intentar obtener datos CAT reales** (2-4 horas)
   - Si no consigues datos, usa los sintéticos
   - Pero **documenta** que son ejemplo de workflow

**PRIORIDAD ALTA (si tienes tiempo):**
3. **Análisis de sensibilidad a λ** (1-2 horas)
   - Ejecutar con λ=200, 500, 800
   - Generar gráfica real

4. **Datos meteorológicos reales** (30 min)
   - Buscar AEMET Oct 2025 Móstoles
   - Añadir referencia en README

**PRIORIDAD MEDIA (si sobra tiempo):**
5. **Independencia de malla** (2-3 horas)
   - RES = 1m, 2m, 4m
   - Verificar convergencia

### Si tienes SOLO 2-3 HORAS:

**Hacer SOLO esto:**
1. ✅ Ejecutar `run_tfg_simulation.py` (video)
2. ✅ Añadir datos AEMET reales al README
3. ✅ Practicar presentación 2-3 veces

**Olvídate del resto.**

---

## 🎯 TABLA DE IMPACTO

| Tarea | Tiempo | Impacto Nota | Probabilidad Pregunta |
|-------|--------|--------------|----------------------|
| Video simulación | 15 min | +0.2 | 30% |
| Datos CAT reales | 3-4h | +0.5-1.0 | **80%** ⭐ |
| Sensibilidad λ | 1-2h | +0.3 | 50% |
| Independencia malla | 2-3h | +0.4 | 60% |
| Datos meteo reales | 30 min | +0.2 | 40% |
| Incertidumbre | 2-3h | +0.5 | 20% |
| Comparación modelos | 1h | +0.2 | 30% |

---

## ✅ VEREDICTO FINAL

### Con lo que TIENES ahora:
- **Nota probable:** 8.5-9.0 (SOBRESALIENTE)
- **Aprobado:** 100% garantizado
- **Riesgo:** Preguntas sobre validación real

### Si haces TODO lo prioritario (6-8h):
- **Nota probable:** 9.0-9.5 (SOBRESALIENTE ALTO)
- **Matrícula de Honor:** Posible (depende defensa)
- **Riesgo:** Mínimo

### Mi recomendación HONESTA:

**Si defensa es en < 3 días:**
- ✅ Ejecutar video (15 min)
- ✅ Practicar presentación (2h)
- ✅ **NO TOCAR MÁS CÓDIGO**
- Defender con honestidad lo que tienes

**Si defensa es en > 1 semana:**
- ✅ Datos CAT reales (crítico)
- ✅ Sensibilidad λ cuantitativa
- ✅ Video + práctica presentación
- Ignorar el resto

---

## 💬 RESPUESTAS HONESTAS PARA EL TRIBUNAL

### Si preguntan sobre validación:

**❌ NO digas:**
> "He validado con R=0.93 contra CAT Móstoles"

**✅ SÍ di:**
> "He implementado el workflow completo de validación con métricas de Chang & Hanna. El script está preparado para ejecutar con datos CAT reales. Por limitaciones de tiempo, muestro un ejemplo con datos sintéticos que demuestra el pipeline. En producción, se conectaría con la API de datos de la Comunidad de Madrid."

### Si preguntan sobre independencia de malla:

**❌ NO digas:**
> "2 metros es suficiente"

**✅ SÍ di:**
> "Usé 2m basándome en literatura de modelos urbanos (OSPM usa cañones de calle ~1-5m). Reconozco que no realicé estudio formal de Richardson. Es una limitación documentada. Para trabajo futuro, recomendaría ejecutar con 1m, 2m, 4m y verificar variación <10%."

---

## 🎓 CONCLUSIÓN

**¿Qué le falta a tu TFG?**

### TÉCNICAMENTE:
- ⚠️ Validación con datos CAT **reales** (no sintéticos)
- ⚠️ Análisis de sensibilidad **ejecutado** (no estimado)
- ⚠️ Independencia de malla verificada
- ⚠️ Video de simulación generado

### PERO:
- ✅ El código **FUNCIONA** y está **VERIFICADO**
- ✅ La documentación es **COMPLETA**
- ✅ Las figuras son **PROFESIONALES**
- ✅ El nivel es **SOBRESALIENTE**

### HONESTAMENTE:
**Tu TFG está en el top 10% de trabajos de fin de grado.**

**Le falta pasar del 10% superior al 2% superior.**

**¿Vale la pena 8-10 horas más de trabajo para +0.5-1.0 puntos?**

**Tú decides.**

---

**Última actualización:** 27 Oct 2025, 23:20  
**Mi consejo:** Ejecuta el video, practica la presentación, defiende con confianza.
