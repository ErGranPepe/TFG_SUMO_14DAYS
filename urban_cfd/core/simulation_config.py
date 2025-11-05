"""
Simulation configuration management - centralized and type-safe
"""

from dataclasses import dataclass, field
from typing import Tuple, Optional
import numpy as np


@dataclass
class PhysicsConfig:
    """Physical parameters"""
    nu: float = 0.35
    u_mean: float = 2.3
    dir_deg: float = 225
    vconf: float = 8.0
    no_slip: bool = True
    
    # Turbulence
    rans_on: bool = True
    des_on: bool = True
    c_des: float = 0.65
    c_mu: float = 0.09
    c1_eps: float = 1.44
    c2_eps: float = 1.92
    sig_k: float = 1.0
    sig_eps: float = 1.3
    i_turb: float = 0.15
    l_char: float = 8.0
    k_bg_source: float = 0.08
    tau_k_bg: float = 15.0
    
    # Wind
    gusts_on: bool = True
    gust_rms: float = 2.5
    gust_tau: float = 2.0
    gust_l: float = 20.0
    meander_on: bool = True
    meander_deg: float = 10.0
    meander_t: float = 180.0
    inlet_rms: float = 0.7
    
    # Brinkman
    brinkman_on: bool = True
    bl_thick: float = 12.0
    brink_lambda: float = 2.5
    wall_slip: float = 0.70


@dataclass
class ChemistryConfig:
    """Chemistry and deposition parameters"""
    chem_on: bool = True
    o3_bg: float = 20.0
    j_no2_max: float = 0.007
    k_no_o3: float = 1.4e-3
    vd_no: float = 0.002
    vd_no2: float = 0.0015
    no2_bg: float = 32.0
    bg_as_mass: bool = False


@dataclass
class VehicleConfig:
    """Vehicle and traffic parameters"""
    n_veh: int = 35
    idm_a: float = 1.6
    idm_b: float = 2.0
    idm_t: float = 1.5
    idm_s0: float = 3.0
    turn_penalty: float = 0.6
    a_lat_max: float = 1.8
    
    # Emissions
    ef_scale_nox: float = 500.0
    idle_boost: float = 1.10
    avg_vehicle_len: float = 4.5
    avg_vehicle_width: float = 1.8
    exhaust_vel: float = 12.0
    initial_plume_sigma: float = 0.05
    alpha_jet: float = 0.10
    k_turb_plume: float = 0.5


@dataclass
class DomainConfig:
    """Domain and discretization parameters"""
    center: Tuple[float, float] = (40.3316, -3.8752)
    dist: float = 650.0
    res: float = 2.0
    dt_base: float = 0.5
    dt_min: float = 0.02
    warm_steps: int = 5
    warm_dt: float = 0.2
    
    # Sponge layer
    sponge_pad: int = 22
    sponge_str: float = 0.5
    
    # Stability
    u_cap: float = 15.0
    v_cap: float = 15.0


@dataclass
class SimulationConfig:
    """Complete simulation configuration"""
    
    # Sub-configurations
    physics: PhysicsConfig = field(default_factory=PhysicsConfig)
    chemistry: ChemistryConfig = field(default_factory=ChemistryConfig)
    vehicle: VehicleConfig = field(default_factory=VehicleConfig)
    domain: DomainConfig = field(default_factory=DomainConfig)
    
    # Simulation control
    t_steps: int = 1000
    seed: int = 7
    
    # Output
    map_type: str = 'no2'
    save_mp4: bool = False
    mp4_file: str = 'simulation.mp4'
    dpi: int = 130
    csv_file: Optional[str] = None
    
    # Headless mode
    headless: bool = False
    record_file: Optional[str] = None
    record_every: int = 1
    
    # Auto-calibration
    auto_calib: bool = True
    obs_no2: float = 0.0
    calib_every: float = 60.0
    calib_bounds: Tuple[float, float] = (0.2, 10.0)
    calib_mode: str = 'p95'
    
    @classmethod
    def from_args(cls, args):
        """Create config from argparse arguments"""
        physics = PhysicsConfig(
            nu=args.nu,
            u_mean=args.wind,
            dir_deg=args.dir,
            vconf=args.vconf,
            no_slip=args.no_slip if hasattr(args, 'no_slip') else True
        )
        
        chemistry = ChemistryConfig(
            o3_bg=args.o3,
            j_no2_max=args.jmax,
            k_no_o3=args.knoo3,
            vd_no=args.vd_no,
            vd_no2=args.vd_no2,
            no2_bg=args.no2_bg,
            bg_as_mass=bool(args.bg_as_mass)
        )
        
        vehicle = VehicleConfig(
            n_veh=args.nveh,
            ef_scale_nox=args.ef_scale
        )
        
        domain = DomainConfig(
            center=(args.center_lat, args.center_lon),
            dist=args.dist,
            res=args.res,
            dt_base=args.dt
        )
        
        return cls(
            physics=physics,
            chemistry=chemistry,
            vehicle=vehicle,
            domain=domain,
            t_steps=args.steps,
            seed=args.seed,
            map_type=args.map,
            save_mp4=bool(args.save_mp4),
            mp4_file=args.mp4,
            dpi=args.dpi,
            csv_file=args.csv if args.csv else None,
            headless=getattr(args, 'headless', False),
            record_file=getattr(args, 'record_file', None),
            auto_calib=bool(args.auto_calib),
            obs_no2=args.obs_no2,
            calib_every=args.calib_every,
            calib_mode=args.calib_mode
        )
    
    def to_dict(self):
        """Convert to dictionary for serialization"""
        return {
            'physics': self.physics.__dict__,
            'chemistry': self.chemistry.__dict__,
            'vehicle': self.vehicle.__dict__,
            'domain': self.domain.__dict__,
            't_steps': self.t_steps,
            'seed': self.seed,
            'map_type': self.map_type,
            'headless': self.headless
        }
