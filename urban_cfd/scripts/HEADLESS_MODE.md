# Modo Headless - Simulación sin GUI

## ¿Qué es el modo headless?

El modo headless permite ejecutar simulaciones CFD **sin interfaz gráfica**, ideal para:
- Servidores sin display (SSH, clusters)
- Simulaciones batch automatizadas
- Procesamiento en background
- Generación de datos para análisis posterior

## Uso Básico

```bash
python simulation_modular.py --headless 1 --steps 180 --nveh 20
```

## Opciones Principales

### Activar Headless
```bash
--headless 1              # Ejecutar sin GUI
```

### Grabación de Datos
```bash
--record-file output.dat  # Archivo de salida
--record-interval 5       # Grabar cada 5 frames (ahorra espacio)
```

### Reproducción Posterior
```bash
--playback output.dat     # Reproducir simulación grabada con GUI
```

## Ejemplos Completos

### 1. Simulación Rápida (30 segundos)
```bash
python simulation_modular.py \
  --headless 1 \
  --duration 30 \
  --nveh 10 \
  --record-file quick_test.dat \
  --record-interval 10
```

### 2. Simulación Larga (1 hora)
```bash
python simulation_modular.py \
  --headless 1 \
  --duration 3600 \
  --nveh 50 \
  --record-file long_run.dat \
  --record-interval 50 \
  --show-monitor 0
```

### 3. Simulación Móstoles Headless
```bash
python simulation_modular.py \
  --headless 1 \
  --center-lat 40.3333 \
  --center-lon -3.8667 \
  --dist 300 \
  --duration 600 \
  --nveh 30 \
  --record-file mostoles_headless.dat
```

### 4. Reproducir Simulación Grabada
```bash
python simulation_modular.py --playback mostoles_headless.dat
```

## Ventajas del Modo Headless

✅ **Sin dependencias gráficas** - No requiere X11, TkAgg, ni display  
✅ **Más rápido** - Sin overhead de renderizado  
✅ **Automatizable** - Ideal para scripts y cron jobs  
✅ **Reproducible** - Graba datos para análisis posterior  
✅ **Escalable** - Múltiples simulaciones en paralelo  

## Monitorización en Headless

El modo headless imprime progreso cada 50 frames:

```
[  50/180] t= 125.3s | NO2_max= 45.2 ug/m3 | veh= 18
[ 100/180] t= 251.7s | NO2_max= 52.8 ug/m3 | veh= 20
[ 150/180] t= 378.1s | NO2_max= 48.3 ug/m3 | veh= 19
```

## Formato de Grabación

El archivo `.dat` contiene:
- Metadatos de la simulación (dominio, parámetros)
- Campos de velocidad (U, V)
- Campos de turbulencia (k, ε)
- Concentraciones (NO, NO₂)
- Posiciones de vehículos
- Timestamps

## Limitaciones

⚠️ **No hay visualización en tiempo real** - Solo progreso textual  
⚠️ **Archivos grandes** - Reducir con `--record-interval`  
⚠️ **Sin interacción** - No se puede pausar/modificar durante ejecución  

## Troubleshooting

### Error: "No module named 'tkinter'"
✅ **Solución:** Usar `--headless 1` (no requiere tkinter)

### Error: "DISPLAY not set"
✅ **Solución:** Usar `--headless 1` (no requiere display)

### Archivo .dat muy grande
✅ **Solución:** Aumentar `--record-interval` (ej: 10, 20, 50)

### Simulación muy lenta
✅ **Solución:** Desactivar monitor con `--show-monitor 0`

## Integración con Scripts

### Bash Script
```bash
#!/bin/bash
for i in {1..10}; do
  python simulation_modular.py \
    --headless 1 \
    --duration 300 \
    --seed $i \
    --record-file "run_$i.dat"
done
```

### Python Script
```python
import subprocess

for seed in range(10):
    subprocess.run([
        "python", "simulation_modular.py",
        "--headless", "1",
        "--duration", "300",
        "--seed", str(seed),
        "--record-file", f"run_{seed}.dat"
    ])
```

## Verificación

Para verificar que el modo headless funciona:

```bash
python test_headless.py
```

Este script ejecuta una simulación corta y verifica que todo funcione correctamente.

---

**Autor:** Mario - TFG Ingeniería de Sistemas  
**Fecha:** Octubre 2025
