"""
CFD urbano NO/NO2 a resolución de calle - Versión Modularizada
- RANS k-epsilon with scalar diffusion K(x,y)
- Viento con inlet único dominante, meandro y ráfagas OU
- Brinkman + slip parcial en fachadas
- Tráfico interno con IDM y emisiones tipo COPERT
- Química mínima (ciclo de Leighton) + deposición seca
- Altura de mezcla espacial (DEM opcional) y conversión a µg/m³
"""

import warnings
warnings.filterwarnings("ignore", category=UserWarning)

import time, os, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.colors import PowerNorm
import matplotlib.animation as animation
from math import cos, sin, radians, pi, sqrt

# Import modular components
import sys
sys.path.insert(0, '..')
try:
    from urban_cfd.core.config import *
except ImportError:
    # Fallback for direct execution
    import os
    # Add the project root directory (TFG_SUMO_14DAYS) to the Python path
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, project_root)
    from urban_cfd.core.config import *
from urban_cfd.core.utils import parse_args, stable_dt, make_sponge
from urban_cfd.utils.osm_utils import build_osm, prepare_network
from urban_cfd.traffic.vehicle import Vehicle, make_route
from urban_cfd.traffic.emissions import ef_nox_copert_like, leighton_step
from urban_cfd.utils.chemistry_utils import deposit_multi_puff_jet
from urban_cfd.traffic.traffic_control import build_real_signals, apply_real_traffic_rules, signal_is_green, node_controls_and_target, current_edge_info
from urban_cfd.utils.validation import validate_cat, metrics as val_metrics, auto_calibrate_lambda
from urban_cfd.physics.numerical_methods import advect_scalar, diffuse_scalar_var, deposit_gaussian_conservative, edt_chamfer
from urban_cfd.physics.turbulence import compute_nu_t, turbulence_health_check
from urban_cfd.physics.fluid_solver import fluid_step
from urban_cfd.physics.wind_system import WindSystem, GustSystem, build_inlet_modes, update_inlet_conditions
from urban_cfd.utils.equilibrium_calculator import calculate_equilibrium_background
from urban_cfd.core.simulation_recorder import SimulationRecorder, SimulationPlayer
from urban_cfd.utils.convergence_monitor import ConvergenceMonitor
from urban_cfd.utils.monitor_dashboard import SimulationMonitor

# Módulos de análisis opcionales
try:
    import cross_section_analysis
except ImportError:
    cross_section_analysis = None

try:
    import health_impact
except ImportError:
    health_impact = None

# GPU ACCELERATION
GPU_AVAILABLE = False
cp = np  # Default to numpy

try:
    # Attempt to import and initialize CuPy
    import cupy as cp
    test_array = cp.array([1, 2, 3])
    test_result = cp.sum(test_array)
    GPU_AVAILABLE = True
    print("[GPU] ACCELERATION: ENABLED (CuPy)")
except (ImportError, RuntimeError, FileNotFoundError) as e:
    # Catch common errors if GPU setup fails (missing libraries, CUDA not found)
    GPU_AVAILABLE = False
    cp = np
    print("[GPU] ACCELERATION: DISABLED - CuPy/CUDA not available or failed to initialize.")
    print(f"       Reason: {type(e).__name__}. Falling back to CPU.")

class CFDSimulation:
    """Main CFD simulation class"""
    
    def __init__(self, args):
        self.args = args
        self.setup_parameters()
        self.setup_gpu_info()
        
    def setup_parameters(self):
        """Initialize simulation parameters"""
        # Apply resolution and vehicle reduction
        global DEF_RES, DEF_N_VEH
        DEF_RES = DEF_RES / self.args.reduce_res if self.args.reduce_res > 0 else DEF_RES
        DEF_N_VEH = int(DEF_N_VEH * self.args.reduce_veh) if self.args.reduce_veh > 0 else DEF_N_VEH
        
        # Path sanitization
        if self.args.sumo_net:
            self.args.sumo_net = str(Path(self.args.sumo_net).resolve())
        if self.args.sumo_cfg:
            self.args.sumo_cfg = str(Path(self.args.sumo_cfg).resolve())
        if self.args.snap_dir:
            self.args.snap_dir = str(Path(self.args.snap_dir).resolve())
            
        np.random.seed(self.args.seed)
        self.rng = np.random.default_rng(self.args.seed)
        
    def setup_gpu_info(self):
        """Display GPU information"""
        if GPU_AVAILABLE:
            try:
                if cp != np:
                    gpu_name = cp.cuda.Device().name
                    gpu_mem = cp.cuda.Device().mem_info[1]//1024//1024
                    print(f"[GPU] Device: {gpu_name} ({gpu_mem} MB)")
                else:
                    print("[GPU] OpenCL device detected")
            except:
                print("[GPU] Available but limited functionality")
                
    def setup_domain(self):
        """Setup computational domain and OSM data"""
        # Auto-equilibrium calculation
        if self.args.auto_equilibrium:
            equilibrium_bg = calculate_equilibrium_background(
                self.args.no2_bg, self.args.equilibrium_time, verbose=True)
            print(f"[AUTO-EQUILIBRIUM] Using {equilibrium_bg:.1f} µg/m³ as background")
            self.args.no2_bg = equilibrium_bg
        
        CENTER = (self.args.center_lat, self.args.center_lon)
        DIST = float(self.args.dist)
        RES = float(self.args.resolution) if self.args.resolution != DEF_RES else float(self.args.res)
        
        if self.args.duration > 0:
            T_STEPS = int(self.args.duration / DEF_DT_BASE)
        else:
            T_STEPS = int(self.args.steps)
            
        # OSM and grid
        G, nodes_gdf, edges_gdf, bbox, obstacles, buildings_geom, height_raster = build_osm(
            CENTER[0], CENTER[1], DIST, RES)
        minx, miny, maxx, maxy = bbox
        H, W = obstacles.shape
        extent = (minx, maxx, miny, maxy)
        
        return {
            'CENTER': CENTER, 'DIST': DIST, 'RES': RES, 'T_STEPS': T_STEPS,
            'G': G, 'nodes_gdf': nodes_gdf, 'edges_gdf': edges_gdf,
            'bbox': bbox, 'obstacles': obstacles, 'buildings_geom': buildings_geom,
            'height_raster': height_raster, 'extent': extent, 'H': H, 'W': W
        }
        
    def setup_flow_field(self, domain_data):
        """Initialize flow field and turbulence"""
        H, W = domain_data['H'], domain_data['W']
        obstacles = domain_data['obstacles']
        
        # Wind configuration from arguments
        U_MEAN = self.args.wind_speed
        DIR_DEG = self.args.wind_dir
        print(f"Wind conditions: {U_MEAN:.1f} m/s @ {DIR_DEG}°")
        
        # Initial flow
        theta = radians(DIR_DEG)
        U0c, V0c = U_MEAN*cos(theta), U_MEAN*sin(theta)
        
        # Ensure minimum velocity for turbulence
        if abs(U0c) < 0.5:
            U0c = 0.5 * (1 if U0c >= 0 else -1)
        if abs(V0c) < 0.1:
            V0c = 0.1 * (1 if V0c >= 0 else -1)
            
        inlet_side = 'left' if abs(U0c) >= abs(V0c) and U0c > 0 else \
                    'right' if abs(U0c) >= abs(V0c) and U0c < 0 else \
                    'top' if V0c > 0 else 'bottom'
                    
        U = np.full((H,W), U0c, dtype=np.float32)
        V = np.full((H,W), V0c, dtype=np.float32)
        
        # Add spatial variation
        U_var = np.random.normal(0, abs(U0c) * 0.05, (H, W)).astype(np.float32)
        V_var = np.random.normal(0, abs(V0c) * 0.05, (H, W)).astype(np.float32)
        U += U_var
        V += V_var
        
        if DEF_NO_SLIP:
            U[obstacles==1]=0.0; V[obstacles==1]=0.0
            
        # Aggressive k-eps initialization for clear visualization
        U_ref = max(U_MEAN, 2.0)
        # Intensidad turbulenta inicial (fracción de velocidad media)
        # Valores típicos urbanos: 5-15% (Pope, 2000)
        # Usamos 10% como compromiso entre estabilidad y realismo físico
        I_turb_init = 0.10  # 10% intensidad turbulenta (físicamente realista)
        L_char_init = 15.0
        
        k_init = (3.0/2.0) * (I_turb_init * U_ref)**2
        eps_init = (C_MU**0.75) * (k_init**1.5) / L_char_init
        
        k_init = max(k_init, 0.25)
        eps_init = max(eps_init, 5e-4)
        
        k = np.random.uniform(k_init*0.8, k_init*1.2, (H,W)).astype(np.float32)
        eps = np.random.uniform(eps_init*0.8, eps_init*1.2, (H,W)).astype(np.float32)
        
        np.clip(k, 0.05, 5.0, out=k)
        np.clip(eps, 1e-5, 0.5, out=eps)
        
        return {
            'U': U, 'V': V, 'k': k, 'eps': eps,
            'U0c': U0c, 'V0c': V0c, 'inlet_side': inlet_side,
            'k_init': k_init, 'eps_init': eps_init
        }
        
    def setup_boundary_conditions(self, domain_data):
        """Setup wall functions, gusts, and sponge layers"""
        H, W = domain_data['H'], domain_data['W']
        obstacles = domain_data['obstacles']
        RES = domain_data['RES']
        
        # Import global variables from fluid_solver
        from urban_cfd.physics.fluid_solver import CHI_WALL, NX_WALL, NY_WALL, FX, FY, SPONGE, HEIGHT_RASTER, Dwall
        import urban_cfd.physics.fluid_solver as fluid_solver
        
        if BRINKMAN_ON:
            Dwall = edt_chamfer(obstacles.astype(np.uint8), RES)
            CHI_WALL = np.exp(-np.clip(Dwall,0,BL_THICK)/max(BL_THICK,1e-6)).astype(np.float32)
            gy, gx = np.gradient(Dwall.astype(np.float32))
            norm = np.hypot(gx, gy) + 1e-6
            NX_WALL = gx / norm; NY_WALL = gy / norm
            
            # Set global variables in fluid_solver module
            fluid_solver.CHI_WALL = CHI_WALL
            fluid_solver.NX_WALL = NX_WALL
            fluid_solver.NY_WALL = NY_WALL
            fluid_solver.Dwall = Dwall
            
        FX = np.zeros((H,W), dtype=np.float32)
        FY = np.zeros((H,W), dtype=np.float32)
        SPONGE = make_sponge(H,W, pad=SPONGE_PAD)
        
        # Set global variables in fluid_solver module
        fluid_solver.FX = FX
        fluid_solver.FY = FY
        fluid_solver.SPONGE = SPONGE
        
        return {'Dwall': Dwall}
        
    def run_simulation(self):
        """Main simulation loop"""
        args = self.args
        
        # Playback mode
        if args.playback:
            player = SimulationPlayer(args.playback)
            player.play()
            return
        
        # Setup domain
        domain_data = self.setup_domain()
        
        # Setup flow field
        flow_data = self.setup_flow_field(domain_data)
        
        # Setup boundary conditions
        bc_data = self.setup_boundary_conditions(domain_data)
        
        # Setup chemical fields
        H, W = domain_data['H'], domain_data['W']
        N_NO = np.zeros((H,W), dtype=np.float32)
        N_NO2 = np.zeros((H,W), dtype=np.float32)
        
        # Setup vehicles
        vehicles = self.setup_vehicles(domain_data)
        
        # Headless mode
        if args.headless:
            recorder = SimulationRecorder(args.record_file)
            recorder.set_metadata(domain_data, args)
            self.run_headless(domain_data, flow_data, bc_data, N_NO, N_NO2, vehicles, recorder)
        else:
            # Setup visualization
            fig, ax, im, cbar, veh_plot, hud, quiv = self.setup_visualization(domain_data)
            # Run animation
            self.run_animation(fig, domain_data, flow_data, bc_data, N_NO, N_NO2, vehicles, 
                              im, cbar, veh_plot, hud, quiv)
        
    def run_headless(self, domain_data, flow_data, bc_data, N_NO, N_NO2, vehicles, recorder):
        """Run simulation in headless mode (no GUI)"""
        H, W = domain_data['H'], domain_data['W']
        RES = domain_data['RES']
        obstacles = domain_data['obstacles']
        U, V, k, eps = flow_data['U'], flow_data['V'], flow_data['k'], flow_data['eps']
        U0c, V0c = flow_data['U0c'], flow_data['V0c']
        inlet_side = flow_data['inlet_side']
        k_init, eps_init = flow_data['k_init'], flow_data['eps_init']
        T_STEPS = domain_data['T_STEPS']
        
        t_sim = 0.0
        EF_SCALE_NOX = float(self.args.ef_scale)
        
        wind_system = WindSystem(flow_data['U0c'], self.args.wind_dir, self.rng)
        inlet_modes = build_inlet_modes(H, W, RES, self.rng)
        gust_system = GustSystem(H, W, gust_rms=GUST_RMS, gust_tau=GUST_TAU, gust_l=GUST_L)
        
        print(f"\n[HEADLESS] Starting simulation: {W}x{H} @ {RES:.1f}m | {len(vehicles)} vehicles | {T_STEPS} steps")
        
        for frame in range(T_STEPS):
            # Turbulence health check
            if frame % 15 == 0 and frame > 5:
                turbulence_health_check(k, eps, obstacles, t_sim, k_target=k_init*0.8, eps_target=eps_init*0.8)
            
            # Compute timestep
            nu_t = compute_nu_t(k, eps, C_MU)
            nu_t_max = float(np.nanmax(nu_t))
            dt = stable_dt(U,V,RES,nu_t_max,DEF_DT_BASE, self.args.jmax, self.args.knoo3, 
                          self.args.vd_no, self.args.vd_no2, 60.0)
            
            if frame < DEF_WARM_STEPS:
                dt = DEF_WARM_DT
            
            # Update wind
            U0c_new, V0c_new, wind_dir, wind_speed = wind_system.update(t_sim, dt)
            inlet = update_inlet_conditions(U0c_new, V0c_new, RES, H, W, t_sim, inlet_modes)
            
            # Gusts
            FX, FY = gust_system.update(dt, RES)
            U += dt * FX
            V += dt * FY

            # Fluid step
            U, V, k, eps, nu_t = fluid_step(U,V,k,eps,dt,RES,DEF_NU, U0c_new,V0c_new,obstacles,
                                          eps_conf=DEF_VCONF, inlet=inlet, side=inlet_side)

            # Compute and check residuals (divergence of velocity field)
            dU_dx = np.gradient(U, RES, axis=1)
            dV_dy = np.gradient(V, RES, axis=0)
            div = dU_dx + dV_dy
            residual = np.max(np.abs(div))

            # Initialize convergence monitor for headless mode
            if frame == 0:
                convergence_monitor = ConvergenceMonitor()
                p = np.zeros((H, W), dtype=np.float32)

            # Use ConvergenceMonitor for detailed residual analysis
            residuals = convergence_monitor.calculate_residuals(U, V, p, div, dt)
            conv_status, conv_msg = convergence_monitor.check_convergence()

            # Scalar transport
            N_NO = advect_scalar(N_NO, U, V, dt, RES)
            N_NO2 = advect_scalar(N_NO2, U, V, dt, RES)

            # Turbulent diffusion
            K_turb = (nu_t / 0.7).astype(np.float32)
            K_scalar = (DEF_NU / 0.7 + K_turb).astype(np.float32)
            N_NO = diffuse_scalar_var(N_NO, K_scalar, dt, RES)
            N_NO2 = diffuse_scalar_var(N_NO2, K_scalar, dt, RES)

            # Chemistry
            HMIX_FIELD = np.full((H,W), self.args.hmix, dtype=np.float32)
            N_NO, N_NO2 = leighton_step(N_NO, N_NO2, dt, HMIX_FIELD, self.args.o3, t_sim,
                                       self.args.jmax, self.args.knoo3, self.args.vd_no, self.args.vd_no2)

            # Vehicle emissions
            px, py = self.update_vehicle_emissions_multipuff(vehicles, dt, RES, obstacles, N_NO, N_NO2,
                                                           EF_SCALE_NOX, domain_data, U, V)

            # Record frame
            if recorder and frame % self.args.record_interval == 0:
                NO2_conc = N_NO2 / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3)
                vehicle_positions = list(zip(px, py)) if px and py else []
                recorder.record_frame(frame, t_sim, NO2_conc, vehicle_positions, (wind_speed, wind_dir))

            # Progress (show every 5 frames for better feedback)
            if frame % 5 == 0 or frame < 10:
                NO2_conc = N_NO2 / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3)
                conv_quality = convergence_monitor.get_convergence_quality()
                print(f"[{frame:4d}/{T_STEPS}] t={t_sim:6.1f}s | NO2_max={float(np.max(NO2_conc)):5.1f} ug/m3 | veh={len(px):3d} | residual={residual:.2e} | conv={conv_quality}", flush=True)

            # Check for early convergence (optional)
            if conv_status and frame > 50:  # Require minimum frames before checking convergence
                print(f"[CONVERGENCE] {conv_msg}")
                print(f"[HEADLESS] Early termination at frame {frame} due to convergence")
                break
            
            t_sim += dt
        
        if recorder:
            recorder.save()
            print(f"\n[HEADLESS] Simulation saved to {recorder.output_file}")
        
        print(f"[HEADLESS] Simulation completed: {t_sim:.1f}s simulated")
    
    def setup_vehicles(self, domain_data):
        """Setup vehicle fleet"""
        if self.args.use_sumo:
            return []  # SUMO vehicles handled separately
            
        G = domain_data['G']
        bbox = domain_data['bbox']
        
        Gnx, edge_speed, edge_class = prepare_network(G)
        nodes_xy = np.array([(n,Gnx.nodes[n]['x'],Gnx.nodes[n]['y']) for n in Gnx.nodes], dtype=object)
        
        vehicles = []
        for rid in range(DEF_N_VEH):
            P, nodes = make_route(Gnx, nodes_xy, bbox, self.rng)
            if P is None: continue
            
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
                
            v0_kmh = max(v0_kmh, 15.0) * 0.8  # Slower for more emissions per cell
            vehicles.append(Vehicle(P, nodes, v0_kmh/3.6, rid, self.rng))
            
        print(f"Created {len(vehicles)} vehicles with REAL Spanish norms")
        return vehicles
        
    def setup_visualization(self, domain_data):
        """Setup matplotlib visualization"""
        minx, miny, maxx, maxy = domain_data['bbox']
        buildings_geom = domain_data['buildings_geom']
        
        plt.rcParams['figure.dpi'] = 150
        plt.rcParams['savefig.dpi'] = 200
        fig, ax = plt.subplots(figsize=(12,10))
        extent_img = (minx, maxx, miny, maxy)
        ax.set_aspect('equal', adjustable='box')
        ax.set_xlim(minx, maxx); ax.set_ylim(miny, maxy)
        ax.ticklabel_format(style='plain', useOffset=False)
        ax.margins(0)
        for s in ax.spines.values(): s.set_visible(False)
        ax.set_facecolor('#0b0b0b')
        
        # Buildings
        try:
            import geopandas as gpd
            nodes_gdf = domain_data['nodes_gdf']
            gdf_build = gpd.GeoDataFrame(geometry=[buildings_geom], crs=nodes_gdf.crs)
            gdf_build.plot(ax=ax, color="#9ca3af", alpha=0.5, linewidth=0)
        except Exception:
            pass
            
        # Raster layer
        H, W = domain_data['H'], domain_data['W']
        dummy = np.zeros((H,W), dtype=np.float32)
        im = ax.imshow(dummy, origin='upper', extent=extent_img, cmap=CMAP,
                      norm=PowerNorm(gamma=0.65, vmin=0, vmax=1), alpha=ALPHA_FIELD,
                      interpolation='bilinear', resample=True)
        cbar = plt.colorbar(im, ax=ax, label="NO₂ (exceso) [µg/m³]", shrink=0.8)
        
        # Roads
        import osmnx as ox
        ox.graph_to_gdfs(domain_data['G'])[1].plot(ax=ax, color="#cbd5e1", linewidth=0.8, alpha=0.6)
        
        # Vehicle plot
        veh_plot, = ax.plot([], [], 's', ms=3, mfc='#00e5ff', mec='#ffffff',
                           markeredgewidth=0.8, alpha=0.9)
        
        # HUD
        hud = ax.text(0.015, 0.985, "", transform=ax.transAxes, va='top', ha='left',
                     color='white', fontsize=12, alpha=0.95, weight='bold',
                     bbox=dict(boxstyle='round,pad=0.3', facecolor='black', alpha=0.7))
        
        # Wind quiver
        quiv = None
        SHOW_WIND = 1
        if SHOW_WIND:
            xs = minx + (np.arange(0,W,QUIVER_STEP)+0.5)*domain_data['RES']
            ys = maxy - (np.arange(0,H,QUIVER_STEP)+0.5)*domain_data['RES']
            XX,YY = np.meshgrid(xs, ys)
            quiv = ax.quiver(XX,YY, np.zeros_like(XX), np.zeros_like(YY),
                           angles='xy', scale_units='xy', scale=20, alpha=0.35)
                           
        return fig, ax, im, cbar, veh_plot, hud, quiv
        
    def run_animation(self, fig, domain_data, flow_data, bc_data, N_NO, N_NO2, vehicles,
                     im, cbar, veh_plot, hud, quiv):
        """Run the main animation loop"""
        
        # Extract data
        H, W = domain_data['H'], domain_data['W']
        RES = domain_data['RES']
        obstacles = domain_data['obstacles']
        U, V, k, eps = flow_data['U'], flow_data['V'], flow_data['k'], flow_data['eps']
        U0c, V0c = flow_data['U0c'], flow_data['V0c']
        inlet_side = flow_data['inlet_side']
        k_init, eps_init = flow_data['k_init'], flow_data['eps_init']
        
        # Simulation state
        t_sim = 0.0
        EF_SCALE_NOX = float(self.args.ef_scale)
        
        # Initialize realistic wind system
        wind_system = WindSystem(flow_data['U0c'], self.args.wind_dir, self.rng)
        inlet_modes = build_inlet_modes(H, W, RES, self.rng)
        
        # Initialize gust system (Ornstein-Uhlenbeck)
        gust_system = GustSystem(H, W, gust_rms=GUST_RMS, gust_tau=GUST_TAU, gust_l=GUST_L)
        
        # Initialize convergence monitor
        convergence_monitor = ConvergenceMonitor()

        # Initialize real-time monitor dashboard (opcional)
        monitor = None
        if self.args.show_monitor:
            monitor = SimulationMonitor(max_history=200)
            print("\n[MONITOR] Dashboard en tiempo real activado")
            print("[MONITOR] Mostrando métricas técnicas y gráficas...\n")
        else:
            print("\n[MONITOR] Dashboard desactivado (modo rápido)\n")

        # Initialize pressure field for convergence monitoring
        p = np.zeros((H, W), dtype=np.float32)
        
        def update_frame(frame_num):
            nonlocal t_sim, U, V, k, eps, N_NO, N_NO2, EF_SCALE_NOX
            
            # Log técnico cada 20 frames
            if frame_num % 20 == 0:
                print(f"\n{'='*70}")
                print(f"FRAME {frame_num:4d} | t_sim = {t_sim:7.2f} s")
                print(f"{'='*70}")
            
            # Turbulence health check
            if frame_num % 15 == 0 and frame_num > 5:
                was_rescued = turbulence_health_check(k, eps, obstacles, t_sim, 
                                      k_target=k_init*0.8, eps_target=eps_init*0.8)
                if was_rescued and frame_num % 20 == 0:
                    print(f"[TURB] Turbulencia reinyectada en t={t_sim:.1f}s")
            
            # Compute timestep
            nu_t = compute_nu_t(k, eps, C_MU)
            nu_t_max = float(np.nanmax(nu_t))
            dt = stable_dt(U,V,RES,nu_t_max,DEF_DT_BASE, self.args.jmax, self.args.knoo3, 
                          self.args.vd_no, self.args.vd_no2, 60.0)
            
            if frame_num % 20 == 0:
                print(f"[CFD]  dt={dt:.4f}s | nu_t_max={nu_t_max:.4f} m²/s")
                print(f"[FLOW] U_max={float(np.max(np.abs(U))):.3f} m/s | V_max={float(np.max(np.abs(V))):.3f} m/s")
            
            if frame_num < DEF_WARM_STEPS:
                dt = DEF_WARM_DT
                
            # Update realistic wind conditions
            U0c_new, V0c_new, wind_dir, wind_speed = wind_system.update(t_sim, dt)
            
            if frame_num % 20 == 0:
                print(f"[WIND] Speed={wind_speed:.2f} m/s | Dir={wind_dir:.0f}°")
            
            # Update inlet conditions with new wind
            inlet = update_inlet_conditions(U0c_new, V0c_new, RES, H, W, t_sim, inlet_modes)
            
            # Update gusts (Ornstein-Uhlenbeck process)
            FX, FY = gust_system.update(dt, RES)
            U += dt * FX
            V += dt * FY

            # Fluid step
            U, V, k, eps, nu_t = fluid_step(U,V,k,eps,dt,RES,DEF_NU, U0c_new,V0c_new,obstacles,
                                          eps_conf=DEF_VCONF, inlet=inlet, side=inlet_side)

            # Compute and check residuals (divergence of velocity field)
            dU_dx = np.gradient(U, RES, axis=1)
            dV_dy = np.gradient(V, RES, axis=0)
            div = dU_dx + dV_dy
            residual = np.max(np.abs(div))

            # Use ConvergenceMonitor for detailed residual analysis
            residuals = convergence_monitor.calculate_residuals(U, V, p, div, dt)
            conv_status, conv_msg = convergence_monitor.check_convergence()

            # Scalar transport
            N_NO = advect_scalar(N_NO, U, V, dt, RES)
            N_NO2 = advect_scalar(N_NO2, U, V, dt, RES)

            # Turbulent diffusion
            K_turb = (nu_t / 0.7).astype(np.float32)
            K_scalar = (DEF_NU / 0.7 + K_turb).astype(np.float32)
            N_NO = diffuse_scalar_var(N_NO, K_scalar, dt, RES)
            N_NO2 = diffuse_scalar_var(N_NO2, K_scalar, dt, RES)

            # Chemistry
            HMIX_FIELD = np.full((H,W), self.args.hmix, dtype=np.float32)
            N_NO, N_NO2 = leighton_step(N_NO, N_NO2, dt, HMIX_FIELD, self.args.o3, t_sim,
                                       self.args.jmax, self.args.knoo3, self.args.vd_no, self.args.vd_no2)

            # Vehicle emissions with multi-puff jets
            px, py = self.update_vehicle_emissions_multipuff(vehicles, dt, RES, obstacles, N_NO, N_NO2,
                                                           EF_SCALE_NOX, domain_data, U, V)
            veh_plot.set_data(px, py)

            # Get convergence quality for display (always available)
            conv_quality = convergence_monitor.get_convergence_quality()

            if frame_num % 20 == 0:
                NO2_conc = N_NO2 / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3)
                print(f"[EMIS] Veh={len(px)} | NO₂_max={float(np.max(NO2_conc)):.1f} µg/m³ | conv={conv_quality}")
                print(f"[TURB] k_mean={float(np.mean(k)):.4f} | eps_mean={float(np.mean(eps)):.6f}")
                print(f"{'='*70}\n")

            # Update monitor dashboard (si está activo)
            if monitor is not None:
                monitor.update(t_sim, dt, U, V, k, eps, nu_t, N_NO2, HMIX_FIELD, RES, len(px), obstacles)

            # Update display with convergence info
            self.update_display(N_NO2, HMIX_FIELD, RES, im, cbar, hud, quiv, U, V,
                              px, py, t_sim, nu_t_max, EF_SCALE_NOX, wind_speed, wind_dir, conv_quality)
            
            t_sim += dt
            return im,
            
        # Run animation
        T_STEPS = domain_data['T_STEPS']
        print(f"Starting CFD urban simulation...")
        print(f"Domain: {W}x{H} @ {RES:.1f}m | Vehicles: {len(vehicles)} | Steps: {T_STEPS}")
        
        if self.args.save_mp4:
            writer = animation.FFMpegWriter(fps=24, bitrate=6000)
            with writer.saving(fig, self.args.mp4, self.args.dpi):
                for frame in range(T_STEPS):
                    update_frame(frame)
                    writer.grab_frame()
                    if frame % 50 == 0:
                        print(f"Frame {frame}/{T_STEPS} ({100*frame/T_STEPS:.1f}%)")
        else:
            ani = animation.FuncAnimation(fig, update_frame, frames=T_STEPS, 
                                        interval=50, blit=False, repeat=False)
            plt.show(block=True)
            
        print("Simulation completed.")
        
        # Mantener ventanas abiertas
        input("\nPresiona ENTER para cerrar...")
            
    def update_inlet(self, U0c, V0c, RES, H, W, t):
        """Update inlet boundary conditions"""
        # Simplified inlet update
        Um = max(np.hypot(U0c, V0c), 0.8)
        k_inlet = (3.0/2.0) * (0.45 * Um)**2
        eps_inlet = max((k_inlet**1.5) / 25.0, 2e-4)
        
        return {
            'leftU': np.full(H, U0c, dtype=np.float32),
            'leftV': np.full(H, V0c, dtype=np.float32),
            'rightU': np.full(H, U0c, dtype=np.float32),
            'rightV': np.full(H, V0c, dtype=np.float32),
            'topU': np.full(W, U0c, dtype=np.float32),
            'topV': np.full(W, V0c, dtype=np.float32),
            'botU': np.full(W, U0c, dtype=np.float32),
            'botV': np.full(W, V0c, dtype=np.float32),
            'Umean': U0c, 'Vmean': V0c,
            'k_inlet': k_inlet, 'eps_inlet': eps_inlet
        }
        
    def update_vehicle_emissions_multipuff(self, vehicles, dt, RES, obstacles, N_NO, N_NO2, 
                                          EF_SCALE_NOX, domain_data, U, V):
        """Update vehicle positions and emissions with multi-puff jets"""
        px, py = [], []
        minx, miny, maxx, maxy = domain_data['bbox']
        
        def world_to_cell(xw, yw):
            y = (maxy - yw)/RES
            x = (xw - minx)/RES
            return y, x
            
        for v in vehicles:
            a, _, _ = v.advance(dt)
            xw, yw = v.pos_world()
            vkmh = v.v * 3.6
            q_nox = EF_SCALE_NOX * ef_nox_copert_like(vkmh) * dt
            if v.v < 0.3:
                q_nox *= IDLE_BOOST
                
            yc, xc = world_to_cell(xw, yw)
            if 0 <= int(yc) < obstacles.shape[0] and 0 <= int(xc) < obstacles.shape[1]:
                # Multi-puff jet model
                v_vec = (v.v * np.cos(np.arctan2(v.P[min(v.i+1, len(v.P)-1)][1] - v.P[v.i][1],
                                                 v.P[min(v.i+1, len(v.P)-1)][0] - v.P[v.i][0])),
                        v.v * np.sin(np.arctan2(v.P[min(v.i+1, len(v.P)-1)][1] - v.P[v.i][1],
                                                v.P[min(v.i+1, len(v.P)-1)][0] - v.P[v.i][0])))
                deposit_multi_puff_jet(N_NO, N_NO2, yc, xc, q_nox, v_vec, U, V, dt, RES, obstacles)
                
            px.append(xw)
            py.append(yw)
            
        return px, py
        
    def update_display(self, N_NO2, HMIX_FIELD, RES, im, cbar, hud, quiv, U, V,
                      px, py, t_sim, nu_t_max, EF_SCALE_NOX, wind_speed=None, wind_dir=None, conv_quality=None):
        """Update visualization display"""
        # Conversión de masa a concentración volumétrica (µg/m³)
        # C[µg/m³] = masa[µg] / volumen[m³]
        # donde volumen = área_celda[m²] × altura_mezcla[m]
        # = (RES × RES) × HMIX
        NO2_from_mass = N_NO2 / (RES*RES) / np.maximum(HMIX_FIELD, 1e-3)
        
        if self.args.map == 'no2_excess':
            field = np.maximum(NO2_from_mass - self.args.no2_bg, 0.0)
            cbar.set_label("NO₂ (exceso) [µg/m³]")
        else:
            field = np.maximum(NO2_from_mass, 0.0)
            cbar.set_label("NO₂ [µg/m³]")
            
        field_max = np.max(field) if np.any(field > 0) else 1.0
        vmax = max(field_max * 1.2, 5.0)
        im.set_norm(PowerNorm(gamma=0.8, vmin=0, vmax=vmax))
        im.set_data(field)
        
        # Update HUD with realistic wind data
        if wind_speed is not None and wind_dir is not None:
            wind_display = f"{wind_speed:.1f} m/s @ {wind_dir:.0f}°"
        else:
            wind_mag = np.mean(np.sqrt(U**2+V**2))
            wind_dir_calc = np.degrees(np.arctan2(np.mean(V), np.mean(U)))
            wind_display = f"{wind_mag:.1f} m/s @ {wind_dir_calc:.0f}°"
            
        conv_text = f" | Conv: {conv_quality}" if conv_quality else ""
        hud.set_text(
            f"t={t_sim:.1f}s | NO₂ max={np.max(field):.1f} µg/m³ | nu_t={nu_t_max:.3f}\n"
            f"Veh: {len(px)} | Wind: {wind_display} | λ={EF_SCALE_NOX:.0f}{conv_text}"
        )
        
        if quiv is not None:
            quiv.set_UVC(U[::QUIVER_STEP, ::QUIVER_STEP], V[::QUIVER_STEP, ::QUIVER_STEP])

def main():
    args = parse_args()
    simulation = CFDSimulation(args)
    simulation.run_simulation()

if __name__ == "__main__":
    main()