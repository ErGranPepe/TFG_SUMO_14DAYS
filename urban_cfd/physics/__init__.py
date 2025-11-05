"""
Physics modules for CFD simulation
"""

from .turbulence import (
    compute_nu_t, turbulence_health_check, advect_turb_scalar,
    diffuse_turb_k, diffuse_turb_eps, sources_k_eps
)
from .fluid_solver import fluid_step, apply_bc_one_inlet
from .wind_system import WindSystem, GustSystem, build_inlet_modes, update_inlet_conditions
from .numerical_methods import (
    advect_scalar, strain_mag, diffuse_scalar_var, deposit_gaussian_conservative,
    edt_chamfer
)

__all__ = [
    'compute_nu_t', 'turbulence_health_check', 'advect_turb_scalar',
    'diffuse_turb_k', 'diffuse_turb_eps', 'sources_k_eps',
    'fluid_step', 'apply_bc_one_inlet',
    'WindSystem', 'GustSystem', 'build_inlet_modes', 'update_inlet_conditions',
    'advect_scalar', 'strain_mag', 'diffuse_scalar_var', 'deposit_gaussian_conservative',
    'edt_chamfer'
]
