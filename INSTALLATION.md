# 🚀 Guía de Instalación - Urban CFD

## 📋 Requisitos del Sistema

### Hardware Mínimo
- **CPU**: Intel i3/AMD Ryzen 3 (2+ cores)
- **RAM**: 4GB mínimo
- **Almacenamiento**: 1GB libre
- **GPU**: No requerida

### Hardware Recomendado (Post-Optimización)
- **CPU**: Intel i5/AMD Ryzen 5+ (4+ cores para paralelización Numba JIT)
- **RAM**: 8GB+ para resoluciones altas (16GB recomendado para 400x400)
- **SSD**: Recomendado para cache OSM y resultados CSV
- **GPU**: Opcional pero beneficioso (CuPy +15% aceleración adicional)

### Software Base
- **Python**: 3.11+ (OBLIGATORIO para Numba)
- **Sistema Operativo**: Windows 10/11, Linux Ubuntu 20.04+, macOS 12+
- **SUMO**: 1.15+ (opcional, para tráfico real)

## 🔧 Instalación Paso a Paso

### 1. Clonar el Repositorio
```bash
git clone https://github.com/tu-usuario/TFG_SUMO_14DAYS.git
cd TFG_SUMO_14DAYS
```

### 2. Crear Entorno Virtual (Recomendado)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar Dependencias
```bash
pip install -r requirements.txt
```

### 4. Verificar Instalación (CRÍTICO: Numba)
```bash
# Verificar Numba (OBLIGATORIO para rendimiento)
python -c "import numba; print(f'Numba {numba.__version__} OK - JIT habilitado')"

# Test rápido simulador (penachos visibles)
python urban_cfd/scripts/simulation.py --duration 10 --nveh 5
# Debe mostrar: Penachos 100% visibles, ~15+ FPS con Numba
```

## 📦 Dependencias Críticas

### Core (Obligatorias)
```
numpy>=1.24.0          # Computación científica
scipy>=1.10.0          # Algoritmos científicos
matplotlib>=3.6.0      # Visualización
geopandas>=0.12.0      # Datos geoespaciales
shapely>=2.0.0         # Geometría computacional
numba>=0.58.0          # Aceleración JIT (CRÍTICO)
```

### SUMO (Opcional)
```
sumolib>=1.15.0        # Librería SUMO
traci>=1.15.0          # Interfaz SUMO
```

### GPU (Opcional)
```
cupy>=12.0.0           # Aceleración CUDA
pyopencl>=2023.1       # Aceleración OpenCL
```

## ⚡ Optimización de Rendimiento

### Numba JIT (OBLIGATORIO)
- **Sin Numba**: ~3 FPS (inutilizable)
- **Con Numba**: 15+ FPS (fluido)

```bash
# Verificar Numba
python -c "import numba; print(f'Numba {numba.__version__} OK')"
```

### GPU (Opcional)
```bash
# Instalar CuPy para NVIDIA
pip install cupy-cuda12x

# Verificar GPU
python -c "import cupy as cp; print(f'GPU: {cp.cuda.Device().name}')"
```

## 🛠️ Instalación SUMO (Opcional)

### Windows
1. Descargar desde [sumo.dlr.de](https://sumo.dlr.de/docs/Downloads.php)
2. Instalar en `C:\Program Files (x86)\Eclipse\Sumo`
3. Añadir a PATH: `C:\Program Files (x86)\Eclipse\Sumo\bin`

### Linux (Ubuntu)
```bash
sudo add-apt-repository ppa:sumo/stable
sudo apt-get update
sudo apt-get install sumo sumo-tools sumo-doc
```

### macOS
```bash
brew install sumo
```

### Verificar SUMO
```bash
sumo --version
python -c "import traci; print('SUMO OK')"
```

## 🔍 Troubleshooting

### Error: "No module named 'numba'"
```bash
pip install numba>=0.58.0
```

### Error: "SUMO not found"
- Instalar SUMO siguiendo la guía anterior
- Verificar que `sumo` está en PATH
- Usar `--use-sumo 0` para deshabilitar SUMO

### Error: "Memory error"
- Reducir resolución: `--resolution 3.0`
- Reducir duración: `--duration 30`
- Cerrar otras aplicaciones

### Rendimiento Lento
- Verificar Numba: `python -c "import numba; numba.config.DISABLE_JIT"`
- Usar menos vehículos: `--nveh 10`
- Reducir resolución: `--resolution 2.5`

### Error: "OSM download failed"
- Verificar conexión a internet
- Usar cache existente en `osm_cache/`
- Reducir área: `--dist 400`

## 📊 Benchmarks de Rendimiento

### Configuración de Prueba
- **CPU**: Intel i7-10700K (8 cores)
- **RAM**: 16GB DDR4
- **Python**: 3.11.5
- **Numba**: 0.58.1

### Resultados (Post-Optimización Numba)
| Resolución | Malla | FPS | RAM | Tiempo 60s | Penachos |
|------------|-------|-----|-----|------------|----------|
| 3.0m | 200×200 | 25 | 1.5GB | 2.4s | 100% visibles |
| 2.0m | 300×300 | 15 | 2.8GB | 4.0s | 100% visibles |
| 1.5m | 400×400 | 12 | 4.2GB | 5.0s | 100% visibles |
| 1.0m | 600×600 | 8 | 8.1GB | 7.5s | 100% visibles |

**Nota**: Sin Numba el rendimiento cae a ~3 FPS (inutilizable)

### Recomendaciones
- **Desarrollo**: 3.0m (rápido)
- **Producción**: 2.0m (equilibrado)
- **Alta calidad**: 1.5m (lento pero detallado)

## 🎯 Configuraciones Típicas

### Simulación Rápida (Desarrollo)
```bash
python urban_cfd/scripts/simulation.py \
  --resolution 3.0 \
  --duration 30 \
  --nveh 10
```

### Simulación Estándar (Presentaciones)
```bash
python urban_cfd/scripts/simulation.py \
  --resolution 2.0 \
  --duration 120 \
  --nveh 20 \
  --save-mp4 1
```

### Simulación de Alta Calidad (Investigación)
```bash
python urban_cfd/scripts/simulation.py \
  --resolution 1.5 \
  --duration 300 \
  --nveh 30 \
  --csv resultados.csv
```

## 📁 Estructura de Archivos Necesarios

```
TFG_SUMO_14DAYS/
├── urban_cfd/scripts/
│   ├── simulation.py              # ✅ PRINCIPAL
│   └── cross_section_analysis.py  # ✅ Análisis opcional
├── data/
│   ├── simulation.sumocfg         # ✅ Config SUMO
│   ├── mostoles.net.xml          # ✅ Red vial
│   └── routes.rou.xml            # ✅ Rutas
├── requirements.txt               # ✅ Dependencias
├── README.md                     # ✅ Documentación
└── LICENSE                       # ✅ Licencia
```

## 🆘 Soporte

### Logs de Debug
```bash
python urban_cfd/scripts/simulation.py --duration 10 > debug.log 2>&1
```

### Información del Sistema
```bash
python -c "
import sys, numpy, numba, matplotlib
print(f'Python: {sys.version}')
print(f'NumPy: {numpy.__version__}')
print(f'Numba: {numba.__version__}')
print(f'Matplotlib: {matplotlib.__version__}')
"
```

### Contacto
- **Issues**: GitHub Issues del repositorio
- **Email**: [tu-email@universidad.edu]
- **Documentación**: Ver README.md

---

## ✅ Instalación Completada

Si llegaste hasta aquí sin errores, ¡felicidades! 🎉

Ejecuta tu primera simulación:
```bash
python urban_cfd/scripts/simulation.py --duration 60
```