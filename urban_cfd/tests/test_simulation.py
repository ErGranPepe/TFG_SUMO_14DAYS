import pytest
import numpy as np
from urban_cfd.scripts import simulation

def test_numba_acceleration():
    # Test if Numba JIT functions run without error and produce expected output shape
    try:
        # Example: test a function that computes turbulence viscosity
        nu_t = simulation.compute_turbulent_viscosity(np.array([1.0, 2.0, 3.0]))
        assert nu_t.shape == (3,)
    except Exception as e:
        pytest.fail(f"Numba accelerated function failed: {e}")

def test_scalar_diffusion():
    # Test scalar diffusion solver with simple input
    try:
        scalar_field = np.ones((10, 10))
        diffused = simulation.scalar_diffusion_step(scalar_field, diffusion_coeff=0.1)
        assert diffused.shape == scalar_field.shape
        assert np.all(diffused >= 0)
    except Exception as e:
        pytest.fail(f"Scalar diffusion step failed: {e}")

def test_vehicle_emissions():
    # Test vehicle emission factor calculation
    try:
        emissions = simulation.calculate_vehicle_emissions(speed=50, vehicle_type='car')
        assert emissions >= 0
    except Exception as e:
        pytest.fail(f"Vehicle emissions calculation failed: {e}")

def test_simulation_run():
    # Run a minimal simulation step to check integration
    try:
        args = simulation.parse_args(['--steps', '1', '--nveh', '1'])
        simulation.main(args)
    except Exception as e:
        pytest.fail(f"Simulation run failed: {e}")
