"""
Simulation recorder for headless mode and playback.
"""

import numpy as np
import pickle
import gzip
from pathlib import Path

class SimulationRecorder:
    """Records simulation data for later playback"""
    
    def __init__(self, output_file):
        self.output_file = Path(output_file)
        self.frames = []
        self.metadata = {}
        
    def set_metadata(self, domain_data, args):
        """Store simulation metadata"""
        self.metadata = {
            'H': domain_data['H'],
            'W': domain_data['W'], 
            'RES': domain_data['RES'],
            'bbox': domain_data['bbox'],
            'extent': domain_data['extent'],
            'obstacles': domain_data['obstacles'],
            'buildings_geom': domain_data['buildings_geom'],
            'args': vars(args),
            'total_frames': 0
        }
        
    def record_frame(self, frame_num, t_sim, field_data, vehicle_data, wind_data):
        """Record a single frame"""
        frame = {
            'frame_num': frame_num,
            't_sim': t_sim,
            'NO2_field': field_data.copy(),
            'vehicle_positions': vehicle_data.copy(),
            'wind_speed': wind_data[0],
            'wind_dir': wind_data[1]
        }
        self.frames.append(frame)
        
    def save(self):
        """Save recorded data to compressed binary file"""
        self.metadata['total_frames'] = len(self.frames)
        
        data = {
            'metadata': self.metadata,
            'frames': self.frames
        }
        
        print(f"[RECORDER] Saving {len(self.frames)} frames to {self.output_file}")
        
        with gzip.open(self.output_file, 'wb') as f:
            pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
            
        file_size = self.output_file.stat().st_size / (1024*1024)
        print(f"[RECORDER] Saved {file_size:.1f} MB")

class SimulationPlayer:
    """Plays back recorded simulation data"""
    
    def __init__(self, input_file):
        self.input_file = Path(input_file)
        self.data = None
        self.metadata = None
        self.frames = None
        
    def load(self):
        """Load recorded simulation data"""
        print(f"[PLAYER] Loading {self.input_file}")
        
        with gzip.open(self.input_file, 'rb') as f:
            self.data = pickle.load(f)
            
        self.metadata = self.data['metadata']
        self.frames = self.data['frames']
        
        print(f"[PLAYER] Loaded {len(self.frames)} frames")
        print(f"[PLAYER] Domain: {self.metadata['W']}x{self.metadata['H']} @ {self.metadata['RES']:.1f}m")
        
    def get_frame(self, frame_num):
        """Get specific frame data"""
        if frame_num >= len(self.frames):
            return None
        return self.frames[frame_num]
        
    def play(self, start_frame=0, end_frame=None):
        """Play simulation with matplotlib animation"""
        if self.data is None:
            self.load()
            
        if end_frame is None:
            end_frame = len(self.frames)
            
        # Import visualization components
        import matplotlib.pyplot as plt
        import matplotlib.animation as animation
        from matplotlib.colors import PowerNorm
        
        # Setup figure
        fig, ax = plt.subplots(figsize=(12,10))
        extent = self.metadata['extent']
        ax.set_xlim(extent[0], extent[1])
        ax.set_ylim(extent[2], extent[3])
        ax.set_aspect('equal')
        ax.set_facecolor('#0b0b0b')
        
        # Initial field
        dummy = np.zeros((self.metadata['H'], self.metadata['W']))
        im = ax.imshow(dummy, origin='upper', extent=extent, cmap='magma',
                      norm=PowerNorm(gamma=0.8, vmin=0, vmax=50), alpha=0.9)
        
        cbar = plt.colorbar(im, ax=ax, label="NO₂ [µg/m³]", shrink=0.8)
        
        # Vehicle plot
        veh_plot, = ax.plot([], [], 's', ms=3, mfc='#00e5ff', mec='#ffffff', alpha=0.9)
        
        # HUD
        hud = ax.text(0.015, 0.985, "", transform=ax.transAxes, va='top', ha='left',
                     color='white', fontsize=12, weight='bold',
                     bbox=dict(boxstyle='round,pad=0.3', facecolor='black', alpha=0.7))
        
        def animate(frame_idx):
            frame_num = start_frame + frame_idx
            if frame_num >= end_frame:
                return im,
                
            frame = self.get_frame(frame_num)
            if frame is None:
                return im,
                
            # Update field
            field = frame['NO2_field']
            field_max = np.max(field) if np.any(field > 0) else 1.0
            vmax = max(field_max * 1.2, 5.0)
            im.set_norm(PowerNorm(gamma=0.8, vmin=0, vmax=vmax))
            im.set_data(field)
            
            # Update vehicles
            vehicles = frame['vehicle_positions']
            if len(vehicles) > 0:
                px, py = zip(*vehicles)
                veh_plot.set_data(px, py)
            else:
                veh_plot.set_data([], [])
                
            # Update HUD
            hud.set_text(
                f"Frame: {frame_num}/{len(self.frames)} | t={frame['t_sim']:.1f}s\n"
                f"NO₂ max: {np.max(field):.1f} µg/m³ | Wind: {frame['wind_speed']:.1f} m/s @ {frame['wind_dir']:.0f}°"
            )
            
            return im,
            
        # Animation
        total_frames = end_frame - start_frame
        ani = animation.FuncAnimation(fig, animate, frames=total_frames, 
                                    interval=100, blit=False, repeat=True)
        
        plt.title(f"CFD Simulation Playback - {self.input_file.name}")
        plt.show()
        
        return ani