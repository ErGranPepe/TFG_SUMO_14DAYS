# Automatic Background Equilibrium

## ¿Qué es el Equilibrio de Fondo?

El **equilibrio de fondo** es la concentración natural de contaminantes que se establece en una zona **sin emisiones vehiculares**, considerando solo:

- ✅ **Química atmosférica** (ciclo de Leighton)
- ✅ **Deposición seca** (remoción natural)
- ✅ **Condiciones meteorológicas**

## ¿Por qué es Importante?

**PROBLEMA**: Usar valores arbitrarios de fondo (ej. 32 µg/m³) no es científicamente correcto.

**SOLUCIÓN**: Calcular el equilibrio natural que se establece sin vehículos.

## Uso del Flag `--auto-equilibrium`

### Activar Cálculo Automático

```bash
# Calcular equilibrio automáticamente
python simulation_modular.py --auto-equilibrium 1 --no2-bg 32.0

# Con tiempo personalizado (por defecto 600s = 10 min)
python simulation_modular.py --auto-equilibrium 1 --no2-bg 32.0 --equilibrium-time 900
```

### Ejemplo de Salida

```
[EQUILIBRIUM] Calculating background equilibrium...
[EQUILIBRIUM] Initial NO2: 32.0 µg/m³
[EQUILIBRIUM] t=  0s: 32.00 µg/m³
[EQUILIBRIUM] t=120s: 31.85 µg/m³
[EQUILIBRIUM] t=240s: 31.69 µg/m³
[EQUILIBRIUM] t=360s: 31.53 µg/m³
[EQUILIBRIUM] Equilibrium reached at t=540s
[EQUILIBRIUM] Final: 31.2 µg/m³ (-2.5%)
[AUTO-EQUILIBRIUM] Using 31.2 µg/m³ as background
```

## Parámetros

| Flag | Tipo | Default | Descripción |
|------|------|---------|-------------|
| `--auto-equilibrium` | int | 0 | 0=manual, 1=automático |
| `--equilibrium-time` | float | 600.0 | Tiempo máximo para equilibrio (s) |
| `--no2-bg` | float | 32.0 | Concentración inicial para cálculo |

## Casos de Uso

### 1. Simulación Científica Rigurosa
```bash
# Usar equilibrio calculado automáticamente
python simulation_modular.py --auto-equilibrium 1 --steps 300 --nveh 20
```

### 2. Comparación Manual vs Automático
```bash
# Manual (valor fijo)
python simulation_modular.py --no2-bg 32.0 --csv manual.csv

# Automático (equilibrio calculado)
python simulation_modular.py --auto-equilibrium 1 --no2-bg 32.0 --csv auto.csv
```

### 3. Validación con Datos Reales
```bash
# Usar equilibrio para validación CAT
python simulation_modular.py --auto-equilibrium 1 --validate-cat 1 --cat-no2 22.0
```

## Resultados Típicos

| Inicial (µg/m³) | Equilibrio (µg/m³) | Cambio (%) | Causa Principal |
|-----------------|-------------------|------------|-----------------|
| 32.0 | 31.2 | -2.5% | Deposición seca |
| 25.0 | 24.1 | -3.6% | Deposición + química |
| 40.0 | 38.8 | -3.0% | Deposición dominante |

## Ventajas Científicas

✅ **Realismo**: Usa equilibrio físico real, no valores arbitrarios
✅ **Reproducibilidad**: Mismo método para diferentes escenarios  
✅ **Validación**: Mejor comparación con datos experimentales
✅ **Transparencia**: Proceso documentado y verificable

## Implementación Técnica

El cálculo usa:
- **Química de Leighton**: NO + O₃ ↔ NO₂ + O₂
- **Deposición seca**: v_d = 0.002 m/s (NO), 0.0015 m/s (NO₂)
- **Condiciones estables**: Sin transporte, sin emisiones
- **Criterio de equilibrio**: Cambio < 0.01 µg/m³ en 60s

## Recomendación

**SIEMPRE usar `--auto-equilibrium 1`** para simulaciones científicas serias.

Solo usar valores manuales para:
- Pruebas rápidas
- Comparaciones específicas
- Casos donde conoces el fondo experimental exacto