import pytest
import numpy as np
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import simulation

def test_sources_k_eps():
    k = np.full((5,5), 0.1, dtype=np.float32)
    eps = np.full((5,5), 0.01, dtype=np.float32)
    nu_t = np.full((5,5), 0.05, dtype=np.float32)
    S2 = np.full((5,5), 0.02, dtype=np.float32)
    dt = 0.1
    c_mu = 0.09
    c1_eps = 1.44
    c2_eps = 1.92

    k_new, eps_new = simulation.sources_k_eps(k, eps, nu_t, S2, dt, c_mu, c1_eps, c2_eps)

    assert k_new.shape == k.shape
    assert eps_new.shape == eps.shape
    assert np.all(k_new >= 0)
    assert np.all(eps_new >= 0)
    assert np.any(k_new != k)  # Should have changed
    assert np.any(eps_new != eps)
