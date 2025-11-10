#!/usr/bin/env python3
"""
Playback tool for recorded CFD simulations
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Polygon
import argparse
import pickle
import gzip
from shapely.geometry import shape

def load_simulation(filename):
    """Load a recorded simulation"""
    with gzip.open(filename, 'rb') as f:
        data = pickle.load(f)
    return data

def create_player(data, speed=1.0, skip_frames=1):
    """Create animation player"""
    metadata = data['metadata']
    frames = data['frames']
    
    H, W = metadata['H'], metadata['W']
    RES = metadata['RES']
    obstacles = metadata['obstacles']
    extent = metadata['extent']
    buildings_geom = metadata.get('buildings_geom', [])
    
    # Setup figure
    fig, ax = plt.subplots(figsize=(12, 10))
    fig.patch.set_facecolor('#1a1a1a')
    ax.set_facecolor('#0a0a0a')
    
    # Draw buildings first (background layer)
    if buildings_geom:
        try:
            # Check if it's a single MultiPolygon or a list of geometries
            if hasattr(buildings_geom, 'geom_type'):
                # It's a shapely geometry object
                bldg = buildings_geom
            else:
                # It's a list/iterable
                bldg = shape(buildings_geom) if not hasattr(buildings_geom, '__iter__') else None
            
            if bldg and bldg.geom_type == 'Polygon':
                coords = list(bldg.exterior.coords)
                poly = Polygon(coords, fc='#2a2a2a', ec='#404040', linewidth=0.5, zorder=1)
                ax.add_patch(poly)
            elif bldg and bldg.geom_type == 'MultiPolygon':
                for part in bldg.geoms:
                    coords = list(part.exterior.coords)
                    poly = Polygon(coords, fc='#2a2a2a', ec='#404040', linewidth=0.5, zorder=1)
                    ax.add_patch(poly)
            elif isinstance(buildings_geom, list):
                # It's a list of geometries
                for geom in buildings_geom:
                    try:
                        bldg = shape(geom)
                        if bldg.geom_type == 'Polygon':
                            coords = list(bldg.exterior.coords)
                            poly = Polygon(coords, fc='#2a2a2a', ec='#404040', linewidth=0.5, zorder=1)
                            ax.add_patch(poly)
                        elif bldg.geom_type == 'MultiPolygon':
                            for part in bldg.geoms:
                                coords = list(part.exterior.coords)
                                poly = Polygon(coords, fc='#2a2a2a', ec='#404040', linewidth=0.5, zorder=1)
                                ax.add_patch(poly)
                    except:
                        pass
        except Exception as e:
            print(f"Warning: Could not draw buildings: {e}")
    
    # Initial plot
    frame0 = frames[0]
    NO2 = frame0['NO2_field']
    
    im = ax.imshow(NO2, origin='upper', cmap='hot', extent=extent,
                   vmin=0, vmax=200, interpolation='bilinear', alpha=0.75, zorder=2)
    
    # Colorbar
    cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('NO₂ (µg/m³)', color='white', fontsize=11)
    cbar.ax.tick_params(colors='white')
    
    # Vehicle markers (on top layer)
    veh_plot, = ax.plot([], [], 's', markersize=4, color='#00e5ff', 
                        markeredgecolor='white', markeredgewidth=0.5, alpha=0.9, zorder=10)
    
    # Title
    title = ax.text(0.02, 0.98, '', transform=ax.transAxes, 
                   fontsize=11, color='white', verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='black', alpha=0.7), zorder=11)
    
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_xlabel('Longitude', color='white')
    ax.set_ylabel('Latitude', color='white')
    ax.tick_params(colors='white')
    ax.set_aspect('equal')
    
    # Animation function
    def update(frame_idx):
        if frame_idx >= len(frames):
            return im, veh_plot, title
        
        frame = frames[frame_idx]
        NO2 = frame['NO2_field']
        im.set_data(NO2)
        
        # Update vehicles
        if frame['vehicle_positions']:
            vx, vy = zip(*frame['vehicle_positions'])
            veh_plot.set_data(vx, vy)
        else:
            veh_plot.set_data([], [])
        
        # Update title
        wind_speed = frame['wind_speed']
        wind_dir = frame['wind_dir']
        title.set_text(
            f"Frame {frame['frame_num']:4d}/{len(frames)} | "
            f"t={frame['t_sim']:6.1f}s | "
            f"NO₂_max={float(np.max(NO2)):5.1f} µg/m³ | "
            f"Wind: {wind_speed:.1f}m/s @ {wind_dir:.0f}°"
        )
        
        return im, veh_plot, title
    
    # Create animation
    interval = 50 / speed  # ms per frame
    anim = FuncAnimation(fig, update, frames=range(0, len(frames), skip_frames),
                        interval=interval, blit=True, repeat=True)
    
    return fig, anim

def main():
    parser = argparse.ArgumentParser(description='Playback CFD simulation')
    parser.add_argument('file', help='Simulation file (.dat)')
    parser.add_argument('--speed', type=float, default=1.0, help='Playback speed (default: 1.0)')
    parser.add_argument('--skip', type=int, default=1, help='Skip frames (default: 1)')
    args = parser.parse_args()
    
    print(f"Loading {args.file}...")
    data = load_simulation(args.file)
    
    print(f"Metadata: {data['metadata']['W']}x{data['metadata']['H']} @ {data['metadata']['RES']:.1f}m")
    print(f"Frames: {len(data['frames'])}")
    print(f"Playback speed: {args.speed}x, skip: {args.skip}")
    
    fig, anim = create_player(data, speed=args.speed, skip_frames=args.skip)
    plt.show()

if __name__ == '__main__':
    main()
