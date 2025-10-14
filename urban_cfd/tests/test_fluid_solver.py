import pytest
import numpy as np
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import simulation

def test_advect_scalar():
    phi = np.ones((10, 10), dtype=np.float32)
    U = np.zeros((10, 10), dtype=np.float32)
    V = np.zeros((10, 10), dtype=np.float32)
    dt = 0.1
    dx = 1.0
    advected = simulation.advect_scalar(phi, U, V, dt, dx)
    assert advected.shape == phi.shape
    assert np.allclose(advected, phi)

def test_pressure_poisson_rb_tol():
    p = np.zeros((10, 10), dtype=np.float32)
    div = np.zeros((10, 10), dtype=np.float32)
    mask = np.zeros((10, 10), dtype=np.uint8)
    dx = 1.0
    p_new = simulation.pressure_poisson_rb_tol(p, div, mask, dx, iters=10, tol=1e-3)
    assert p_new.shape == p.shape
    assert np.all(np.isfinite(p_new))

def test_project():
    U = np.ones((10, 10), dtype=np.float32)
    V = np.ones((10, 10), dtype=np.float32)
    p = np.zeros((10, 10), dtype=np.float32)
    dx = 1.0
    mask = np.zeros((10, 10), dtype=np.uint8)
    U_new, V_new = simulation.project(U, V, p, dx, mask)
    assert U_new.shape == U.shape
    assert V_new.shape == V.shape
    assert np.all(np.isfinite(U_new))
    assert np.all(np.isfinite(V_new))
