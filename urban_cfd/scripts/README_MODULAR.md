# Modular CFD Urban Simulation

This directory contains the modularized version of the CFD urban simulation, following software engineering best practices for maintainability and extensibility.

## Module Structure

### Core Modules

#### `config.py`
- **Purpose**: Centralized configuration and constants
- **Contents**: All simulation parameters, physical constants, default values
- **Benefits**: Single source of truth for configuration, easy parameter tuning

#### `numerical_methods.py`
- **Purpose**: Numba-optimized numerical algorithms
- **Contents**: Advection, diffusion, pressure solvers, vorticity calculations
- **Benefits**: High-performance computing kernels, reusable numerical methods

#### `turbulence.py`
- **Purpose**: k-epsilon RANS turbulence modeling
- **Contents**: Turbulent transport equations, wall functions, viscosity calculations
- **Benefits**: Specialized turbulence physics, modular turbulence models

#### `fluid_solver.py`
- **Purpose**: Main CFD solver integration
- **Contents**: Fluid step integration, boundary conditions, solver coordination
- **Benefits**: Clean separation of fluid dynamics logic

#### `osm_utils.py`
- **Purpose**: OpenStreetMap data processing
- **Contents**: OSM download, building extraction, road network processing
- **Benefits**: Isolated GIS functionality, reusable for other urban simulations

#### `vehicle.py`
- **Purpose**: Vehicle dynamics and traffic simulation
- **Contents**: IDM car-following model, route generation, vehicle class
- **Benefits**: Modular traffic simulation, extensible vehicle models

#### `emissions.py`
- **Purpose**: Atmospheric chemistry and emissions
- **Contents**: COPERT emission factors, Leighton chemistry, deposition
- **Benefits**: Specialized atmospheric science, easy model updates

#### `utils.py`
- **Purpose**: Utility functions and helpers
- **Contents**: Argument parsing, metrics calculation, helper functions
- **Benefits**: Reusable utilities, clean code organization

### Main Simulation

#### `simulation_modular.py`
- **Purpose**: Main simulation orchestration
- **Contents**: CFDSimulation class, animation loop, visualization
- **Benefits**: Clean main logic, object-oriented design, easy to extend

#### `simulation.py` (Original)
- **Purpose**: Original monolithic simulation (preserved for reference)
- **Status**: Fully functional, contains all original features

## Usage

### Running the Modular Simulation

```bash
# Basic simulation
python simulation_modular.py --steps 180 --nveh 15

# High-quality simulation
python simulation_modular.py --resolution 1.5 --steps 240 --nveh 25 --save-mp4 1

# Validation mode
python simulation_modular.py --validate-cat 1 --cat-no2 22.0
```

### Testing the Modules

```bash
# Test all modules
python test_modular.py
```

## Architecture Benefits

### 1. **Maintainability**
- **Single Responsibility**: Each module has a clear, focused purpose
- **Separation of Concerns**: Physics, numerics, visualization, and I/O are separated
- **Easy Debugging**: Issues can be isolated to specific modules

### 2. **Extensibility**
- **Pluggable Components**: Easy to swap turbulence models, emission factors, etc.
- **New Features**: Add new modules without touching existing code
- **Testing**: Individual modules can be unit tested

### 3. **Reusability**
- **Numerical Methods**: Can be used in other CFD projects
- **OSM Utils**: Reusable for any urban simulation
- **Vehicle Models**: Applicable to other traffic simulations

### 4. **Performance**
- **Numba Optimization**: Numerical kernels remain highly optimized
- **Memory Management**: Better control over memory usage
- **Profiling**: Easy to identify performance bottlenecks

## Migration from Original

The modular version maintains **100% functional compatibility** with the original simulation:

- ✅ Same physics models (k-epsilon RANS, Leighton chemistry)
- ✅ Same numerical methods (Numba-optimized)
- ✅ Same visualization and output formats
- ✅ Same command-line interface
- ✅ Same performance characteristics

## Development Guidelines

### Adding New Features

1. **Identify the appropriate module** for your feature
2. **Create new modules** if the feature doesn't fit existing ones
3. **Update imports** in the main simulation file
4. **Add tests** to verify functionality
5. **Update documentation**

### Modifying Existing Features

1. **Locate the relevant module** containing the feature
2. **Make changes within the module** boundary
3. **Test the specific module** and integration
4. **Verify no breaking changes** to other modules

### Best Practices

- **Keep modules focused**: Each module should have a single, clear purpose
- **Minimize dependencies**: Avoid circular imports and excessive coupling
- **Use type hints**: Improve code readability and IDE support
- **Document interfaces**: Clear docstrings for public functions
- **Test thoroughly**: Unit tests for individual modules, integration tests for the whole system

## File Dependencies

```
simulation_modular.py
├── config.py
├── utils.py
├── osm_utils.py
│   └── config.py
├── vehicle.py
│   └── config.py
├── emissions.py
│   └── config.py
├── numerical_methods.py
├── turbulence.py
│   ├── config.py
│   └── numerical_methods.py (strain_mag)
└── fluid_solver.py
    ├── config.py
    ├── numerical_methods.py
    └── turbulence.py
```

## Performance Comparison

The modular version maintains the same performance as the original:

- **Numba JIT compilation**: All critical loops remain optimized
- **Memory usage**: Similar memory footprint
- **Execution time**: No significant overhead from modularization
- **GPU acceleration**: Preserved CuPy/OpenCL support

## Future Enhancements

The modular structure enables easy implementation of:

- **Alternative turbulence models** (LES, DES)
- **Advanced chemistry** (CB6, SAPRC mechanisms)
- **Multi-pollutant simulation** (PM2.5, O3, etc.)
- **Parallel processing** (MPI, distributed computing)
- **Machine learning integration** (neural network closures)
- **Real-time data assimilation** (sensor networks)

## Conclusion

The modular CFD simulation provides a robust, maintainable, and extensible foundation for urban air quality modeling while preserving all the scientific accuracy and performance of the original implementation.