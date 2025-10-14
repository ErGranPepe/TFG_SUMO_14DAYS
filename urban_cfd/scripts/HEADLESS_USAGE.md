# Modo Headless - Simulación sin Visualización

## ¿Qué es el Modo Headless?

El **modo headless** permite ejecutar simulaciones CFD **sin interfaz gráfica**, guardando todos los datos en un archivo binario comprimido para reproducir después tantas veces como quieras.

## Ventajas

✅ **Más rápido** - Sin overhead de visualización
✅ **Servidores remotos** - Funciona sin pantalla
✅ **Reproducible** - Ver la simulación múltiples veces
✅ **Compacto** - Archivos comprimidos eficientes

## Uso Básico

### 1. Ejecutar en Modo Headless

```bash
# Simulación básica headless
python simulation_modular.py --headless 1 --record-file mi_simulacion.dat --steps 100 --nveh 20

# Con equilibrio automático
python simulation_modular.py --headless 1 --auto-equilibrium 1 --record-file equilibrium_sim.dat

# Simulación larga para servidor
python simulation_modular.py --headless 1 --duration 600 --nveh 30 --record-file long_sim.dat
```

### 2. Reproducir Simulación

```bash
# Método 1: Con flag de playback
python simulation_modular.py --playback mi_simulacion.dat

# Método 2: Player dedicado
python player.py mi_simulacion.dat
```

## Parámetros

| Flag | Tipo | Descripción |
|------|------|-------------|
| `--headless 1` | int | Activar modo sin visualización |
| `--record-file` | str | Archivo de salida (.dat) |
| `--playback` | str | Archivo para reproducir |

## Ejemplos Prácticos

### Simulación de Producción
```bash
# Ejecutar en servidor sin pantalla
python simulation_modular.py \
  --headless 1 \
  --auto-equilibrium 1 \
  --record-file production_run.dat \
  --duration 1800 \
  --nveh 50 \
  --resolution 2.0 \
  --csv results.csv
```

### Análisis Comparativo
```bash
# Diferentes escenarios
python simulation_modular.py --headless 1 --nveh 10 --record-file low_traffic.dat
python simulation_modular.py --headless 1 --nveh 30 --record-file high_traffic.dat

# Reproducir para comparar
python player.py low_traffic.dat
python player.py high_traffic.dat
```

### Validación Científica
```bash
# Simulación con datos CAT
python simulation_modular.py \
  --headless 1 \
  --validate-cat 1 \
  --cat-no2 22.0 \
  --record-file validation.dat \
  --csv validation_metrics.csv
```

## Formato de Archivo

Los archivos `.dat` contienen:
- **Metadata**: Dominio, parámetros, configuración
- **Frames**: Campo NO₂, posiciones vehículos, viento
- **Compresión**: gzip para archivos pequeños

## Tamaños Típicos

| Simulación | Frames | Tamaño |
|------------|--------|--------|
| 100 pasos, 200x200 | 100 | ~5 MB |
| 500 pasos, 300x300 | 500 | ~25 MB |
| 1000 pasos, 400x400 | 1000 | ~80 MB |

## Casos de Uso

### 1. Desarrollo y Debug
```bash
# Ejecutar rápido sin visualización
python simulation_modular.py --headless 1 --steps 50 --record-file debug.dat
python player.py debug.dat  # Ver resultado
```

### 2. Cluster Computing
```bash
# En servidor HPC
sbatch --job-name=cfd_sim --wrap="python simulation_modular.py --headless 1 --duration 3600 --record-file hpc_run.dat"
# Descargar archivo y reproducir localmente
```

### 3. Batch Processing
```bash
# Múltiples simulaciones
for nveh in 10 20 30 40; do
  python simulation_modular.py --headless 1 --nveh $nveh --record-file "traffic_${nveh}.dat"
done
```

### 4. Presentaciones
```bash
# Grabar simulación perfecta
python simulation_modular.py --headless 1 --auto-equilibrium 1 --steps 200 --record-file presentation.dat
# Reproducir en presentación
python player.py presentation.dat
```

## Reproducción Avanzada

El player permite:
- **Pausa/Play** - Control manual
- **Salto de frames** - Navegación rápida  
- **Zoom** - Análisis detallado
- **Repetición** - Loop infinito

## Integración con Análisis

```python
# Cargar datos para análisis
from simulation_recorder import SimulationPlayer

player = SimulationPlayer('mi_simulacion.dat')
player.load()

# Acceder a datos
for frame in player.frames:
    no2_field = frame['NO2_field']
    vehicles = frame['vehicle_positions']
    # Análisis personalizado...
```

## Recomendaciones

✅ **Usar siempre** para simulaciones largas (>300 pasos)
✅ **Ideal para servidores** sin interfaz gráfica
✅ **Perfecto para reproducibilidad** científica
✅ **Combinar con CSV** para métricas cuantitativas

❌ **No usar** para pruebas rápidas interactivas
❌ **Archivos grandes** pueden ser lentos de cargar