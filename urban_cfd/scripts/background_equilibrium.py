"""
Background equilibrium simulation to establish baseline pollution levels.
"""

import numpy as np
import matplotlib.pyplot as plt
from config import *
from utils import stable_dt
from numerical_methods import advect_scalar, diffuse_scalar_var
from turbulence import compute_nu_t
from fluid_solver import fluid_step
from emissions import leighton_step
from wind_system import WindSystem, build_inlet_modes, update_inlet_conditions

class BackgroundEquilibrium:
    """Calculate background pollution equilibrium without vehicles"""
    
    def __init__(self, domain_data, flow_data, args):
        self.domain_data = domain_data
        self.flow_data = flow_data
        self.args = args
        self.equilibrium_threshold = 0.001  # µg/m³ change per minute
        self.min_simulation_time = 300.0    # 5 minutes minimum
        self.max_simulation_time = 1800.0   # 30 minutes maximum
        
    def run_equilibrium_simulation(self):
        """Run simulation until pollution reaches equilibrium"""
        
        H, W = self.domain_data['H'], self.domain_data['W']
        RES = self.domain_data['RES']
        obstacles = self.domain_data['obstacles']
        
        # Initialize fields
        U, V = self.flow_data['U'].copy(), self.flow_data['V'].copy()
        k, eps = self.flow_data['k'].copy(), self.flow_data['eps'].copy()
        
        # Chemical fields - start with atmospheric background only
        N_NO = np.zeros((H,W), dtype=np.float32)
        N_NO2 = np.full((H,W), self.args.no2_bg * 60.0 * (RES*RES), dtype=np.float32)  # Convert µg/m³ to µg/m²
        
        # Wind system
        rng = np.random.default_rng(42)  # Fixed seed for reproducibility
        wind_system = WindSystem(2.0, 45.0, rng)  # Gentle wind
        inlet_modes = build_inlet_modes(H, W, RES, rng)
        
        # Simulation state
        t_sim = 0.0
        dt = 0.5
        
        # Monitoring
        pollution_history = []
        time_history = []
        
        print("Running background equilibrium simulation...")
        print("(No vehicles - only atmospheric chemistry and transport)")
        
        while t_sim < self.max_simulation_time:
            
            # Update wind (gentle, stable)
            U0c, V0c, _, _ = wind_system.update(t_sim, dt)
            
            # Turbulence
            nu_t = compute_nu_t(k, eps, C_MU)
            nu_t_max = float(np.nanmax(nu_t))
            
            # Stable timestep
            dt = min(0.5, stable_dt(U,V,RES,nu_t_max,0.5, self.args.jmax, self.args.knoo3, 
                                   self.args.vd_no, self.args.vd_no2, 60.0))
            
            # Inlet conditions
            inlet = update_inlet_conditions(U0c, V0c, RES, H, W, t_sim, inlet_modes)
            
            # Fluid step
            U, V, k, eps, nu_t = fluid_step(U,V,k,eps,dt,RES,DEF_NU, U0c,V0c,obstacles, 
                                          eps_conf=DEF_VCONF, inlet=inlet, side='left')
            
            # Scalar transport (NO VEHICLE EMISSIONS)
            N_NO = advect_scalar(N_NO, U, V, dt, RES)
            N_NO2 = advect_scalar(N_NO2, U, V, dt, RES)
            
            # Turbulent diffusion
            K_turb = (nu_t / 0.7).astype(np.float32)
            K_scalar = (DEF_NU / 0.7 + K_turb).astype(np.float32)
            N_NO = diffuse_scalar_var(N_NO, K_scalar, dt, RES)
            N_NO2 = diffuse_scalar_var(N_NO2, K_scalar, dt, RES)
            
            # Atmospheric chemistry only
            HMIX_FIELD = np.full((H,W), self.args.hmix, dtype=np.float32)
            N_NO, N_NO2 = leighton_step(N_NO, N_NO2, dt, HMIX_FIELD, self.args.o3, t_sim,
                                       self.args.jmax, self.args.knoo3, self.args.vd_no, self.args.vd_no2)
            
            # Monitor pollution levels
            NO2_concentration = np.mean(N_NO2 / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3))
            pollution_history.append(NO2_concentration)
            time_history.append(t_sim)
            
            # Check for equilibrium every minute
            if t_sim > self.min_simulation_time and len(pollution_history) > 60:
                recent_change = abs(pollution_history[-1] - pollution_history[-60])
                if recent_change < self.equilibrium_threshold:
                    print(f"Equilibrium reached at t={t_sim:.0f}s")
                    break
                    
            # Progress report
            if int(t_sim) % 60 == 0:
                print(f"t={t_sim:3.0f}s: NO2={NO2_concentration:.2f} µg/m³")
                
            t_sim += dt
            
        # Calculate final equilibrium
        final_equilibrium = np.mean(pollution_history[-30:])  # Average last 30 values
        equilibrium_std = np.std(pollution_history[-30:])
        
        print(f"\n=== BACKGROUND EQUILIBRIUM RESULTS ===")
        print(f"Simulation time: {t_sim:.0f} seconds")
        print(f"Final equilibrium: {final_equilibrium:.2f} ± {equilibrium_std:.2f} µg/m³")
        print(f"Initial background: {self.args.no2_bg:.2f} µg/m³")
        print(f"Equilibrium factor: {final_equilibrium/self.args.no2_bg:.2f}x")
        
        return final_equilibrium, time_history, pollution_history

def run_background_analysis(args):
    """Run background equilibrium analysis"""
    
    # Import simulation setup
    from simulation_modular import CFDSimulation
    
    # Create simulation instance
    sim = CFDSimulation(args)
    
    # Setup domain and flow
    domain_data = sim.setup_domain()
    flow_data = sim.setup_flow_field(domain_data)
    
    # Run equilibrium simulation
    eq_sim = BackgroundEquilibrium(domain_data, flow_data, args)
    equilibrium_value, times, pollution = eq_sim.run_equilibrium_simulation()
    
    return equilibrium_value, times, pollution

if __name__ == "__main__":
    from utils import parse_args
    
    args = parse_args()
    
    # Override some parameters for background simulation
    args.nveh = 0  # No vehicles
    args.resolution = 5.0  # Coarser grid for faster computation
    
    print("=== BACKGROUND EQUILIBRIUM ANALYSIS ===")
    print("Finding natural pollution baseline without vehicles...")
    
    equilibrium, times, pollution = run_background_analysis(args)
    
    print(f"\n=== RECOMMENDATION ===")
    print(f"Use {equilibrium:.2f} µg/m³ as background pollution for your simulations")
    print(f"Add this to your --no2-bg parameter: --no2-bg {equilibrium:.1f}")