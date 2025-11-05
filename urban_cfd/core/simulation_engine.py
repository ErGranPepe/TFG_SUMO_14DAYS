"""
Simulation Engine - Core CFD simulation with turbulence and chemistry
"""

import numpy as np
from typing import Tuple, Optional, Callable
from pathlib import Path

try:
    from urban_cfd.physics.numerical_methods import (
        advect_scalar, strain_mag, diffuse_scalar_var
    )
    from urban_cfd.physics.turbulence import (
        advect_turb_scalar, diffuse_turb_k, diffuse_turb_eps,
        sources_k_eps, compute_nu_t, turbulence_health_check
    )
    from urban_cfd.physics.fluid_solver import fluid_step, apply_bc_one_inlet
    from urban_cfd.physics.wind_system import WindSystem, build_inlet_modes, update_inlet_conditions
    from urban_cfd.utils.chemistry_utils import (
        ef_nox_copert_like, deposit_gaussian_conservative, leighton_step
    )
    from urban_cfd.traffic.vehicle import Vehicle
except ImportError:
    # Fallback for direct execution
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    try:
        from physics.numerical_methods import advect_scalar, strain_mag, diffuse_scalar_var
        from physics.turbulence import (
            advect_turb_scalar, diffuse_turb_k, diffuse_turb_eps,
            sources_k_eps, compute_nu_t, turbulence_health_check
        )
        from physics.fluid_solver import fluid_step, apply_bc_one_inlet
        from physics.wind_system import WindSystem, build_inlet_modes, update_inlet_conditions
        from utils.chemistry_utils import ef_nox_copert_like, deposit_gaussian_conservative, leighton_step
        from traffic.vehicle import Vehicle
    except ImportError:
        # Last resort fallback
        from urban_cfd.physics.numerical_methods import advect_scalar, strain_mag, diffuse_scalar_var
        from urban_cfd.physics.turbulence import (
            advect_turb_scalar, diffuse_turb_k, diffuse_turb_eps,
            sources_k_eps, compute_nu_t, turbulence_health_check
        )
        from urban_cfd.physics.fluid_solver import fluid_step, apply_bc_one_inlet
        from urban_cfd.physics.wind_system import WindSystem, build_inlet_modes, update_inlet_conditions
        from urban_cfd.utils.chemistry_utils import ef_nox_copert_like, deposit_gaussian_conservative, leighton_step
        from urban_cfd.traffic.vehicle import Vehicle


class SimulationEngine:
    """Main CFD simulation engine with turbulence and chemistry"""
    
    def __init__(self, config, domain_manager):
        self.config = config
        self.domain = domain_manager
        
        # Grid dimensions
        self.H = domain_manager.H
        self.W = domain_manager.W
        self.RES = domain_manager.res
        
        # Physics parameters
        self.NU = config.physics.nu
        self.U_MEAN = config.physics.u_mean
        self.DIR_DEG = config.physics.dir_deg
        
        # State fields
        self.U = None  # Velocity U
        self.V = None  # Velocity V
        self.k = None  # Turbulent kinetic energy
        self.eps = None  # Turbulent dissipation
        self.nu_t = None  # Turbulent viscosity
        
        # Scalar fields
        self.N_NO = None  # NO mass
        self.N_NO2 = None  # NO2 mass
        self.K_scalar = None  # Scalar diffusivity
        
        # Wind system
        self.wind_system = None
        self.inlet_modes = None
        self.U0c = None  # Base wind U component
        self.V0c = None  # Base wind V component
        
        # Simulation time
        self.t_sim = 0.0
        self.frame_num = 0
        
        # Random number generator
        self.rng = np.random.RandomState(config.seed)
        
        # Vehicles
        self.vehicles = []
        
        # Initialize turbulence parameters
        self._init_turbulence_params()
        
    def _init_turbulence_params(self):
        """Initialize turbulence model parameters"""
        self.C_MU = self.config.physics.c_mu
        self.C1_EPS = self.config.physics.c1_eps
        self.C2_EPS = self.config.physics.c2_eps
        self.SIG_K = self.config.physics.sig_k
        self.SIG_EPS = self.config.physics.sig_eps
        self.I_TURB = self.config.physics.i_turb
        self.L_CHAR = self.config.physics.l_char
        
    def initialize_fields(self):
        """Initialize all simulation fields"""
        print("Initializing simulation fields...")
        
        # Initialize wind system
        self.wind_system = WindSystem(self.U_MEAN, self.DIR_DEG, self.rng)
        self.U0c, self.V0c, _, _ = self.wind_system.update(0.0, 0.0)
        
        # Velocity fields
        self.U = np.full((self.H, self.W), self.U0c, dtype=np.float32)
        self.V = np.full((self.H, self.W), self.V0c, dtype=np.float32)
        
        # Turbulence fields (k-epsilon RANS)
        k_init = (self.I_TURB * self.U_MEAN) ** 2
        eps_init = (self.C_MU ** 0.75) * (k_init ** 1.5) / self.L_CHAR
        
        self.k = np.full((self.H, self.W), k_init, dtype=np.float32)
        self.eps = np.full((self.H, self.W), eps_init, dtype=np.float32)
        self.nu_t = compute_nu_t(self.k, self.eps, self.C_MU)
        
        # Scalar fields
        self.N_NO = np.zeros((self.H, self.W), dtype=np.float32)
        self.N_NO2 = np.zeros((self.H, self.W), dtype=np.float32)
        
        # Scalar diffusivity
        nu_eff = (self.NU + self.nu_t).astype(np.float32)
        self.K_scalar = (nu_eff / 0.7).astype(np.float32)  # Schmidt number ~ 0.7
        
        # Build inlet modes for boundary conditions
        self.inlet_modes = build_inlet_modes(self.H, self.W, self.RES, self.rng)
        
        # Create vehicles
        self._create_vehicles()
        
        print(f"Fields initialized: k_mean={np.mean(self.k):.6f}, eps_mean={np.mean(self.eps):.6f}")
        print(f"Vehicles created: {len(self.vehicles)}")
        
        return self
    
    def _create_vehicles(self):
        """Create vehicle fleet for simulation"""
        try:
            from urban_cfd.utils.osm_utils import prepare_network
            from urban_cfd.traffic.vehicle import make_route
        except ImportError:
            import sys
            sys.path.insert(0, str(Path(__file__).parent.parent))
            from utils.osm_utils import prepare_network
            from traffic.vehicle import make_route
        
        n_veh = self.config.vehicle.n_veh
        if n_veh <= 0:
            return
        
        # Prepare network
        G = self.domain.G
        Gnx, edge_speed, edge_class = prepare_network(G)
        nodes_xy = np.array([(n, Gnx.nodes[n]['x'], Gnx.nodes[n]['y']) for n in Gnx.nodes], dtype=object)
        bbox = (self.domain.minx, self.domain.miny, self.domain.maxx, self.domain.maxy)
        
        # Create vehicles
        for rid in range(n_veh):
            P, nodes = make_route(Gnx, nodes_xy, bbox, self.rng)
            if P is None:
                continue
            
            # Speed according to OSM road type
            if nodes and len(nodes) >= 2:
                u, v = nodes[0], nodes[1]
                edge_data = Gnx[u][v][0] if Gnx.has_edge(u, v) else {}
                highway_type = edge_data.get('highway', 'residential')
                
                speed_limits = {
                    'motorway': 120, 'trunk': 90, 'primary': 50,
                    'secondary': 50, 'tertiary': 50, 'residential': 30,
                    'living_street': 20, 'service': 20
                }
                max_speed_kmh = speed_limits.get(highway_type, 30)
                v0_kmh = max_speed_kmh * self.rng.uniform(0.9, 1.1)
            else:
                v0_kmh = 30.0
            
            v0_kmh = max(v0_kmh, 15.0) * 0.8  # Slower for more emissions
            self.vehicles.append(Vehicle(P, nodes, v0_kmh/3.6, rid, self.rng))
        
    def compute_stable_dt(self, dt_base: float) -> float:
        """Compute stable timestep based on CFL and diffusion conditions"""
        Umax = float(np.nanmax(np.abs(self.U)))
        Vmax = float(np.nanmax(np.abs(self.V)))
        
        if not np.isfinite(Umax):
            Umax = 1.0
        if not np.isfinite(Vmax):
            Vmax = 1.0
            
        nu_t_max = float(np.nanmax(self.nu_t))
        
        # CFL condition for advection
        dt_adv = 0.7 * self.RES / max(1e-6, max(Umax, Vmax))
        
        # Stability for diffusion
        dt_dif = 0.24 * self.RES * self.RES / max(1e-9, nu_t_max + self.NU)
        
        # Chemistry timescale
        dt_chem = 0.25 / max(
            1e-9, 
            max(
                self.config.chemistry.j_no2_max,
                self.config.chemistry.k_no_o3 * self.config.chemistry.o3_bg,
                self.config.chemistry.vd_no / np.nanmin(self.domain.hmix_field),
                self.config.chemistry.vd_no2 / np.nanmin(self.domain.hmix_field)
            )
        )
        
        dt = min(dt_base, dt_adv, dt_dif, dt_chem)
        return max(self.config.domain.dt_min, float(dt))
        
    def step(self, dt: float, vehicles: list = None) -> dict:
        """Advance simulation by one timestep"""
        
        # Update wind conditions
        self.U0c, self.V0c, wind_dir, wind_speed = self.wind_system.update(self.t_sim, dt)
        
        # Build inlet boundary conditions
        inlet = update_inlet_conditions(self.U0c, self.V0c, self.RES, self.H, self.W, 
                           self.t_sim, self.inlet_modes)
        
        # Perform fluid step (advection, diffusion, pressure projection, turbulence)
        import urban_cfd.physics.fluid_solver as fs
        fs.CHI_WALL = None
        fs.NX_WALL = None
        fs.NY_WALL = None
        fs.SPONGE = self.domain.create_sponge_layer(
            pad=self.config.domain.sponge_pad,
            strength=self.config.domain.sponge_str
        )
        fs.Dwall = self.domain.Dwall
        fs.FX = np.zeros_like(self.U)
        fs.FY = np.zeros_like(self.V)
        fs.HEIGHT_RASTER = self.domain.height_raster
        
        U_new, V_new, k_new, eps_new, nu_t_new = fluid_step(
            self.U, self.V, self.k, self.eps,
            dt, self.RES, self.NU,
            self.U0c, self.V0c,
            self.domain.obstacles,
            eps_conf=self.config.physics.vconf,
            inlet=inlet,
            side='left',
            c_mu=self.C_MU,
            sig_k=self.SIG_K,
            sig_eps=self.SIG_EPS,
            c1_eps=self.C1_EPS,
            c2_eps=self.C2_EPS
        )
        
        # Update fields
        self.U[:] = U_new
        self.V[:] = V_new
        self.k[:] = k_new
        self.eps[:] = eps_new
        self.nu_t[:] = nu_t_new
        
        # Update scalar diffusivity
        nu_eff = (self.NU + self.nu_t).astype(np.float32)
        self.K_scalar[:] = (nu_eff / 0.7).astype(np.float32)
        
        # Modulate with building heights
        if self.domain.height_raster is not None:
            self.K_scalar *= np.clip(self.domain.height_raster / 12.0, 0.8, 1.6)
        np.clip(self.K_scalar, 1e-4, 10.0, out=self.K_scalar)
        
        # Advect and diffuse scalars
        self._step_scalars(dt, vehicles)
        
        # Update vehicles and add emissions
        if not vehicles:
            vehicles = self.vehicles
        self._update_vehicles(vehicles, dt)
        
        # Update simulation time
        self.t_sim += dt
        self.frame_num += 1
        
        # Return diagnostics
        return self._get_diagnostics()
        
    def _step_scalars(self, dt: float, vehicles: list = None):
        """Advance scalar fields (NO, NO2) with chemistry"""
        
        # Advect scalars
        self.N_NO = advect_scalar(self.N_NO, self.U, self.V, dt, self.RES)
        self.N_NO2 = advect_scalar(self.N_NO2, self.U, self.V, dt, self.RES)
        
        # Diffuse with turbulent diffusivity
        K_turb = (self.nu_t / 0.7).astype(np.float32)
        K_total = self.K_scalar + K_turb
        
        self.N_NO = diffuse_scalar_var(self.N_NO, K_total, dt, self.RES)
        self.N_NO2 = diffuse_scalar_var(self.N_NO2, K_total, dt, self.RES)
        
        # Chemistry (Leighton cycle)
        if self.config.chemistry.chem_on:
            self.N_NO, self.N_NO2 = leighton_step(
                self.N_NO, self.N_NO2,
                dt,
                self.domain.hmix_field,
                self.config.chemistry.o3_bg,
                self.t_sim,
                self.config.chemistry.j_no2_max,
                self.config.chemistry.k_no_o3,
                self.config.chemistry.vd_no,
                self.config.chemistry.vd_no2
            )
            
        # Apply boundary conditions (open boundaries)
        self._apply_open_boundaries()
        
        # Zero out scalars in obstacles
        self.N_NO[self.domain.obstacles == 1] = 0.0
        self.N_NO2[self.domain.obstacles == 1] = 0.0
    
    def _update_vehicles(self, vehicles: list, dt: float):
        """Update vehicle positions and add emissions"""
        if not vehicles:
            return
        
        ef_scale = self.config.vehicle.ef_scale_nox
        IDLE_BOOST = self.config.vehicle.idle_boost
        
        for v in vehicles:
            # Advance vehicle
            v.advance(dt)
            
            xw, yw = v.pos_world()
            if not self.domain.is_in_bounds(xw, yw):
                continue
            
            yc, xc = self.domain.world_to_cell(xw, yw)
            if not (0 <= int(yc) < self.H and 0 <= int(xc) < self.W):
                continue
            
            # Compute emissions
            vkmh = v.v * 3.6
            q_nox = ef_scale * ef_nox_copert_like(vkmh) * dt
            
            if v.v < 0.3:
                q_nox *= IDLE_BOOST
            
            # Plume size based on velocity
            sigma = max(2.0, v.v * 0.5)
            
            # Deposit 80% NO, 20% NO2 (realistic)
            deposit_gaussian_conservative(
                self.N_NO, yc, xc, q_nox * 0.8, sigma, self.RES, self.domain.obstacles
            )
            deposit_gaussian_conservative(
                self.N_NO2, yc, xc, q_nox * 0.2, sigma, self.RES, self.domain.obstacles
            )
        
    def _apply_open_boundaries(self):
        """Apply open boundary conditions to scalar fields"""
        # Left boundary
        left_out = self.U[:, 0] > 0
        self.N_NO[left_out, 0] = self.N_NO[left_out, 1]
        self.N_NO2[left_out, 0] = self.N_NO2[left_out, 1]
        self.N_NO[~left_out, 0] = 0.0
        self.N_NO2[~left_out, 0] = 0.0
        
        # Right boundary
        right_out = self.U[:, -1] < 0
        self.N_NO[right_out, -1] = self.N_NO[right_out, -2]
        self.N_NO2[right_out, -1] = self.N_NO2[right_out, -2]
        self.N_NO[~right_out, -1] = 0.0
        self.N_NO2[~right_out, -1] = 0.0
        
        # Top boundary
        top_out = self.V[0, :] > 0
        self.N_NO[0, top_out] = self.N_NO[1, top_out]
        self.N_NO2[0, top_out] = self.N_NO2[1, top_out]
        self.N_NO[0, ~top_out] = 0.0
        self.N_NO2[0, ~top_out] = 0.0
        
        # Bottom boundary
        bot_out = self.V[-1, :] < 0
        self.N_NO[-1, bot_out] = self.N_NO[-2, bot_out]
        self.N_NO2[-1, bot_out] = self.N_NO2[-2, bot_out]
        self.N_NO[-1, ~bot_out] = 0.0
        self.N_NO2[-1, ~bot_out] = 0.0
        
    def add_vehicle_emissions(self, vehicles: list, dt: float, ef_scale: float):
        """Add emissions from vehicles"""
        if not vehicles:
            return
            
        IDLE_BOOST = self.config.vehicle.idle_boost
        
        for v in vehicles:
            xw, yw = v.pos_world()
            
            if not self.domain.is_in_bounds(xw, yw):
                continue
                
            yc, xc = self.domain.world_to_cell(xw, yw)
            
            if not (0 <= int(yc) < self.H and 0 <= int(xc) < self.W):
                continue
                
            # Compute emissions
            vkmh = v.v * 3.6
            q_nox = ef_scale * ef_nox_copert_like(vkmh) * dt
            
            if v.v < 0.3:
                q_nox *= IDLE_BOOST
                
            # Plume size based on velocity
            sigma = max(2.0, v.v * 0.5)
            
            # Deposit 80% NO, 20% NO2 (realistic)
            deposit_gaussian_conservative(
                self.N_NO, yc, xc, q_nox * 0.8, sigma, self.RES, self.domain.obstacles
            )
            deposit_gaussian_conservative(
                self.N_NO2, yc, xc, q_nox * 0.2, sigma, self.RES, self.domain.obstacles
            )
            
    def get_concentration_fields(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Convert mass to concentration (µg/m³)"""
        cell_volume = self.RES * self.RES * self.domain.hmix_field
        
        NO2_conc = self.N_NO2 / np.maximum(cell_volume, 1e-3)
        NO_conc = self.N_NO / np.maximum(cell_volume, 1e-3)
        NOx_conc = NO2_conc + NO_conc
        
        return NO2_conc, NO_conc, NOx_conc
        
    def _get_diagnostics(self) -> dict:
        """Get current simulation diagnostics"""
        mask_fluid = self.domain.obstacles == 0
        
        NO2_conc, NO_conc, NOx_conc = self.get_concentration_fields()
        
        return {
            't_sim': self.t_sim,
            'frame': self.frame_num,
            'u_max': float(np.max(np.abs(self.U))),
            'v_max': float(np.max(np.abs(self.V))),
            'k_mean': float(np.mean(self.k[mask_fluid])),
            'k_max': float(np.max(self.k[mask_fluid])),
            'eps_mean': float(np.mean(self.eps[mask_fluid])),
            'nu_t_max': float(np.max(self.nu_t[mask_fluid])),
            'NO2_max': float(np.max(NO2_conc)),
            'NO2_mean': float(np.mean(NO2_conc[mask_fluid])),
            'NOx_max': float(np.max(NOx_conc)),
            'wind_speed': np.mean(np.sqrt(self.U**2 + self.V**2)),
            'wind_dir': np.degrees(np.arctan2(np.mean(self.V), np.mean(self.U)))
        }
        
    def health_check(self) -> bool:
        """Perform turbulence health check and rescue if needed"""
        k_target = (self.I_TURB * self.U_MEAN) ** 2 * 0.8
        eps_target = ((self.C_MU ** 0.75) * (k_target ** 1.5) / self.L_CHAR) * 0.8
        
        was_rescued = turbulence_health_check(
            self.k, self.eps, self.domain.obstacles, 
            self.t_sim, k_target, eps_target
        )
        
        if was_rescued:
            self.nu_t = compute_nu_t(self.k, self.eps, self.C_MU)
            
        return was_rescued
        
    def __repr__(self):
        return f"SimulationEngine(t={self.t_sim:.1f}s, frame={self.frame_num})"
