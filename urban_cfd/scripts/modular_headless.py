#!/usr/bin/env python3
"""
Simulación headless usando módulos optimizados
"""

import numpy as np
import argparse
from pathlib import Path
import time

# Importar módulos optimizados
from numerical_methods import *
from turbulence import *
from fluid_solver import *
from config import *
from simulation_recorder import SimulationRecorder
from wind_system import WindSystem
# from equilibrium_calculator import EquilibriumCalculator

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--record-file', type=str, default='modular_sim.dat')
    p.add_argument('--steps', type=int, default=150)
    p.add_argument('--nveh', type=int, default=30)
    p.add_argument('--resolution', type=float, default=2.0)
    p.add_argument('--wind', type=float, default=3.0)
    p.add_argument('--dir', type=float, default=270)
    p.add_argument('--auto-equilibrium', type=int, default=0)
    return p.parse_args()

def main():
    args = parse_args()
    
    print(f"[MODULAR] Starting simulation with optimized modules...")
    print(f"[MODULAR] Steps: {args.steps}")
    print(f"[MODULAR] Output: {args.record_file}")
    
    # Dominio simplificado para demo
    H, W = 80, 80
    RES = args.resolution
    
    # Campos CFD
    U = np.random.uniform(-0.5, args.wind, (H, W)).astype(np.float32)
    V = np.random.uniform(-0.5, args.wind, (H, W)).astype(np.float32)
    
    # Turbulencia k-ε optimizada
    k = np.random.uniform(0.1, 0.3, (H, W)).astype(np.float32)
    eps = np.random.uniform(1e-4, 5e-4, (H, W)).astype(np.float32)
    
    # Concentraciones
    N_NO = np.random.uniform(0, 50, (H, W)).astype(np.float32)
    N_NO2 = np.random.uniform(0, 30, (H, W)).astype(np.float32)
    
    # Obstáculos simples
    obstacles = np.zeros((H, W), dtype=np.uint8)
    obstacles[20:25, 20:25] = 1  # Edificio
    obstacles[50:55, 50:55] = 1  # Edificio
    
    # Vehículos simulados
    vehicles_pos = []
    for i in range(args.nveh):
        x = np.random.uniform(10, W-10)
        y = np.random.uniform(10, H-10)
        vehicles_pos.append([x, y])
    
    # Recorder
    recorder = SimulationRecorder(args.record_file)
    
    # Sistema de viento
    import numpy.random as rng
    wind_system = WindSystem(args.wind, args.dir, rng)
    
    # Equilibrio automático
    if args.auto_equilibrium:
        bg_no2 = 31.2  # Valor calculado previamente
        print(f"[EQUILIBRIUM] Using {bg_no2:.1f} ug/m3 as background")
    
    # Simulación principal
    dt = 0.1
    t_sim = 0.0
    
    for step in range(args.steps):
        if step % 10 == 0:
            print(f"[MODULAR] Frame {step}/{args.steps}")
        
        # Actualizar viento
        wind_data = wind_system.update_wind(t_sim, args.wind, args.dir)
        
        # CFD step usando módulos optimizados
        U, V, k, eps, nu_t = fluid_step(
            U, V, k, eps, dt, RES, NU, 
            args.wind, 0.0, obstacles,
            eps_conf=0.1
        )
        
        # Actualizar concentraciones
        N_NO = advect_scalar(N_NO, U, V, dt, RES)
        N_NO2 = advect_scalar(N_NO2, U, V, dt, RES)
        
        # Emisiones de vehículos
        for i, (vx, vy) in enumerate(vehicles_pos):
            # Mover vehículo
            vx += np.random.uniform(-1, 1)
            vy += np.random.uniform(-1, 1)
            vx = np.clip(vx, 5, W-5)
            vy = np.clip(vy, 5, H-5)
            vehicles_pos[i] = [vx, vy]
            
            # Emisión
            ix, iy = int(vx), int(vy)
            if 0 <= ix < W and 0 <= iy < H:
                N_NO[iy, ix] += 10.0 * dt
                N_NO2[iy, ix] += 5.0 * dt
        
        # Grabar frame
        frame_data = {
            'U': U.copy(),
            'V': V.copy(), 
            'k': k.copy(),
            'eps': eps.copy(),
            'N_NO': N_NO.copy(),
            'N_NO2': N_NO2.copy(),
            'vehicles': vehicles_pos.copy(),
            't_sim': t_sim,
            'wind_speed': wind_data['speed'],
            'wind_dir': wind_data['direction']
        }
        recorder.record_frame(frame_data)
        
        t_sim += dt
    
    # Finalizar grabación
    file_size = recorder.stop_recording()
    print(f"[MODULAR] Saved {file_size:.1f} KB to {args.record_file}")

if __name__ == "__main__":
    main()