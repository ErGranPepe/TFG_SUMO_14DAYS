"""
Urban CFD Core Module
Provides modular components for CFD simulation
"""

# Import only essential components to avoid circular imports
from .simulation_config import (
    SimulationConfig,
    PhysicsConfig,
    ChemistryConfig,
    VehicleConfig,
    DomainConfig
)
from .data_recorder import SimulationRecorder, SimulationPlayer
from .domain_manager import DomainManager
# from .simulation_engine import SimulationEngine  # Commented out to avoid circular import
from .visualization import VisualizationManager, HeadlessRecorder

__all__ = [
    'SimulationConfig',
    'PhysicsConfig',
    'ChemistryConfig',
    'VehicleConfig',
    'DomainConfig',
    'SimulationRecorder',
    'SimulationPlayer',
    'DomainManager',
    # 'SimulationEngine',  # Commented out to avoid circular import
    'VisualizationManager',
    'HeadlessRecorder'
]
