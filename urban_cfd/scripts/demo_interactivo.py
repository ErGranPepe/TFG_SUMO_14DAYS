#!/usr/bin/env python3
"""
Demo interactivo del simulador CFD urbano
Muestra penachos de contaminación y vehículos en tiempo real
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.colors import PowerNorm
import osmnx as ox
import networkx as nx
from shapely.geometry import box
import warnings
warnings.filterwarnings("ignore")

# Configuración optimizada para visualización
CENTER = (40.3316, -3.8752)  # Móstoles
DIST = 350.0
RES = 4.0  # Resolución más gruesa para mejor rendimiento
N_VEH = 6
STEPS = 300  # Simulación más larga

def main():
    print("=== SIMULADOR CFD URBANO - TFG ===")
    print("Descargando mapa de OpenStreetMap...")
    
    # Configurar cache
    ox.settings.use_cache = True
    ox.settings.cache_folder = "../../osm_cache"
    
    # Descargar red vial
    G_ll = ox.graph_from_point(CENTER, dist=DIST, network_type="drive")
    G = ox.project_graph(G_ll, to_crs="EPSG:25830")
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(G)
    
    # Crear dominio computacional
    minx, miny, maxx, maxy = edges_gdf.total_bounds
    W = int((maxx-minx)/RES)
    H = int((maxy-miny)/RES)
    
    print(f"Dominio: {W}x{H} celdas @ {RES}m")
    print(f"Area: {(maxx-minx)/1000:.1f} x {(maxy-miny)/1000:.1f} km")
    
    # Descargar edificios
    poly_ll = box(*ox.graph_to_gdfs(G_ll)[1].total_bounds)
    try:
        buildings = ox.features_from_polygon(poly_ll, tags={"building": True}).to_crs(edges_gdf.crs)
        buildings_geom = buildings.geometry.unary_union
        print("Edificios descargados correctamente")
    except:
        buildings_geom = None
        print("ADVERTENCIA: No se pudieron descargar edificios")
    
    # Crear flota de vehículos
    vehicles = create_vehicle_fleet(G, N_VEH)
    print(f"Flota creada: {len(vehicles)} vehiculos")
    
    # Inicializar campos CFD
    concentration = np.zeros((H, W), dtype=np.float32)
    wind_u = np.full((H, W), 1.5, dtype=np.float32)  # Viento constante este
    wind_v = np.full((H, W), 0.3, dtype=np.float32)  # Componente norte
    
    # Configurar visualización interactiva
    plt.ion()  # Modo interactivo
    fig, ax = plt.subplots(figsize=(12, 10))
    fig.patch.set_facecolor('black')
    
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_aspect('equal')
    ax.set_title('Simulador CFD Urbano - Calidad del Aire NO₂', 
                fontsize=14, color='white', pad=15)
    ax.set_facecolor('black')
    
    # Elementos base del mapa
    setup_base_map(ax, edges_gdf, buildings_geom)
    
    # Elementos dinámicos
    extent = (minx, maxx, miny, maxy)
    im = ax.imshow(concentration, origin='upper', extent=extent, 
                   cmap='hot', alpha=0.8, vmin=0, vmax=30,
                   interpolation='bilinear')
    # Colorbar
    cbar = plt.colorbar(im, ax=ax, label='NO₂ [μg/m³]', shrink=0.8)
    cbar.ax.tick_params(colors='white')
    cbar.set_label('Concentración NO₂ [μg/m³]', color='white')
    
    # Vehículos
    veh_plot, = ax.plot([], [], 'ro', markersize=10, markeredgecolor='yellow', 
                       markeredgewidth=2, alpha=0.9, label='Vehículos')
    
    # Campo de viento
    wind_quiver = setup_wind_field(ax, minx, maxx, miny, maxy)
    
    # Panel de información
    info_panel = ax.text(0.02, 0.98, '', transform=ax.transAxes, 
                        verticalalignment='top', fontsize=11, color='white',
                        bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.8))
    
    ax.legend(loc='upper right')
    
    def animate(frame):
        nonlocal concentration
        
        # Física CFD simplificada
        concentration = update_cfd_physics(concentration, wind_u, wind_v)
        
        # Actualizar vehículos y emisiones
        veh_positions = update_vehicles_and_emissions(
            vehicles, concentration, minx, maxy, RES, W, H, frame)
        
        # Actualizar visualización
        update_visualization(im, veh_plot, info_panel, concentration, 
                           veh_positions, frame)
        
        return im, veh_plot, info_panel
    
    # Ejecutar animación
    print("Iniciando simulación interactiva...")
    print("Presiona Ctrl+C para detener")
    
    try:
        ani = animation.FuncAnimation(fig, animate, frames=STEPS, 
                                    interval=100, blit=False, repeat=True)
        plt.show()
        
        # Mantener la ventana abierta
        input("Presiona Enter para cerrar...")
        
    except KeyboardInterrupt:
        print("\\nSimulación detenida por el usuario")
    
    plt.close()
    print("Simulación completada")

def create_vehicle_fleet(G, n_vehicles):
    """Crear flota de vehículos con rutas realistas"""
    vehicles = []
    nodes_list = list(G.nodes())
    
    for i in range(n_vehicles):
        for attempt in range(30):  # Máximo 30 intentos por vehículo
            try:
                start = np.random.choice(nodes_list)
                end = np.random.choice(nodes_list)
                
                if start == end:
                    continue
                
                path = nx.shortest_path(G, start, end, weight='length')
                
                if len(path) >= 4:  # Ruta mínima de 4 nodos
                    coords = []
                    for node in path:
                        x, y = G.nodes[node]['x'], G.nodes[node]['y']
                        coords.append([x, y])
                    
                    vehicles.append({
                        'id': i,
                        'path': np.array(coords),
                        'position': np.random.uniform(0, 0.5),  # Posición inicial aleatoria
                        'speed': np.random.uniform(6, 18),  # 6-18 m/s (20-65 km/h)
                        'emissions': np.random.uniform(60, 180),  # μg/s
                        'color': plt.cm.tab10(i % 10)
                    })
                    break
                    
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue
    
    return vehicles

def setup_base_map(ax, edges_gdf, buildings_geom):
    """Configurar elementos base del mapa"""
    # Calles
    edges_gdf.plot(ax=ax, color='#505050', linewidth=1.0, alpha=0.8)
    
    # Edificios
    if buildings_geom:
        import geopandas as gpd
        gdf_buildings = gpd.GeoDataFrame(geometry=[buildings_geom], crs=edges_gdf.crs)
        gdf_buildings.plot(ax=ax, color='#707070', alpha=0.7, 
                          edgecolor='#909090', linewidth=0.5)

def setup_wind_field(ax, minx, maxx, miny, maxy):
    """Configurar visualización del campo de viento"""
    x_wind = np.linspace(minx, maxx, 10)
    y_wind = np.linspace(miny, maxy, 10)
    X_wind, Y_wind = np.meshgrid(x_wind, y_wind)
    
    quiver = ax.quiver(X_wind, Y_wind, 
                      np.ones_like(X_wind) * 1.5, 
                      np.ones_like(Y_wind) * 0.3,
                      alpha=0.4, color='cyan', scale=40, width=0.004)
    
    ax.text(0.02, 0.05, 'Viento: 1.5 m/s E, 0.3 m/s N', 
           transform=ax.transAxes, color='cyan', fontsize=9)
    
    return quiver

def update_cfd_physics(concentration, wind_u, wind_v, dt=0.1):
    """Actualizar física CFD simplificada"""
    H, W = concentration.shape
    conc_new = concentration.copy()
    
    # Advección por viento
    for j in range(1, H-1):
        for i in range(1, W-1):
            # Esquema upwind simple
            if wind_u[j,i] > 0:
                conc_new[j,i] -= dt * wind_u[j,i] * (concentration[j,i] - concentration[j,i-1]) / RES
            else:
                conc_new[j,i] -= dt * wind_u[j,i] * (concentration[j,i+1] - concentration[j,i]) / RES
                
            if wind_v[j,i] > 0:
                conc_new[j,i] -= dt * wind_v[j,i] * (concentration[j,i] - concentration[j+1,i]) / RES
            else:
                conc_new[j,i] -= dt * wind_v[j,i] * (concentration[j-1,i] - concentration[j,i]) / RES
    
    # Difusión turbulenta
    diff_coeff = 3.0  # m²/s
    for j in range(1, H-1):
        for i in range(1, W-1):
            laplacian = (concentration[j+1,i] + concentration[j-1,i] + 
                        concentration[j,i+1] + concentration[j,i-1] - 4*concentration[j,i]) / (RES**2)
            conc_new[j,i] += dt * diff_coeff * laplacian
    
    # Decaimiento (deposición seca)
    conc_new *= 0.997  # 0.3% por paso
    
    return np.maximum(conc_new, 0)

def update_vehicles_and_emissions(vehicles, concentration, minx, maxy, res, W, H, frame):
    """Actualizar posiciones de vehículos y añadir emisiones"""
    positions = []
    
    for veh in vehicles:
        # Mover vehículo
        dt_veh = 0.12  # segundos por frame
        veh['position'] += veh['speed'] * dt_veh / 8.0  # Factor de escala
        
        # Reiniciar ruta si llega al final
        if veh['position'] >= len(veh['path']) - 1:
            veh['position'] = 0.0
        
        # Calcular posición interpolada
        idx = int(veh['position'])
        frac = veh['position'] - idx
        
        if idx < len(veh['path']) - 1:
            pos = veh['path'][idx] * (1-frac) + veh['path'][idx+1] * frac
            x, y = pos[0], pos[1]
            
            positions.append((x, y))
            
            # Añadir emisiones con penacho realista
            add_vehicle_emissions(concentration, x, y, veh['emissions'], 
                                minx, maxy, res, W, H)
    
    return positions

def add_vehicle_emissions(concentration, x, y, emission_rate, minx, maxy, res, W, H):
    """Añadir emisiones de vehículo con penacho gaussiano"""
    # Convertir coordenadas mundo a índices de malla
    i = int((x - minx) / res)
    j = int((maxy - y) / res)
    
    if not (0 <= i < W and 0 <= j < H):
        return
    
    # Penacho gaussiano multi-escala
    emission_total = emission_rate * 0.02  # Factor de tiempo
    
    # Penacho principal (concentrado)
    sigma1 = 2.0
    for di in range(-4, 5):
        for dj in range(-4, 5):
            ii, jj = i + di, j + dj
            if 0 <= ii < W and 0 <= jj < H:
                dist2 = di*di + dj*dj
                weight = np.exp(-dist2 / (2 * sigma1*sigma1))
                concentration[jj, ii] += emission_total * 0.7 * weight
    
    # Penacho secundario (disperso)
    sigma2 = 4.0
    for di in range(-8, 9):
        for dj in range(-8, 9):
            ii, jj = i + di, j + dj
            if 0 <= ii < W and 0 <= jj < H:
                dist2 = di*di + dj*dj
                weight = np.exp(-dist2 / (2 * sigma2*sigma2))
                concentration[jj, ii] += emission_total * 0.3 * weight

def update_visualization(im, veh_plot, info_panel, concentration, positions, frame):
    """Actualizar elementos de visualización"""
    # Actualizar mapa de concentración
    im.set_data(concentration)
    
    # Escala dinámica del colormap
    max_conc = np.max(concentration)
    if max_conc > 0:
        vmax = max(15, min(max_conc * 1.2, 100))
        im.set_clim(0, vmax)
    
    # Actualizar posiciones de vehículos
    if positions:
        veh_x, veh_y = zip(*positions)
        veh_plot.set_data(veh_x, veh_y)
    else:
        veh_plot.set_data([], [])
    
    # Actualizar panel de información
    max_conc = np.max(concentration)
    mean_conc = np.mean(concentration[concentration > 0.1])
    total_mass = np.sum(concentration) * RES * RES / 1000  # kg
    time_sim = frame * 0.12  # segundos simulados
    
    info_text = (f'Tiempo: {time_sim:.1f}s\\n'
                f'Vehículos activos: {len(positions)}\\n'
                f'NO₂ máximo: {max_conc:.1f} μg/m³\\n'
                f'NO₂ promedio: {mean_conc:.1f} μg/m³\\n'
                f'Masa total: {total_mass:.3f} kg')
    
    info_panel.set_text(info_text)

if __name__ == "__main__":
    main()