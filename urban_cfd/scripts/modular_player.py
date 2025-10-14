#!/usr/bin/env python3
"""
Player para simulaciones modulares
"""

import pickle
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.colors import PowerNorm
import argparse
import sys

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('file', help='Archivo de simulación .dat')
    return p.parse_args()

def main():
    args = parse_args()
    
    print(f"Playing {args.file}...")
    
    # Cargar datos
    with open(args.file, 'rb') as f:
        data = pickle.load(f)
    
    frames = data['frames']
    metadata = data['metadata']
    
    print(f"[PLAYER] Loaded {metadata['total_frames']} frames")
    print(f"[PLAYER] Domain: {metadata['domain_size'][1]}x{metadata['domain_size'][0]} @ {metadata['resolution']:.1f}m")
    print(f"[PLAYER] Vehicles: {metadata['vehicles']}")
    
    # Configurar visualización
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 7))
    
    # Frame inicial
    frame0 = frames[0]
    H, W = frame0['domain']['H'], frame0['domain']['W']
    RES = frame0['domain']['RES']
    
    # Extent para imshow
    extent = [0, W*RES, 0, H*RES]
    
    # Plot NO2
    im1 = ax1.imshow(frame0['N_NO2'], origin='lower', extent=extent, 
                     cmap='magma', norm=PowerNorm(gamma=0.7, vmin=0, vmax=50))
    ax1.set_title('NO₂ Concentration [μg/m³]')
    ax1.set_xlabel('X [m]')
    ax1.set_ylabel('Y [m]')
    plt.colorbar(im1, ax=ax1)
    
    # Plot velocidad
    U, V = frame0['U'], frame0['V']
    speed = np.sqrt(U**2 + V**2)
    im2 = ax2.imshow(speed, origin='lower', extent=extent, 
                     cmap='viridis', vmin=0, vmax=5)
    ax2.set_title('Wind Speed [m/s]')
    ax2.set_xlabel('X [m]')
    ax2.set_ylabel('Y [m]')
    plt.colorbar(im2, ax=ax2)
    
    # Vectores de viento
    step = 4
    X, Y = np.meshgrid(np.arange(0, W, step), np.arange(0, H, step))
    X_m, Y_m = X * RES, Y * RES
    quiver = ax2.quiver(X_m, Y_m, U[::step, ::step], V[::step, ::step], 
                       scale=20, alpha=0.7, color='white')
    
    # Vehículos
    veh_x = [v[0] * RES for v in frame0['vehicles']]
    veh_y = [v[1] * RES for v in frame0['vehicles']]
    veh_plot1, = ax1.plot(veh_x, veh_y, 'wo', markersize=4, markeredgecolor='red')
    veh_plot2, = ax2.plot(veh_x, veh_y, 'wo', markersize=4, markeredgecolor='red')
    
    # Obstáculos
    obstacles = frame0['obstacles']
    ax1.contour(np.arange(W)*RES, np.arange(H)*RES, obstacles, levels=[0.5], colors='white', linewidths=2)
    ax2.contour(np.arange(W)*RES, np.arange(H)*RES, obstacles, levels=[0.5], colors='white', linewidths=2)
    
    # Texto info
    info_text = ax1.text(0.02, 0.98, '', transform=ax1.transAxes, 
                        verticalalignment='top', color='white', fontweight='bold',
                        bbox=dict(boxstyle='round', facecolor='black', alpha=0.7))
    
    def update_frame(frame_num):
        frame = frames[frame_num]
        
        # Actualizar NO2
        im1.set_data(frame['N_NO2'])
        im1.set_clim(vmin=0, vmax=np.max(frame['N_NO2']) * 1.1)
        
        # Actualizar velocidad
        U, V = frame['U'], frame['V']
        speed = np.sqrt(U**2 + V**2)
        im2.set_data(speed)
        im2.set_clim(vmin=0, vmax=np.max(speed) * 1.1)
        
        # Actualizar vectores
        quiver.set_UVC(U[::step, ::step], V[::step, ::step])
        
        # Actualizar vehículos
        veh_x = [v[0] * RES for v in frame['vehicles']]
        veh_y = [v[1] * RES for v in frame['vehicles']]
        veh_plot1.set_data(veh_x, veh_y)
        veh_plot2.set_data(veh_x, veh_y)
        
        # Actualizar info
        max_no2 = np.max(frame['N_NO2'])
        max_speed = np.max(speed)
        info_text.set_text(f"Frame: {frame_num}/{len(frames)-1}\n"
                           f"Time: {frame['t_sim']:.1f}s\n"
                           f"Max NO₂: {max_no2:.1f} μg/m³\n"
                           f"Max Speed: {max_speed:.1f} m/s\n"
                           f"Vehicles: {len(frame['vehicles'])}")
        
        return [im1, im2, quiver, veh_plot1, veh_plot2, info_text]
    
    # Animación
    ani = animation.FuncAnimation(fig, update_frame, frames=len(frames),
                                 interval=100, blit=False, repeat=True)
    
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    main()