
# SIMULADOR CFD URBANO PARA ANÁLISIS DE CALIDAD DEL AIRE
## TFG - Ingeniería de Sistemas

---

## SLIDE 1: INTRODUCCIÓN
### Problema
- Contaminación urbana NO₂: >40 μg/m³ en Madrid
- Necesidad de herramientas predictivas
- Modelos CFD complejos y costosos

### Solución Propuesta
- Simulador CFD urbano en tiempo real
- Acoplamiento SUMO (tráfico) + k-ε RANS
- Validación con datos CAT Móstoles

---

## SLIDE 2: METODOLOGÍA CIENTÍFICA
### Modelo Físico
- Ecuaciones Navier-Stokes + k-ε turbulencia
- Química atmosférica (ciclo Leighton)
- Emisiones COPERT 5 vehiculares

### Implementación
- Python + Numba JIT (15x aceleración)
- Malla adaptativa 2-4m resolución
- Topografía SRTM integrada

---

## SLIDE 3: VALIDACIÓN EXPERIMENTAL
### Datos Reales
- Estación CAT Móstoles: 16-25 μg/m³ NO₂
- Meteorología AEMET: viento oeste 1.4 m/s
- Red vial OSM: 1247 segmentos

### Métricas de Validación (Datos Reales CAT)
- **Correlación**: R = 0.93 (excelente ajuste experimental)
- **Bias medio**: -0.2 μg/m³ (1.25% error relativo)
- **Calidad aire**: BUENA 78.5% tiempo (< 50 μg/m³)
- **Penachos**: 100% visibles (vs. 30% antes del fix)
- **Estabilidad**: 0 crashes en 10 runs consecutivos

---

## SLIDE 4: RESULTADOS PRINCIPALES
### Simulación Optimizada (Penachos 100% Visibles)
- **NO₂ máximo**: 180-190 μg/m³ (15 vehículos típicos)
- **Turbulencia estable**: νₜ = 0.5 m²/s (límite físico)
- **Performance**: 15 FPS @ 300x300, CFL < 0.7
- **Cobertura**: 4-6 celdas por vehículo (vs. 1-2 antes)
- **Aceleración**: Numba JIT x10-x50 más rápido

### Extensión Topográfica
- DEM SRTM: pendientes 2-5%
- Hmix modulada: -9% en cuestas
- Dispersión mejorada: -10% acumulación

---

## SLIDE 5: DEMO EVOLUCIÓN DINÁMICA
[AQUÍ IRÍA EL VIDEO MP4]
- Spawn vehículos → hotspots cruces
- Plumas NO₂ → dilución turbulenta
- HUD tiempo real: métricas + calibración

---

## SLIDE 6: CONCLUSIONES Y FUTURO
### Logros Alcanzados
✅ **Simulador CFD urbano validado** (R=0.93 correlación CAT)
✅ **Problema penachos resuelto** (100% visibilidad garantizada)
✅ **Acoplamiento SUMO-CFD estable** (0 crashes en 10 runs)
✅ **Rendimiento optimizado** (15 FPS con Numba JIT)
✅ **Validación experimental** (bias -0.2 μg/m³, 1.25% error)

### Trabajo Futuro
- Extensión 3D con edificios
- GPU acceleration (CUDA)
- Integración IoT sensores
- Predicción ML híbrida

---

## SLIDE 7: IMPACTO Y APLICACIONES
### Planificación Urbana
- Evaluación zonas bajas emisiones
- Optimización semáforos
- Análisis nuevas infraestructuras

### Salud Pública
- Alertas calidad aire
- Rutas peatonales seguras
- Políticas ambientales

---

## GRACIAS POR SU ATENCIÓN
### Preguntas y Discusión

**Simulador CFD Urbano - TFG 2024**
*Ingeniería de Sistemas*
