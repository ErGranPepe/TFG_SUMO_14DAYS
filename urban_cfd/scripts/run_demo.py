#!/usr/bin/env python3
"""
Demo simplificado del simulador CFD urbano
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

# Configuración básica
CENTER = (40.3316, -3.8752)  # Móstoles
DIST = 400.0  # metros
RES = 3.0     # resolución de malla
N_VEH = 8     # número de vehículos
STEPS = 100   # pasos de simulación

def main():
    print("Descargando mapa de OpenStreetMap...")
    
    # Descargar red vial
    ox.settings.use_cache = True
    G_ll = ox.graph_from_point(CENTER, dist=DIST, network_type="drive")
    G = ox.project_graph(G_ll, to_crs="EPSG:25830")
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(G)
    
    # Crear dominio
    minx, miny, maxx, maxy = edges_gdf.total_bounds
    W = int((maxx-minx)/RES)
    H = int((maxy-miny)/RES)
    
    print(f"Dominio: {W}x{H} celdas @ {RES}m")
    
    # Descargar edificios
    poly_ll = box(*ox.graph_to_gdfs(G_ll)[1].total_bounds)
    try:
        buildings = ox.features_from_polygon(poly_ll, tags={"building": True}).to_crs(edges_gdf.crs)
        buildings_geom = buildings.geometry.unary_union
    except:
        buildings_geom = None
        print("No se pudieron descargar edificios")
    
    # Crear vehículos simples
    vehicles = []
    nodes_list = list(G.nodes())
    
    for i in range(N_VEH):
        # Ruta aleatoria simple
        start = np.random.choice(nodes_list)
        end = np.random.choice(nodes_list)
        
        try:
            path = nx.shortest_path(G, start, end, weight='length')
            if len(path) > 2:
                # Convertir a coordenadas
                coords = []
                for node in path:
                    x, y = G.nodes[node]['x'], G.nodes[node]['y']
                    coords.append([x, y])
                
                vehicles.append({
                    'path': np.array(coords),
                    'position': 0.0,
                    'speed': np.random.uniform(5, 15),  # m/s
                    'emissions': np.random.uniform(50, 150)  # μg/s
                })
        except:
            continue
    
    print(f"Creados {len(vehicles)} vehículos")
    
    # Campo de concentración
    concentration = np.zeros((H, W))
    
    # Configurar visualización
    fig, ax = plt.subplots(figsize=(12, 10))
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_aspect('equal')
    ax.set_title('Simulador CFD Urbano - Calidad del Aire')
    
    # Mostrar calles
    edges_gdf.plot(ax=ax, color='lightgray', linewidth=0.5, alpha=0.7)
    
    # Mostrar edificios
    if buildings_geom:
        import geopandas as gpd
        gdf_buildings = gpd.GeoDataFrame(geometry=[buildings_geom], crs=edges_gdf.crs)
        gdf_buildings.plot(ax=ax, color='gray', alpha=0.6)
    
    # Mapa de concentración
    extent = (minx, maxx, miny, maxy)
    im = ax.imshow(concentration, origin='upper', extent=extent, 
                   cmap='hot', alpha=0.7, vmin=0, vmax=100)
    
    # Colorbar
    cbar = plt.colorbar(im, ax=ax, label='NO₂ [μg/m³]')
    
    # Puntos de vehículos
    veh_plot, = ax.plot([], [], 'bo', markersize=8, label='Vehículos')
    
    # Texto de información
    info_text = ax.text(0.02, 0.98, '', transform=ax.transAxes, 
                       verticalalignment='top', fontsize=10,
                       bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    ax.legend()
    
    def update(frame):
        nonlocal concentration
        
        # Decaimiento natural
        concentration *= 0.98
        
        # Actualizar vehículos
        veh_x, veh_y = [], []
        
        for veh in vehicles:
            # Mover vehículo
            veh['position'] += veh['speed'] * 0.1  # dt = 0.1s
            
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
                
                # Añadir emisiones
                i = int((x - minx) / RES)
                j = int((maxy - y) / RES)
                
                if 0 <= i < W and 0 <= j < H:
                    # Penacho gaussiano simple
                    sigma = 2.0  # celdas
                    for di in range(-3, 4):
                        for dj in range(-3, 4):
                            ii, jj = i + di, j + dj
                            if 0 <= ii < W and 0 <= jj < H:
                                dist2 = di*di + dj*dj
                                emission = veh['emissions'] * np.exp(-dist2/(2*sigma*sigma))
                                concentration[jj, ii] += emission * 0.01
        
        # Actualizar visualización
        veh_plot.set_data(veh_x, veh_y)
        im.set_data(concentration)
        im.set_clim(0, np.max(concentration) if np.max(concentration) > 0 else 1)
        
        # Información
        max_conc = np.max(concentration)
        mean_conc = np.mean(concentration[concentration > 0]) if np.any(concentration > 0) else 0
        
        info_text.set_text(f'Paso: {frame}\n'
                          f'Vehículos: {len(veh_x)}\n'
                          f'NO₂ máx: {max_conc:.1f} μg/m³\n'
                          f'NO₂ medio: {mean_conc:.1f} μg/m³')
        
        return im, veh_plot, info_text
    
    # Ejecutar animación
    print("Iniciando simulación...")
    ani = animation.FuncAnimation(fig, update, frames=STEPS, 
                                interval=100, blit=False, repeat=True)
    
    plt.tight_layout()
    plt.show()
    
    print("Simulación completada")

if __name__ == "__main__":
    main()