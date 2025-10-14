#!/usr/bin/env python3
"""
Simulación simple usando módulos optimizados
"""

import numpy as np
import argparse
import pickle
import time

# Importar solo los módulos básicos
from numerical_methods import *

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--record-file', type=str, default='modular_sim.dat')
    p.add_argument('--steps', type=int, default=150)
    p.add_argument('--nveh', type=int, default=30)
    p.add_argument('--resolution', type=float, default=2.0)
    p.add_argument('--wind', type=float, default=3.0)
    p.add_argument('--dir', type=float, default=270)
    return p.parse_args()

def main():
    args = parse_args()
    
    print(f"[MODULAR] Starting simulation with optimized modules...")
    print(f"[MODULAR] Steps: {args.steps}")
    print(f"[MODULAR] Output: {args.record_file}")
    
    # Dominio
    H, W = 60, 60
    RES = args.resolution
    
    # Campos CFD iniciales
    U = np.full((H, W), args.wind * 0.8, dtype=np.float32)
    V = np.full((H, W), args.wind * 0.2, dtype=np.float32)
    
    # Concentraciones
    N_NO = np.zeros((H, W), dtype=np.float32)
    N_NO2 = np.zeros((H, W), dtype=np.float32)
    
    # Obstáculos
    obstacles = np.zeros((H, W), dtype=np.uint8)
    obstacles[15:20, 15:20] = 1
    obstacles[35:40, 35:40] = 1
    
    # Vehículos
    vehicles_pos = []
    for i in range(args.nveh):
        x = np.random.uniform(5, W-5)
        y = np.random.uniform(5, H-5)
        vehicles_pos.append([x, y])
    
    # Datos para grabar
    frames_data = []
    
    # Simulación
    dt = 0.1
    t_sim = 0.0
    
    for step in range(args.steps):
        if step % 20 == 0:
            print(f"[MODULAR] Frame {step}/{args.steps}")
        
        # Advección usando módulos optimizados
        U = advect_scalar(U, U, V, dt, RES)
        V = advect_scalar(V, U, V, dt, RES)
        N_NO = advect_scalar(N_NO, U, V, dt, RES)
        N_NO2 = advect_scalar(N_NO2, U, V, dt, RES)
        
        # Difusión
        U, V = diffuse_vec(U, V, 0.1, dt, RES)
        
        # Emisiones de vehículos
        for i, (vx, vy) in enumerate(vehicles_pos):
            # Mover vehículo
            vx += np.random.uniform(-0.8, 0.8)
            vy += np.random.uniform(-0.8, 0.8)
            vx = np.clip(vx, 2, W-2)
            vy = np.clip(vy, 2, H-2)
            vehicles_pos[i] = [vx, vy]
            
            # Emisión gaussiana
            ix, iy = int(vx), int(vy)
            if 0 <= ix < W and 0 <= iy < H and obstacles[iy, ix] == 0:
                deposit_gaussian_conservative(N_NO, vy, vx, 15.0, 1.5, RES, obstacles)
                deposit_gaussian_conservative(N_NO2, vy, vx, 8.0, 1.5, RES, obstacles)
        
        # Aplicar condiciones de contorno
        U[obstacles == 1] = 0
        V[obstacles == 1] = 0
        N_NO[obstacles == 1] = 0
        N_NO2[obstacles == 1] = 0
        
        # Grabar frame
        frame_data = {
            'U': U.copy(),
            'V': V.copy(),
            'N_NO': N_NO.copy(),
            'N_NO2': N_NO2.copy(),
            'vehicles': vehicles_pos.copy(),
            't_sim': t_sim,
            'obstacles': obstacles.copy(),
            'domain': {'H': H, 'W': W, 'RES': RES}
        }
        frames_data.append(frame_data)
        
        t_sim += dt
    
    # Guardar archivo
    with open(args.record_file, 'wb') as f:
        pickle.dump({
            'frames': frames_data,
            'metadata': {
                'total_frames': len(frames_data),
                'domain_size': (H, W),
                'resolution': RES,
                'vehicles': args.nveh
            }
        }, f)
    
    file_size = Path(args.record_file).stat().st_size / 1024
    print(f"[MODULAR] Saved {file_size:.1f} KB to {args.record_file}")

if __name__ == "__main__":
    from pathlib import Path
    main()