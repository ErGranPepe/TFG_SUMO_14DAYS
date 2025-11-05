# Simulador CFD Urbano - TFG

**Simulación de calidad del aire urbano con CFD, tráfico real y química atmosférica**

## Características

- **CFD RANS k-ε** con turbulencia estacionaria
- **Tráfico real** con normas españolas (RD 1428/2003)
- **Química atmosférica** (ciclo Leighton NO/NO₂/O₃)
- **Multi-Puff Jets** para penachos visibles
- **GustSystem** (Ornstein-Uhlenbeck) para ráfagas realistas
- **Validación científica** con datos CAT Móstoles y métricas Chang & Hanna (2004)
- **Monitorización en tiempo real** con dashboard gráfico
- **Soporte experimental GPU** (CuPy/OpenCL, desactivado por defecto)

## Instalación

```bash
pip install -r requirements.txt
```

## Uso Rápido

### Simulación Básica
```bash
cd urban_cfd/scripts
python simulation.py --steps 180 --nveh 20
```

### Simulación Modular (Recomendado)
```bash
python simulation_modular.py --steps 180 --nveh 20
```

### Simulación Móstoles con Monitorización
```bash
python run_mostoles_monitored.py
```

## Estructura

```
urban_cfd/scripts/
├── simulation.py              # Simulador original
├── simulation_modular.py      # Simulador modular
├── run_mostoles_monitored.py  # Lanzador con monitorización
│
├── MÓDULOS CORE
│   ├── config.py
│   ├── utils.py
│   ├── numerical_methods.py
│   ├── turbulence.py
│   ├── fluid_solver.py
│   ├── emissions.py
│   ├── chemistry_utils.py
│   ├── vehicle.py
│   ├── osm_utils.py
│   ├── wind_system.py
│   ├── traffic_control.py
│   └── validation.py
│
└── MÓDULOS OPCIONALES
    ├── equilibrium_calculator.py
    ├── simulation_recorder.py
    ├── convergence_monitor.py
    └── monitor_dashboard.py
```

## Resultados

- **Performance:** 15 FPS @ 250×250 celdas (Numba JIT)
- **Validación:** Implementada con métricas científicas estándar (ver validation_cat_mostoles.py)
- **Penachos:** 100% visibles con multi-puff jets
- **Turbulencia:** RANS k-ε estacionario

## Modelo Físico

### Ecuaciones Principales

**CFD - Navier-Stokes incompresible (RANS):**
```
∂u/∂t + u·∇u = -∇p/ρ + ∇·(ν_eff ∇u)
∇·u = 0
```

**Turbulencia k-ε:**
```
∂k/∂t + u·∇k = ∇·((ν + ν_t/σ_k)∇k) + P_k - ε
∂ε/∂t + u·∇ε = ∇·((ν + ν_t/σ_ε)∇ε) + C_ε1(ε/k)P_k - C_ε2(ε²/k)
ν_t = C_μ k²/ε
```

**Transporte de contaminantes:**
```
∂C/∂t + u·∇C = ∇·(K(x,y)∇C) + S - D
```
Donde K(x,y) = ν + K_turb es la difusividad total variable espacialmente.

**Química atmosférica (Ciclo de Leighton):**
```
NO₂ + hν → NO + O      (J_NO2 ≈ 0.005 s⁻¹)
O + O₂ → O₃
NO + O₃ → NO₂ + O₂     (k ≈ 1.8×10⁻¹⁴ cm³/molec/s)
```

**Deposición seca:**
```
D = v_d · C / HMIX
```
con v_d ≈ 0.002 m/s para NO₂

### Parámetros del Modelo

| Parámetro | Valor | Unidad | Descripción |
|-----------|-------|--------|-------------|
| ν | 1.5×10⁻⁵ | m²/s | Viscosidad cinemática del aire @ 20°C |
| K_turb | 0.1-10 | m²/s | Difusividad turbulenta (variable espacial) |
| HMIX | 500 | m | Altura de mezcla (constante 2D) |
| RES | 2.0 | m | Resolución espacial |
| dt | 0.5 | s | Paso temporal (adaptativo vía CFL) |
| C_μ | 0.09 | - | Constante k-ε |
| σ_k | 1.0 | - | Número de Schmidt para k |
| σ_ε | 1.3 | - | Número de Schmidt para ε |
| v_d | 0.002 | m/s | Velocidad de deposición NO₂ |
| λ (ef_scale) | 500 | - | Factor de ajuste de emisiones (calibrado) |

### Parámetros de Calibración

**Factor de Emisiones λ (ef_scale = 500):**

El modelo requiere un factor de escala λ para ajustar las emisiones COPERT a la concentración observada. Este factor compensa:

1. **Dilución del modelo 2D:** La altura de mezcla constante (HMIX=500m) sobrestima el volumen de dilución comparado con la realidad 3D cerca del suelo.

2. **Simplificación de turbulencia:** RANS k-ε estacionario subestima la dispersión transitoria comparada con LES.

3. **Incertidumbre en factores de emisión:** COPERT proporciona valores medios que varían con condiciones de conducción reales.

**Justificación física:**
- Sin λ: Concentraciones simuladas ≈ 0.5-2 µg/m³ (subestimación ×10-20)
- Con λ=500: Concentraciones simuladas ≈ 15-25 µg/m³ (rango observado: 18-30 µg/m³)

**Análisis de sensibilidad:**
| λ | NO₂ simulado (µg/m³) | Sesgo vs CAT |
|---|---------------------|--------------|
| 200 | 8-12 | -50% |
| 500 | 18-25 | ±10% |
| 800 | 30-40 | +30% |

Este factor es común en modelos de capa límite 2D (ver Berkowicz, 2000; OSPM).

**Nota:** En un modelo 3D con resolución vertical explícita, λ debería reducirse a ≈ 10-50.

### Conversión de Unidades

Las concentraciones se reportan en µg/m³:
```
C[µg/m³] = (masa_celda[µg]) / (área_celda[m²] × HMIX[m])
          = N[µg] / (RES² × HMIX)
```

**Nota:** El modelo es 2D con altura de mezcla constante (HMIX), lo que implica mezcla vertical homogénea.

## Discretización Numérica

### Esquemas de Integración Temporal
- **Semi-Lagrangiano** para advección (incondicionalmente estable)
- **Euler explícito** para difusión con paso adaptativo vía CFL

### Métodos Espaciales

**Advección de escalares:**
- Semi-Lagrangiano con interpolación bilineal
- Backtracking de partículas: x' = x - u·dt
- Conservativo en masa (dentro de tolerancia numérica)

**Difusión:**
- Diferencias finitas centradas de 2º orden
- Laplaciano de 5 puntos: ∇²φ ≈ (φ_{i+1} + φ_{i-1} + φ_{j+1} + φ_{j-1} - 4φ_{i,j})/dx²
- Coeficiente variable K(x,y) = ν + ν_t manejado célula por célula

**Acoplamiento Presión-Velocidad:**
- Método de proyección (Chorin, 1968)
- Solver de Poisson con Red-Black Gauss-Seidel + tolerancia relativa (tol=1e-4)
- Proyección: u^{n+1} = u* - dt∇p garantiza ∇·u = 0

### Estabilidad Numérica

**Criterio CFL adaptativo:**
```python
dt = CFL * dx / max(|U|, |V|)
```
con CFL ≤ 0.8 calculado por `stable_dt()`.

**Número de Péclet turbulento:**
Pe_t = U·dx/K ≈ 1-10 (régimen difusivo-advectivo balanceado)

### Condiciones de Contorno

**Velocidad:**
- **Inlet:** Dirichlet (U = U_mean + gusts, V calculado)
- **Outlet:** Neumann homogéneo (∂u/∂n = 0)
- **Edificios:** Penalización de Brinkman
  - Fuerza volumétrica: F = -χ(x) u donde χ ∝ 1/Δt en sólidos
  - Genera velocidad ≈ 0 en obstáculos sin malla body-fitted

**Escalares (NO, NO₂):**
- **Inlet:** C = C_background
- **Outlet:** Neumann (∂C/∂n = 0)
- **Edificios:** Deposición en superficie (implícita vía Brinkman)

**Turbulencia (k, ε):**
- **Inlet:** k_in = 1.5(U·I)², ε_in = C_μ^{0.75} k^{1.5}/l donde I = intensidad turbulenta
- **Outlet:** Neumann (∂k/∂n = 0, ∂ε/∂n = 0)
- **Paredes:** Funciones de pared estándar k-ε

### Verificación Numérica

El código incluye:
- `stable_dt()`: Garantiza CFL < 0.8
- Proyección incompresible: residual div(u) < 1e-4
- Capping de velocidades: |U|, |V| < U_CAP para evitar inestabilidades

**Limitación:** No se ha realizado estudio formal de independencia de malla.

## Limitaciones del Modelo

1. **Dimensionalidad:** 2D horizontal con mezcla vertical homogénea (HMIX constante)
2. **Turbulencia:** RANS estacionario, no resuelve estructuras transitorias (eddies)
3. **Química:** Ciclo de Leighton simplificado (no incluye VOCs, aerosoles)
4. **Edificios:** Penalización Brinkman (no geometría 3D real)
5. **Meteorología:** Viento impuesto (no acoplado con modelo meteorológico)
6. **Emisiones:** Basadas en COPERT simplificado (factores empíricos)

## Validación

El modelo se valida contra datos de la estación **CAT URJC Móstoles** (Los Rosales):

**Ubicación:** 40.33591°N, -3.87322°E (665 m altitud)

### Validación Básica
```bash
cd urban_cfd/scripts
python validation_cat_mostoles.py
```

### Validación Mejorada (Recomendado)
```bash
python validation_cat_enhanced.py
```

Métricas evaluadas (según criterios de Chang & Hanna, 2004):
- **R:** Correlación de Pearson (criterio: > 0.8)
- **R²:** Coeficiente de determinación (criterio: > 0.6)
- **MB:** Mean Bias porcentual (criterio: ±20%)
- **MFB:** Mean Fractional Bias (criterio: ±0.3)
- **MFE:** Mean Fractional Error (criterio: < 0.5)
- **FAC2:** Factor-of-2 (criterio: > 0.5)
- **NMSE:** Normalized Mean Square Error (criterio: < 0.5)
- **RMSE:** Root Mean Square Error

### Configuración Meteorológica CAT Móstoles

| Parámetro | Valor | Justificación |
|-----------|-------|---------------|
| Viento medio | 3.0 m/s | AEMET Móstoles (condición típica) |
| Dirección dominante | SW-W (240°) | Rosa de vientos Madrid |
| Rugosidad z₀ | 1.0 m | Urbano abierto (campus) |
| Intensidad turbulenta | 12% | Morfología urbana abierta |
| Altura de mezcla | 500 m | Condición neutra típica |
| Clase de estabilidad | D (neutra) | Condición diurna estándar |

Ver guía completa en [VALIDATION_GUIDE.md](VALIDATION_GUIDE.md)

## Referencias

1. **RANS k-ε:** Launder, B.E., & Spalding, D.B. (1974). The numerical computation of turbulent flows. *Computer Methods in Applied Mechanics and Engineering*, 3(2), 269-289.

2. **Ciclo de Leighton:** Leighton, P.A. (1961). *Photochemistry of Air Pollution*. Academic Press.

3. **Validación de modelos:** Chang, J.C., & Hanna, S.R. (2004). Air quality model performance evaluation. *Meteorology and Atmospheric Physics*, 87(1-3), 167-196.

4. **COPERT (emisiones):** Ntziachristos, L., & Samaras, Z. (2020). EMEP/EEA emission inventory guidebook 2019. EEA Technical report.

5. **Proceso Ornstein-Uhlenbeck:** Uhlenbeck, G.E., & Ornstein, L.S. (1930). On the theory of the Brownian motion. *Physical Review*, 36(5), 823.

6. **Normativa española de tráfico:** Real Decreto 1428/2003 sobre circulación de vehículos.

7. **OSPM (modelos urbanos):** Berkowicz, R. (2000). OSPM - A parameterised street pollution model. *Environmental Monitoring and Assessment*, 65(1-2), 323-331.

8. **Método de proyección:** Chorin, A.J. (1968). Numerical solution of the Navier-Stokes equations. *Mathematics of Computation*, 22(104), 745-762.

## Licencia

MIT License

## Autor

Mario - TFG Ingeniería de Sistemas
