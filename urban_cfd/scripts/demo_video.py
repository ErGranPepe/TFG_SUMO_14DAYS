#!/usr/bin/env python3
"""
Demo del simulador CFD urbano que genera video MP4
Muestra penachos de contaminación y vehículos en movimiento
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

# Configuración
CENTER = (40.3316, -3.8752)  # Móstoles
DIST = 500.0
RES = 2.5
N_VEH = 10
STEPS = 200
OUTPUT_VIDEO = "simulacion_cfd_urbano.mp4"

def main():
    print("Simulador CFD Urbano - TFG")
    print("=" * 40)
    print("Descargando mapa de OpenStreetMap...")
    
    # Descargar red vial
    ox.settings.use_cache = True
    ox.settings.cache_folder = "../../osm_cache"
    
    G_ll = ox.graph_from_point(CENTER, dist=DIST, network_type="drive")
    G = ox.project_graph(G_ll, to_crs="EPSG:25830")
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(G)
    
    # Crear dominio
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
        print("Edificios descargados")
    except:
        buildings_geom = None
        print("WARN: No se pudieron descargar edificios")
    
    # Crear vehículos con rutas realistas
    vehicles = []
    nodes_list = list(G.nodes())
    
    print("Creando vehiculos...")
    for i in range(N_VEH):
        attempts = 0
        while attempts < 20:  # Máximo 20 intentos
            start = np.random.choice(nodes_list)
            end = np.random.choice(nodes_list)
            
            try:
                path = nx.shortest_path(G, start, end, weight='length')
                if len(path) > 3:  # Ruta mínima
                    # Convertir a coordenadas
                    coords = []
                    for node in path:
                        x, y = G.nodes[node]['x'], G.nodes[node]['y']
                        coords.append([x, y])
                    
                    vehicles.append({
                        'id': i,
                        'path': np.array(coords),
                        'position': 0.0,
                        'speed': np.random.uniform(8, 20),  # m/s (30-70 km/h)
                        'emissions': np.random.uniform(80, 200),  # μg/s
                        'color': plt.cm.Set3(i / N_VEH)
                    })
                    break
            except:
                pass
            attempts += 1
    
    print(f"Creados {len(vehicles)} vehiculos")
    
    # Campos CFD simplificados
    concentration = np.zeros((H, W))
    wind_u = np.full((H, W), 2.0)  # Viento oeste 2 m/s
    wind_v = np.full((H, W), 0.5)  # Componente norte
    
    # Configurar visualización de alta calidad
    plt.style.use('dark_background')
    fig, ax = plt.subplots(figsize=(14, 12))
    fig.patch.set_facecolor('black')
    
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_aspect('equal')
    ax.set_title('Simulador CFD Urbano - Calidad del Aire NO₂', 
                fontsize=16, color='white', pad=20)
    ax.set_facecolor('black')
    
    # Mostrar calles
    edges_gdf.plot(ax=ax, color='#404040', linewidth=0.8, alpha=0.8)
    
    # Mostrar edificios
    if buildings_geom:
        import geopandas as gpd
        gdf_buildings = gpd.GeoDataFrame(geometry=[buildings_geom], crs=edges_gdf.crs)
        gdf_buildings.plot(ax=ax, color='#606060', alpha=0.7, edgecolor='#808080', linewidth=0.5)
    
    # Mapa de concentración con colormap mejorado
    extent = (minx, maxx, miny, maxy)
    im = ax.imshow(concentration, origin='upper', extent=extent, 
                   cmap='hot', alpha=0.8, vmin=0, vmax=50,
                   interpolation='bilinear')
    
    # Colorbar elegante
    cbar = plt.colorbar(im, ax=ax, label='Concentración NO₂ [μg/m³]', 
                       shrink=0.8, pad=0.02)
    cbar.ax.tick_params(colors='white')
    cbar.set_label('Concentración NO₂ [μg/m³]', color='white')
    
    # Puntos de vehículos
    veh_plot, = ax.plot([], [], 'o', markersize=10, markeredgecolor='white', 
                       markeredgewidth=2, label='Vehículos')
    
    # Campo de viento (vectores)
    x_wind = np.linspace(minx, maxx, 15)
    y_wind = np.linspace(miny, maxy, 15)
    X_wind, Y_wind = np.meshgrid(x_wind, y_wind)
    quiver = ax.quiver(X_wind, Y_wind, 
                      np.ones_like(X_wind) * 2, np.ones_like(Y_wind) * 0.5,
                      alpha=0.4, color='cyan', scale=50, width=0.003)
    
    # Texto de información
    info_text = ax.text(0.02, 0.98, '', transform=ax.transAxes, 
                       verticalalignment='top', fontsize=12, color='white',
                       bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.8))
    
    # Leyenda
    ax.text(0.02, 0.02, 'Viento: 2 m/s O -> E', transform=ax.transAxes,
           color='cyan', fontsize=10)
    
    def update(frame):
        nonlocal concentration
        
        # Dispersión por viento y difusión
        concentration = disperse_concentration(concentration, wind_u, wind_v, dt=0.2)
        
        # Decaimiento natural (deposición seca)
        concentration *= 0.995
        
        # Actualizar vehículos
        veh_x, veh_y, veh_colors = [], [], []
        
        for veh in vehicles:
            # Mover vehículo
            dt_veh = 0.15  # segundos por frame
            veh['position'] += veh['speed'] * dt_veh / 10.0  # Normalizado
            
            if veh['position'] >= len(veh['path']) - 1:
                veh['position'] = 0.0  # Reiniciar ruta
            
            # Interpolación de posición
            idx = int(veh['position'])
            frac = veh['position'] - idx
            
            if idx < len(veh['path']) - 1:
                pos = veh['path'][idx] * (1-frac) + veh['path'][idx+1] * frac
                x, y = pos[0], pos[1]
                
                veh_x.append(x)
                veh_y.append(y)
                veh_colors.append(veh['color'])
                
                # Añadir emisiones con penacho gaussiano
                add_emissions(concentration, x, y, veh['emissions'], 
                            minx, maxy, RES, W, H)
        
        # Actualizar visualización
        if veh_x:
            veh_plot.set_data(veh_x, veh_y)
            veh_plot.set_color('red')
        
        # Actualizar mapa de concentración
        im.set_data(concentration)
        vmax_dynamic = max(10, np.percentile(concentration, 98))
        im.set_clim(0, vmax_dynamic)
        
        # Estadísticas
        max_conc = np.max(concentration)
        mean_conc = np.mean(concentration[concentration > 1])
        total_mass = np.sum(concentration) * RES * RES / 1000  # kg
        
        # Información actualizada
        time_sim = frame * 0.15  # segundos simulados
        info_text.set_text(
            f'Tiempo: {time_sim:.1f}s\n'
            f'Vehiculos: {len(veh_x)}\n'
            f'NO2 max: {max_conc:.1f} ug/m3\n'
            f'NO2 medio: {mean_conc:.1f} ug/m3\n'
            f'Masa total: {total_mass:.2f} kg'
        )
        
        return im, veh_plot, info_text
    
    # Ejecutar animación y guardar video
    print(f"Generando video: {OUTPUT_VIDEO}")
    print("Esto puede tardar unos minutos...")
    
    writer = animation.FFMpegWriter(fps=15, bitrate=8000, 
                                  extra_args=['-vcodec', 'libx264'])
    
    with writer.saving(fig, OUTPUT_VIDEO, dpi=150):
        for frame in range(STEPS):
            update(frame)
            writer.grab_frame()
            
            if frame % 20 == 0:
                progress = (frame / STEPS) * 100
                print(f"Progreso: {progress:.1f}% ({frame}/{STEPS} frames)")
    
    plt.close()
    print(f"Video guardado: {OUTPUT_VIDEO}")
    print("Simulacion completada!")

def disperse_concentration(conc, u, v, dt=0.1):
    """Dispersión simple por advección y difusión"""
    H, W = conc.shape
    
    # Advección simple (upwind)
    conc_new = conc.copy()
    
    for j in range(1, H-1):
        for i in range(1, W-1):
            # Advección por viento
            if u[j,i] > 0:  # Viento hacia este
                conc_new[j,i] -= dt * u[j,i] * (conc[j,i] - conc[j,i-1]) / 2.5
            else:  # Viento hacia oeste
                conc_new[j,i] -= dt * u[j,i] * (conc[j,i+1] - conc[j,i]) / 2.5
                
            if v[j,i] > 0:  # Viento hacia norte
                conc_new[j,i] -= dt * v[j,i] * (conc[j,i] - conc[j+1,i]) / 2.5
            else:  # Viento hacia sur
                conc_new[j,i] -= dt * v[j,i] * (conc[j-1,i] - conc[j,i]) / 2.5
    
    # Difusión turbulenta
    diff_coeff = 2.0  # m²/s
    for j in range(1, H-1):
        for i in range(1, W-1):
            laplacian = (conc[j+1,i] + conc[j-1,i] + conc[j,i+1] + conc[j,i-1] - 4*conc[j,i]) / (2.5**2)
            conc_new[j,i] += dt * diff_coeff * laplacian
    
    return np.maximum(conc_new, 0)

def add_emissions(conc, x, y, emission_rate, minx, maxy, res, W, H):
    """Añadir emisiones con penacho gaussiano"""
    # Convertir coordenadas mundo a índices
    i = int((x - minx) / res)
    j = int((maxy - y) / res)
    
    if not (0 <= i < W and 0 <= j < H):
        return
    
    # Penacho gaussiano
    sigma = 3.0  # celdas
    emission_per_cell = emission_rate * 0.02  # dt efectivo
    
    for di in range(-6, 7):
        for dj in range(-6, 7):
            ii, jj = i + di, j + dj
            if 0 <= ii < W and 0 <= jj < H:
                dist2 = di*di + dj*dj
                weight = np.exp(-dist2 / (2 * sigma*sigma))
                conc[jj, ii] += emission_per_cell * weight

if __name__ == "__main__":
    main()