"""
Module for initializing simulation fields.
"""
import numpy as np

def initialize_fields(H, W, u_in, k_in, eps_in):
    """
    Initializes the velocity, pressure, and turbulence fields.
    """
    U = np.full((H, W), u_in, dtype=np.float32)
    V = np.zeros((H, W), dtype=np.float32)
    p = np.zeros((H, W), dtype=np.float32)
    
    # Initialize turbulence fields
    k = np.full((H, W), k_in, dtype=np.float32)
    eps = np.full((H, W), eps_in, dtype=np.float32)
    
    # Set initial V to a small value to avoid division by zero issues
    V += 1e-6
    
    return U, V, p, k, eps