"""
Dashboard de monitorización en tiempo real para simulaciones CFD
Muestra métricas técnicas, gráficas y estado del simulador
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from collections import deque
from datetime import datetime

class SimulationMonitor:
    """Monitor de simulación con dashboard en tiempo real"""
    
    def __init__(self, max_history=200):
        self.max_history = max_history
        
        # Historiales de datos
        self.time_history = deque(maxlen=max_history)
        self.no2_max_history = deque(maxlen=max_history)
        self.no2_mean_history = deque(maxlen=max_history)
        self.u_max_history = deque(maxlen=max_history)
        self.v_max_history = deque(maxlen=max_history)
        self.k_mean_history = deque(maxlen=max_history)
        self.eps_mean_history = deque(maxlen=max_history)
        self.nu_t_max_history = deque(maxlen=max_history)
        self.dt_history = deque(maxlen=max_history)
        self.nveh_history = deque(maxlen=max_history)
        self.cfl_history = deque(maxlen=max_history)
        
        # Contadores
        self.frame_count = 0
        self.start_time = datetime.now()
        
        # Setup figura
        self.setup_dashboard()
        
    def setup_dashboard(self):
        """Configurar dashboard con múltiples paneles"""
        plt.ion()
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.suptitle('MONITOR CFD URBANO - TIEMPO REAL', fontsize=16, fontweight='bold')
        
        gs = GridSpec(3, 3, figure=self.fig, hspace=0.3, wspace=0.3)
        
        # Panel 1: NO2 concentración
        self.ax_no2 = self.fig.add_subplot(gs[0, 0])
        self.ax_no2.set_title('NO₂ Concentración', fontweight='bold')
        self.ax_no2.set_xlabel('Tiempo (s)')
        self.ax_no2.set_ylabel('NO₂ (µg/m³)')
        self.ax_no2.grid(True, alpha=0.3)
        
        # Panel 2: Velocidad viento
        self.ax_wind = self.fig.add_subplot(gs[0, 1])
        self.ax_wind.set_title('Velocidad Viento', fontweight='bold')
        self.ax_wind.set_xlabel('Tiempo (s)')
        self.ax_wind.set_ylabel('Velocidad (m/s)')
        self.ax_wind.grid(True, alpha=0.3)
        
        # Panel 3: Turbulencia k-ε
        self.ax_turb = self.fig.add_subplot(gs[0, 2])
        self.ax_turb.set_title('Turbulencia k-ε', fontweight='bold')
        self.ax_turb.set_xlabel('Tiempo (s)')
        self.ax_turb.set_ylabel('k (m²/s²)')
        self.ax_turb.grid(True, alpha=0.3)
        
        # Panel 4: Viscosidad turbulenta
        self.ax_nut = self.fig.add_subplot(gs[1, 0])
        self.ax_nut.set_title('Viscosidad Turbulenta', fontweight='bold')
        self.ax_nut.set_xlabel('Tiempo (s)')
        self.ax_nut.set_ylabel('νₜ (m²/s)')
        self.ax_nut.grid(True, alpha=0.3)
        
        # Panel 5: Timestep y CFL
        self.ax_dt = self.fig.add_subplot(gs[1, 1])
        self.ax_dt.set_title('Timestep & CFL', fontweight='bold')
        self.ax_dt.set_xlabel('Tiempo (s)')
        self.ax_dt.set_ylabel('dt (s) / CFL')
        self.ax_dt.grid(True, alpha=0.3)
        
        # Panel 6: Vehículos
        self.ax_veh = self.fig.add_subplot(gs[1, 2])
        self.ax_veh.set_title('Vehículos Activos', fontweight='bold')
        self.ax_veh.set_xlabel('Tiempo (s)')
        self.ax_veh.set_ylabel('N vehículos')
        self.ax_veh.grid(True, alpha=0.3)
        
        # Panel 7: Log técnico (texto)
        self.ax_log = self.fig.add_subplot(gs[2, :])
        self.ax_log.set_title('LOG TÉCNICO', fontweight='bold')
        self.ax_log.axis('off')
        self.log_text = self.ax_log.text(0.02, 0.98, '', 
                                         verticalalignment='top',
                                         fontfamily='monospace',
                                         fontsize=9)
        
    def update(self, t_sim, dt, U, V, k, eps, nu_t, N_NO2, HMIX, RES, nveh, obstacles):
        """Actualizar dashboard con nuevos datos"""
        self.frame_count += 1
        
        # Calcular métricas
        mask_fluid = obstacles == 0
        NO2_conc = N_NO2 / (RES*RES) / np.maximum(HMIX, 1e-3)
        
        no2_max = float(np.max(NO2_conc[mask_fluid]))
        no2_mean = float(np.mean(NO2_conc[mask_fluid]))
        u_max = float(np.max(np.abs(U[mask_fluid])))
        v_max = float(np.max(np.abs(V[mask_fluid])))
        k_mean = float(np.mean(k[mask_fluid]))
        eps_mean = float(np.mean(eps[mask_fluid]))
        nu_t_max = float(np.max(nu_t[mask_fluid]))
        
        # CFL number
        dx = RES
        cfl = max(u_max, v_max) * dt / dx if dx > 0 else 0
        
        # Guardar en historial
        self.time_history.append(t_sim)
        self.no2_max_history.append(no2_max)
        self.no2_mean_history.append(no2_mean)
        self.u_max_history.append(u_max)
        self.v_max_history.append(v_max)
        self.k_mean_history.append(k_mean)
        self.eps_mean_history.append(eps_mean)
        self.nu_t_max_history.append(nu_t_max)
        self.dt_history.append(dt)
        self.nveh_history.append(nveh)
        self.cfl_history.append(cfl)
        
        # Actualizar gráficas cada 5 frames
        if self.frame_count % 5 == 0:
            self.update_plots()
            
        # Log técnico cada frame
        self.update_log(t_sim, dt, no2_max, no2_mean, u_max, v_max, 
                       k_mean, eps_mean, nu_t_max, cfl, nveh)
        
    def update_plots(self):
        """Actualizar todas las gráficas"""
        t = list(self.time_history)
        
        # NO2
        self.ax_no2.clear()
        self.ax_no2.plot(t, list(self.no2_max_history), 'r-', label='Máximo', linewidth=2)
        self.ax_no2.plot(t, list(self.no2_mean_history), 'b-', label='Media', linewidth=2)
        self.ax_no2.set_title('NO₂ Concentración', fontweight='bold')
        self.ax_no2.set_xlabel('Tiempo (s)')
        self.ax_no2.set_ylabel('NO₂ (µg/m³)')
        self.ax_no2.legend(loc='upper right')
        self.ax_no2.grid(True, alpha=0.3)
        
        # Viento
        self.ax_wind.clear()
        self.ax_wind.plot(t, list(self.u_max_history), 'g-', label='U max', linewidth=2)
        self.ax_wind.plot(t, list(self.v_max_history), 'm-', label='V max', linewidth=2)
        self.ax_wind.set_title('Velocidad Viento', fontweight='bold')
        self.ax_wind.set_xlabel('Tiempo (s)')
        self.ax_wind.set_ylabel('Velocidad (m/s)')
        self.ax_wind.legend(loc='upper right')
        self.ax_wind.grid(True, alpha=0.3)
        
        # Turbulencia k
        self.ax_turb.clear()
        self.ax_turb.plot(t, list(self.k_mean_history), 'c-', linewidth=2)
        self.ax_turb.set_title('Turbulencia k (media)', fontweight='bold')
        self.ax_turb.set_xlabel('Tiempo (s)')
        self.ax_turb.set_ylabel('k (m²/s²)')
        self.ax_turb.grid(True, alpha=0.3)
        
        # Viscosidad turbulenta
        self.ax_nut.clear()
        self.ax_nut.plot(t, list(self.nu_t_max_history), 'orange', linewidth=2)
        self.ax_nut.set_title('Viscosidad Turbulenta (máx)', fontweight='bold')
        self.ax_nut.set_xlabel('Tiempo (s)')
        self.ax_nut.set_ylabel('νₜ (m²/s)')
        self.ax_nut.grid(True, alpha=0.3)
        
        # Timestep y CFL
        self.ax_dt.clear()
        ax2 = self.ax_dt.twinx()
        self.ax_dt.plot(t, list(self.dt_history), 'b-', label='dt', linewidth=2)
        ax2.plot(t, list(self.cfl_history), 'r-', label='CFL', linewidth=2)
        self.ax_dt.set_title('Timestep & CFL', fontweight='bold')
        self.ax_dt.set_xlabel('Tiempo (s)')
        self.ax_dt.set_ylabel('dt (s)', color='b')
        ax2.set_ylabel('CFL', color='r')
        self.ax_dt.tick_params(axis='y', labelcolor='b')
        ax2.tick_params(axis='y', labelcolor='r')
        self.ax_dt.grid(True, alpha=0.3)
        
        # Vehículos
        self.ax_veh.clear()
        self.ax_veh.plot(t, list(self.nveh_history), 'purple', linewidth=2)
        self.ax_veh.fill_between(t, 0, list(self.nveh_history), alpha=0.3, color='purple')
        self.ax_veh.set_title('Vehículos Activos', fontweight='bold')
        self.ax_veh.set_xlabel('Tiempo (s)')
        self.ax_veh.set_ylabel('N vehículos')
        self.ax_veh.grid(True, alpha=0.3)
        
        plt.pause(0.001)
        
    def update_log(self, t_sim, dt, no2_max, no2_mean, u_max, v_max, 
                   k_mean, eps_mean, nu_t_max, cfl, nveh):
        """Actualizar log técnico"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        fps = self.frame_count / elapsed if elapsed > 0 else 0
        
        log_lines = [
            f"═══════════════════════════════════════════════════════════════════════",
            f"FRAME: {self.frame_count:5d} | t_sim: {t_sim:7.2f}s | dt: {dt:.4f}s | FPS: {fps:.1f}",
            f"───────────────────────────────────────────────────────────────────────",
            f"CONTAMINACIÓN:",
            f"  NO₂ máx:  {no2_max:7.2f} µg/m³  |  NO₂ medio: {no2_mean:7.2f} µg/m³",
            f"",
            f"FLUJO:",
            f"  U máx:    {u_max:7.3f} m/s     |  V máx:     {v_max:7.3f} m/s",
            f"  CFL:      {cfl:7.4f}           |  Vehículos: {nveh:3d}",
            f"",
            f"TURBULENCIA:",
            f"  k medio:  {k_mean:7.5f} m²/s²  |  ε medio:   {eps_mean:.6f} s⁻¹",
            f"  νₜ máx:   {nu_t_max:7.4f} m²/s  |  DES:       ACTIVO",
            f"═══════════════════════════════════════════════════════════════════════",
        ]
        
        self.log_text.set_text('\n'.join(log_lines))
        
        # También imprimir en consola
        if self.frame_count % 10 == 0:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Frame {self.frame_count}")
            print(f"  t={t_sim:.1f}s | NO₂={no2_max:.1f} µg/m³ | CFL={cfl:.3f} | νₜ={nu_t_max:.3f}")
            
    def close(self):
        """Cerrar dashboard"""
        plt.ioff()
        plt.close(self.fig)
