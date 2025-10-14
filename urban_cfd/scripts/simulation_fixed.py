#!/usr/bin/env python3
"""
Simulador CFD urbano simplificado y funcional
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.colors import PowerNorm
import osmnx as ox
import networkx as nx
from shapely.geometry import box
import argparse
import warnings
warnings.filterwarnings("ignore")

# Configuración básica
DEF_CENTER = (40.3316, -3.8752)  # Móstoles
DEF_DIST = 400.0
DEF_RES = 3.0
DEF_STEPS = 100
DEF_NVEH = 8
DEF_WIND = 1.5
DEF_DIR = 270

def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--steps', type=int, default=DEF_STEPS)
    p.add_argument('--nveh', type=int, default=DEF_NVEH)
    p.add_argument('--wind', type=float, default=DEF_WIND)
    p.add_argument('--resolution', type=float, default=DEF_RES)
    p.add_argument('--duration', type=float, default=0.0)
    return p.parse_args()

def main():
    args = parse_args()
    
    print("Simulador CFD Urbano - TFG")
    print("Descargando mapa de OpenStreetMap...")
    
    # Descargar red vial
    ox.settings.use_cache = True
    ox.settings.cache_folder = "../../osm_cache"
    
    G_ll = ox.graph_from_point(DEF_CENTER, dist=DEF_DIST, network_type="drive")
    G = ox.project_graph(G_ll, to_crs="EPSG:25830")
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(G)
    
    # Crear dominio
    minx, miny, maxx, maxy = edges_gdf.total_bounds
    RES = args.resolution
    W = int((maxx-minx)/RES)
    H = int((maxy-miny)/RES)
    
    print(f"Dominio: {W}x{H} celdas @ {RES}m")
    
    # Descargar edificios
    poly_ll = box(*ox.graph_to_gdfs(G_ll)[1].total_bounds)
    try:
        buildings = ox.features_from_polygon(poly_ll, tags={"building": True}).to_crs(edges_gdf.crs)
        buildings_geom = buildings.geometry.unary_union
        print("Edificios descargados")
    except:
        buildings_geom = None
        print("No se pudieron descargar edificios")
    
    # Crear vehículos simples
    vehicles = []
    nodes_list = list(G.nodes())
    
    for i in range(args.nveh):
        for attempt in range(20):
            try:
                start = np.random.choice(nodes_list)
                end = np.random.choice(nodes_list)
                
                if start == end:
                    continue
                
                path = nx.shortest_path(G, start, end, weight='length')
                
                if len(path) >= 3:
                    coords = []
                    for node in path:
                        x, y = G.nodes[node]['x'], G.nodes[node]['y']
                        coords.append([x, y])
                    
                    vehicles.append({
                        'id': i,
                        'path': np.array(coords),
                        'position': np.random.uniform(0, 0.3),
                        'speed': np.random.uniform(8, 20),
                        'emissions': np.random.uniform(80, 200)
                    })
                    break
                    
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue
    
    print(f"Creados {len(vehicles)} vehículos")
    
    # Campo de concentración
    concentration = np.zeros((H, W))
    
    # Configurar visualización
    fig, ax = plt.subplots(figsize=(12, 10))
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_aspect('equal')
    ax.set_title('Simulador CFD Urbano - NO₂')
    ax.set_facecolor('black')
    
    # Mostrar calles
    edges_gdf.plot(ax=ax, color='gray', linewidth=0.5, alpha=0.7)
    
    # Mostrar edificios
    if buildings_geom:
        import geopandas as gpd
        gdf_buildings = gpd.GeoDataFrame(geometry=[buildings_geom], crs=edges_gdf.crs)
        gdf_buildings.plot(ax=ax, color='darkgray', alpha=0.6)
    
    # Mapa de concentración
    extent = (minx, maxx, miny, maxy)
    im = ax.imshow(concentration, origin='upper', extent=extent, 
                   cmap='hot', alpha=0.8, vmin=0, vmax=50)
    
    # Colorbar
    cbar = plt.colorbar(im, ax=ax, label='NO₂ [μg/m³]')
    
    # Vehículos
    veh_plot, = ax.plot([], [], 'bo', markersize=8, label='Vehículos')
    
    # Información
    info_text = ax.text(0.02, 0.98, '', transform=ax.transAxes, 
                       verticalalignment='top', fontsize=10, color='white',
                       bbox=dict(boxstyle='round', facecolor='black', alpha=0.8))
    
    def update(frame):
        nonlocal concentration
        
        # Dispersión simple
        concentration *= 0.98  # Decaimiento
        
        # Difusión
        if frame > 0:
            concentration[1:-1, 1:-1] += 0.1 * (
                concentration[:-2, 1:-1] + concentration[2:, 1:-1] +
                concentration[1:-1, :-2] + concentration[1:-1, 2:] -
                4 * concentration[1:-1, 1:-1]
            )
        
        # Actualizar vehículos
        veh_x, veh_y = [], []
        
        for veh in vehicles:
            # Mover vehículo
            veh['position'] += veh['speed'] * 0.01
            
            if veh['position'] >= len(veh['path']) - 1:
                veh['position'] = 0.0
            
            # Posición interpolada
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
                    # Penacho gaussiano
                    sigma = 3.0
                    for di in range(-4, 5):
                        for dj in range(-4, 5):
                            ii, jj = i + di, j + dj
                            if 0 <= ii < W and 0 <= jj < H:
                                dist2 = di*di + dj*dj
                                emission = veh['emissions'] * np.exp(-dist2/(2*sigma*sigma))
                                concentration[jj, ii] += emission * 0.001
        
        # Actualizar visualización
        veh_plot.set_data(veh_x, veh_y)
        im.set_data(concentration)
        
        # Escala dinámica
        max_conc = np.max(concentration)
        if max_conc > 0:
            im.set_clim(0, max(max_conc, 10))
        
        # Información
        mean_conc = np.mean(concentration[concentration > 0])
        info_text.set_text(f'Frame: {frame}\nVehículos: {len(veh_x)}\n'
                          f'NO₂ máx: {max_conc:.1f} μg/m³\n'
                          f'NO₂ medio: {mean_conc:.1f} μg/m³')
        
        return im, veh_plot, info_text
    
    # Ejecutar animación
    steps = args.steps if args.duration == 0 else int(args.duration * 2)
    print(f"Iniciando simulación: {steps} pasos")
    
    ani = animation.FuncAnimation(fig, update, frames=steps, 
                                interval=100, blit=False, repeat=False)
    plt.show()
    
    print("Simulación completada")

if __name__ == "__main__":
    main()