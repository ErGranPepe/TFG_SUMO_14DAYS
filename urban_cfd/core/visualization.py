"""
Visualization Manager for CFD Simulation
Handles matplotlib visualization with headless mode support
"""

import numpy as np
from typing import Optional, Tuple, List
from pathlib import Path

# Conditional matplotlib import for headless mode
try:
    import matplotlib
    import matplotlib.pyplot as plt
    from matplotlib.colors import PowerNorm
    import matplotlib.animation as animation
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    matplotlib = None
    plt = None


class VisualizationManager:
    """Manages visualization with matplotlib (supports headless mode)"""
    
    def __init__(self, config, domain_manager, headless: bool = False):
        self.config = config
        self.domain = domain_manager
        self.headless = headless or config.headless
        
        # Visualization parameters
        self.CMAP = "magma"
        self.ALPHA_FIELD = 0.92
        self.QUIVER_STEP = 12
        self.show_wind = False
        
        # Matplotlib objects
        self.fig = None
        self.ax = None
        self.im = None
        self.cbar = None
        self.hud = None
        self.veh_plot = None
        self.quiv = None
        
        # Check matplotlib availability
        if not self.headless and not MATPLOTLIB_AVAILABLE:
            raise ImportError("Matplotlib not available. Use headless=True or install matplotlib.")
            
    def initialize_plot(self, show_wind: bool = False):
        """Initialize matplotlib figure and axes"""
        if self.headless:
            print("Headless mode: visualization disabled")
            return None
            
        if not MATPLOTLIB_AVAILABLE:
            raise ImportError("Matplotlib not available")
            
        self.show_wind = show_wind
        
        print("Initializing visualization...")
        
        # Create figure
        self.fig, self.ax = plt.subplots(figsize=(12, 10), dpi=self.config.dpi)
        self.ax.set_aspect('equal')
        
        # Set extent
        extent = self.domain.get_extent()
        
        # Initial empty field
        field = np.zeros((self.domain.H, self.domain.W), dtype=np.float32)
        
        # Create image
        self.im = self.ax.imshow(
            field,
            extent=extent,
            origin='upper',
            cmap=self.CMAP,
            alpha=self.ALPHA_FIELD,
            interpolation='bilinear',
            norm=PowerNorm(gamma=0.8, vmin=0, vmax=10)
        )
        
        # Colorbar
        self.cbar = self.fig.colorbar(self.im, ax=self.ax, shrink=0.8)
        self.cbar.set_label("NO₂ [µg/m³]")
        
        # Overlay buildings
        self._overlay_buildings()
        
        # HUD text
        self.hud = self.ax.text(
            0.02, 0.98, '', transform=self.ax.transAxes,
            fontsize=9, verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.7),
            family='monospace'
        )
        
        # Vehicle markers
        self.veh_plot, = self.ax.plot([], [], 'yo', ms=3, alpha=0.8, label='Vehicles')
        
        # Wind quiver (optional)
        if show_wind:
            self._setup_wind_quiver(extent)
            
        self.ax.set_xlabel('X [m]')
        self.ax.set_ylabel('Y [m]')
        self.ax.set_title('Urban CFD Simulation - NO₂ Dispersion')
        
        plt.tight_layout()
        
        return self.fig
        
    def _overlay_buildings(self):
        """Overlay building outlines on plot"""
        from matplotlib.patches import Polygon as PatchPolygon
        from shapely.geometry import Polygon, MultiPolygon
        
        buildings = self.domain.buildings_geom
        
        if buildings is None or buildings.is_empty:
            return
            
        # Plot building polygons
        polys = []
        if isinstance(buildings, Polygon):
            polys = [buildings]
        elif isinstance(buildings, MultiPolygon):
            polys = buildings.geoms
            
        for poly in polys:
            if poly.exterior is None:
                continue
            coords = np.array(poly.exterior.coords)
            patch = PatchPolygon(
                coords, 
                closed=True, 
                edgecolor='gray', 
                facecolor='lightgray',
                alpha=0.3, 
                linewidth=0.5
            )
            self.ax.add_patch(patch)
            
    def _setup_wind_quiver(self, extent):
        """Setup wind vector quiver plot"""
        minx, maxx, miny, maxy = extent
        
        xs = minx + (np.arange(0, self.domain.W, self.QUIVER_STEP) + 0.5) * self.domain.res
        ys = maxy - (np.arange(0, self.domain.H, self.QUIVER_STEP) + 0.5) * self.domain.res
        
        XX, YY = np.meshgrid(xs, ys)
        
        self.quiv = self.ax.quiver(
            XX, YY,
            np.zeros_like(XX), np.zeros_like(YY),
            angles='xy', scale_units='xy', scale=20, alpha=0.35,
            color='white'
        )
        
    def update_frame(self, engine, vehicles: List = None, vehicle_positions: Tuple = None):
        """Update visualization with current simulation state"""
        if self.headless:
            return
            
        # Get concentration field based on map type
        NO2_conc, NO_conc, NOx_conc = engine.get_concentration_fields()
        
        if self.config.map_type == 'no2_excess':
            field = np.maximum(NO2_conc - self.config.chemistry.no2_bg, 0.0)
            self.cbar.set_label("NO₂ (exceso) [µg/m³]")
        elif self.config.map_type == 'no2':
            field = np.maximum(NO2_conc, 0.0)
            self.cbar.set_label("NO₂ [µg/m³]")
        elif self.config.map_type == 'nox':
            field = np.maximum(NOx_conc, 0.0)
            self.cbar.set_label("NOx [µg/m³]")
        else:  # nox_excess
            field = np.maximum(NOx_conc - self.config.chemistry.no2_bg, 0.0)
            self.cbar.set_label("NOx (exceso) [µg/m³]")
            
        # Update image
        field_max = np.max(field) if np.any(field > 0) else 1.0
        vmax = max(field_max * 1.2, 5.0)
        self.im.set_norm(PowerNorm(gamma=0.8, vmin=0, vmax=vmax))
        self.im.set_data(field)
        
        # Update vehicles
        if vehicle_positions is not None:
            px, py = vehicle_positions[:2]
            self.veh_plot.set_data(px, py)
        elif vehicles is not None:
            px = [v.pos_world()[0] for v in vehicles]
            py = [v.pos_world()[1] for v in vehicles]
            self.veh_plot.set_data(px, py)
        else:
            self.veh_plot.set_data([], [])
            
        # Update wind quiver
        if self.show_wind and self.quiv is not None:
            self.quiv.set_UVC(
                engine.U[::self.QUIVER_STEP, ::self.QUIVER_STEP],
                engine.V[::self.QUIVER_STEP, ::self.QUIVER_STEP]
            )
            
        # Update HUD
        diag = engine._get_diagnostics()
        nveh = len(vehicles) if vehicles else (len(vehicle_positions[0]) if vehicle_positions else 0)
        
        self.hud.set_text(
            f"t={diag['t_sim']:.1f}s | NO₂ max={diag['NO2_max']:.1f} µg/m³ | nu_t={diag['nu_t_max']:.3f}\n"
            f"Veh: {nveh} | Wind: {diag['wind_speed']:.1f} m/s @ {diag['wind_dir']:.0f}° | k={diag['k_max']:.3f}"
        )
        
        return self.im,
        
    def save_snapshot(self, filename: str):
        """Save current frame as image"""
        if self.headless or self.fig is None:
            return
            
        self.fig.savefig(filename, dpi=self.config.dpi, bbox_inches='tight')
        print(f"Snapshot saved: {filename}")
        
    def save_video(self, update_func, frames: int, filename: str = None):
        """Save animation as video"""
        if self.headless:
            print("Cannot save video in headless mode")
            return
            
        if filename is None:
            filename = self.config.mp4_file
            
        print(f"Saving video to {filename}...")
        
        writer = animation.FFMpegWriter(fps=24, bitrate=6000)
        
        with writer.saving(self.fig, filename, self.config.dpi):
            for frame in range(frames):
                update_func(frame)
                writer.grab_frame()
                
                if frame % 50 == 0:
                    print(f"Frame {frame}/{frames} ({100*frame/frames:.1f}%)")
                    
        print(f"Video saved: {filename}")
        
    def show(self):
        """Show interactive plot"""
        if self.headless or self.fig is None:
            return
            
        plt.show()
        
    def close(self):
        """Close figure"""
        if self.fig is not None:
            plt.close(self.fig)
            
    def create_animation(self, update_func, frames: int, interval: int = 50):
        """Create matplotlib animation"""
        if self.headless:
            return None
            
        ani = animation.FuncAnimation(
            self.fig, 
            update_func, 
            frames=frames,
            interval=interval,
            blit=False,
            repeat=False
        )
        
        return ani
        
    def __repr__(self):
        mode = "headless" if self.headless else "interactive"
        return f"VisualizationManager(mode={mode}, map={self.config.map_type})"


class HeadlessRecorder:
    """Records simulation data without visualization for headless mode"""
    
    def __init__(self, config, domain_manager, output_file: Optional[str] = None):
        self.config = config
        self.domain = domain_manager
        self.output_file = output_file or config.record_file
        
        # Recording buffer
        self.data_buffer = []
        self.record_every = config.record_every if hasattr(config, 'record_every') else 1
        self.frame_counter = 0
        
    def record_frame(self, engine, vehicles: List = None):
        """Record frame data"""
        if self.frame_counter % self.record_every != 0:
            self.frame_counter += 1
            return
            
        NO2_conc, NO_conc, NOx_conc = engine.get_concentration_fields()
        diag = engine._get_diagnostics()
        
        frame_data = {
            't_sim': diag['t_sim'],
            'frame': self.frame_counter,
            'NO2_max': diag['NO2_max'],
            'NO2_mean': diag['NO2_mean'],
            'NOx_max': diag['NOx_max'],
            'u_max': diag['u_max'],
            'v_max': diag['v_max'],
            'k_mean': diag['k_mean'],
            'eps_mean': diag['eps_mean'],
            'nu_t_max': diag['nu_t_max'],
            'wind_speed': diag['wind_speed'],
            'wind_dir': diag['wind_dir'],
            'nveh': len(vehicles) if vehicles else 0
        }
        
        self.data_buffer.append(frame_data)
        self.frame_counter += 1
        
    def save(self):
        """Save recorded data to file"""
        if not self.output_file or not self.data_buffer:
            return
            
        import json
        
        output_path = Path(self.output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump({
                'config': self.config.to_dict(),
                'domain': self.domain.get_summary(),
                'frames': self.data_buffer
            }, f, indent=2)
            
        print(f"Headless data saved: {output_path}")
        
    def __repr__(self):
        return f"HeadlessRecorder(frames={len(self.data_buffer)}, file={self.output_file})"
