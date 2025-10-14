"""
Realistic wind system with smooth variations.
"""

import numpy as np
from math import cos, sin, radians, pi
from config import MEANDER_ON, MEANDER_DEG, MEANDER_T, INLET_RMS, INLET_MODES_N

class WindSystem:
    """Manages realistic wind variations"""
    
    def __init__(self, U_mean, dir_deg, rng):
        self.U_base = U_mean
        self.dir_base = dir_deg
        self.rng = rng
        
        # Wind variation parameters
        self.dir_variation_rate = 0.2  # degrees per second max change
        self.speed_variation_rate = 0.05  # m/s per second max change
        self.turbulence_scale = 0.10  # 10% turbulent fluctuations
        
        # Current state
        self.current_dir = dir_deg
        self.current_speed = U_mean
        self.target_dir = dir_deg
        self.target_speed = U_mean
        
        # Update targets every N seconds
        self.target_update_interval = 30.0  # seconds
        self.last_target_update = 0.0
        
    def update(self, t_sim, dt):
        """Update wind conditions smoothly"""
        
        # Update targets periodically
        if t_sim - self.last_target_update >= self.target_update_interval:
            self.update_targets()
            self.last_target_update = t_sim
            
        # Smooth interpolation to targets
        dir_diff = self.target_dir - self.current_dir
        # Handle angle wrapping
        if dir_diff > 180:
            dir_diff -= 360
        elif dir_diff < -180:
            dir_diff += 360
            
        # Limit change rate
        max_dir_change = self.dir_variation_rate * dt
        dir_change = np.clip(dir_diff, -max_dir_change, max_dir_change)
        self.current_dir += dir_change
        
        # Keep direction in [0, 360)
        self.current_dir = self.current_dir % 360
        
        # Speed variation
        speed_diff = self.target_speed - self.current_speed
        max_speed_change = self.speed_variation_rate * dt
        speed_change = np.clip(speed_diff, -max_speed_change, max_speed_change)
        self.current_speed += speed_change
        
        # Add small turbulent fluctuations
        turb_dir = self.rng.normal(0, 1.0) * dt  # 1 degree std
        turb_speed = self.rng.normal(0, self.current_speed * 0.02) * dt  # 2% std
        
        final_dir = self.current_dir + turb_dir
        final_speed = max(0.1, self.current_speed + turb_speed)
        
        # Convert to U, V components
        theta = radians(final_dir)
        U0c = final_speed * cos(theta)
        V0c = final_speed * sin(theta)
        
        return U0c, V0c, final_dir, final_speed
        
    def update_targets(self):
        """Update target wind conditions"""
        # Realistic wind direction changes (±30 degrees from base)
        dir_variation = self.rng.normal(0, 15.0)  # 15 degrees std
        self.target_dir = self.dir_base + np.clip(dir_variation, -30, 30)
        
        # Realistic speed changes (±50% from base)
        speed_variation = self.rng.normal(0, self.U_base * 0.2)  # 20% std
        self.target_speed = max(0.5, self.U_base + np.clip(speed_variation, -self.U_base*0.5, self.U_base*0.5))

def build_inlet_modes(H, W, RES, rng, n=INLET_MODES_N):
    """Build inlet modes for boundary conditions"""
    Ly = H * RES
    Lx = W * RES
    
    def gen(axis_len):
        mods = []
        for _ in range(n):
            L = float(rng.uniform(30.0, 150.0))
            k_wave = 2 * np.pi / L
            omega = 2 * np.pi / float(rng.uniform(40.0, 140.0))
            amp = float(rng.normal(1.0, 0.2))
            phi = float(rng.uniform(0, 2 * np.pi))
            mods.append((k_wave, omega, amp, phi))
        return np.array(mods, dtype=np.float32)
    
    return {
        'leftU': gen(Ly), 'leftV': gen(Ly),
        'rightU': gen(Ly), 'rightV': gen(Ly),
        'topU': gen(Lx), 'topV': gen(Lx),
        'botU': gen(Lx), 'botV': gen(Lx),
    }

def eval_modes(mods, coord, t, rms):
    """Evaluate inlet modes"""
    acc = np.zeros_like(coord, dtype=np.float32)
    for k_wave, omega, amp, phi in mods:
        acc += amp * np.sin(k_wave * coord + omega * t + phi)
    if len(mods) > 0:
        acc /= np.sqrt(len(mods))
    return rms * acc

def update_inlet_conditions(U0c, V0c, RES, H, W, t, modes, rms=INLET_RMS):
    """Update inlet boundary conditions with smooth wind"""
    
    Um = float(np.hypot(U0c, V0c))
    Um = max(Um, 0.5)
    
    y = np.arange(H, dtype=np.float32) * RES
    x = np.arange(W, dtype=np.float32) * RES
    
    # Smooth inlet profiles
    leftU = (U0c + eval_modes(modes['leftU'], y, t, rms)).astype(np.float32)
    leftV = (V0c + 0.5 * eval_modes(modes['leftV'], y, t, rms)).astype(np.float32)
    rightU = (U0c + eval_modes(modes['rightU'], y, t, rms)).astype(np.float32)
    rightV = (V0c + 0.5 * eval_modes(modes['rightV'], y, t, rms)).astype(np.float32)
    topU = (U0c + eval_modes(modes['topU'], x, t, rms)).astype(np.float32)
    topV = (V0c + 0.5 * eval_modes(modes['topV'], x, t, rms)).astype(np.float32)
    botU = (U0c + eval_modes(modes['botU'], x, t, rms)).astype(np.float32)
    botV = (V0c + 0.5 * eval_modes(modes['botV'], x, t, rms)).astype(np.float32)
    
    # Turbulence inlet conditions
    k_inlet = (3.0/2.0) * (0.45 * Um)**2
    eps_inlet = max((k_inlet**1.5) / 25.0, 2e-4)
    k_inlet = max(k_inlet, 0.15)
    eps_inlet = max(eps_inlet, 2e-4)
    
    return {
        'leftU': leftU, 'leftV': leftV, 'rightU': rightU, 'rightV': rightV,
        'topU': topU, 'topV': topV, 'botU': botU, 'botV': botV,
        'Umean': U0c, 'Vmean': V0c,
        'k_inlet': k_inlet, 'eps_inlet': eps_inlet
    }