#!/usr/bin/env python3
"""
Demo del simulador CFD urbano que genera imágenes estáticas
Muestra penachos de contaminación y vehículos en movimiento
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import PowerNorm
import osmnx as ox
import networkx as nx
from shapely.geometry import box
import warnings
warnings.filterwarnings("ignore")

# Configuración
CENTER = (40.3316, -3.8752)  # Móstoles
DIST = 400.0
RES = 3.0
N_VEH = 8
STEPS = 5  # Solo 5 imágenes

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
        while attempts < 20:
            start = np.random.choice(nodes_list)
            end = np.random.choice(nodes_list)
            
            try:
                path = nx.shortest_path(G, start, end, weight='length')
                if len(path) > 3:
                    coords = []
                    for node in path:
                        x, y = G.nodes[node]['x'], G.nodes[node]['y']
                        coords.append([x, y])
                    
                    vehicles.append({
                        'id': i,
                        'path': np.array(coords),
                        'position': 0.0,
                        'speed': np.random.uniform(8, 20),
                        'emissions': np.random.uniform(80, 200),
                    })
                    break
            except:
                pass
            attempts += 1
    
    print(f"Creados {len(vehicles)} vehiculos")
    
    # Campos CFD
    concentration = np.zeros((H, W))
    
    # Generar imágenes
    for step in range(STEPS):
        print(f"Generando imagen {step+1}/{STEPS}...")
        
        # Configurar visualización
        plt.style.use('dark_background')
        fig, ax = plt.subplots(figsize=(14, 12))
        fig.patch.set_facecolor('black')
        
        ax.set_xlim(minx, maxx)
        ax.set_ylim(miny, maxy)
        ax.set_aspect('equal')
        ax.set_title(f'Simulador CFD Urbano - Paso {step+1}', 
                    fontsize=16, color='white', pad=20)
        ax.set_facecolor('black')
        
        # Mostrar calles
        edges_gdf.plot(ax=ax, color='#404040', linewidth=0.8, alpha=0.8)
        
        # Mostrar edificios
        if buildings_geom:
            import geopandas as gpd
            gdf_buildings = gpd.GeoDataFrame(geometry=[buildings_geom], crs=edges_gdf.crs)
            gdf_buildings.plot(ax=ax, color='#606060', alpha=0.7, edgecolor='#808080', linewidth=0.5)
        
        # Simular dispersión
        concentration = disperse_concentration(concentration)
        concentration *= 0.98  # Decaimiento
        
        # Actualizar vehículos y añadir emisiones
        veh_x, veh_y = [], []
        
        for veh in vehicles:
            # Mover vehículo
            veh['position'] += veh['speed'] * 2.0  # Avance por paso
            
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
                add_emissions(concentration, x, y, veh['emissions'], 
                            minx, maxy, RES, W, H)
        
        # Mapa de concentración
        extent = (minx, maxx, miny, maxy)
        im = ax.imshow(concentration, origin='upper', extent=extent, 
                       cmap='hot', alpha=0.8, vmin=0, vmax=max(50, np.max(concentration)),
                       interpolation='bilinear')
        
        # Colorbar
        cbar = plt.colorbar(im, ax=ax, label='Concentracion NO2 [ug/m3]', 
                           shrink=0.8, pad=0.02)
        cbar.ax.tick_params(colors='white')
        cbar.set_label('Concentracion NO2 [ug/m3]', color='white')
        
        # Vehículos
        if veh_x:
            ax.plot(veh_x, veh_y, 'ro', markersize=12, markeredgecolor='white', 
                   markeredgewidth=2, label='Vehiculos')
        
        # Campo de viento
        x_wind = np.linspace(minx, maxx, 12)
        y_wind = np.linspace(miny, maxy, 12)
        X_wind, Y_wind = np.meshgrid(x_wind, y_wind)
        ax.quiver(X_wind, Y_wind, 
                 np.ones_like(X_wind) * 2, np.ones_like(Y_wind) * 0.5,
                 alpha=0.4, color='cyan', scale=50, width=0.003)
        
        # Información
        max_conc = np.max(concentration)
        mean_conc = np.mean(concentration[concentration > 1])
        total_mass = np.sum(concentration) * RES * RES / 1000
        
        info_text = f'Tiempo: {step*3:.1f}s\\nVehiculos: {len(veh_x)}\\nNO2 max: {max_conc:.1f} ug/m3\\nNO2 medio: {mean_conc:.1f} ug/m3\\nMasa total: {total_mass:.2f} kg'
        
        ax.text(0.02, 0.98, info_text, transform=ax.transAxes, 
               verticalalignment='top', fontsize=12, color='white',
               bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.8))
        
        ax.text(0.02, 0.02, 'Viento: 2 m/s O -> E', transform=ax.transAxes,
               color='cyan', fontsize=10)
        
        # Guardar imagen
        filename = f'simulacion_cfd_paso_{step+1:02d}.png'
        plt.savefig(filename, dpi=150, bbox_inches='tight', facecolor='black')
        plt.close()
        
        print(f"Imagen guardada: {filename}")
    
    print("Simulacion completada!")
    print(f"Se generaron {STEPS} imagenes PNG")

def disperse_concentration(conc):
    """Dispersión simple por difusión"""
    H, W = conc.shape
    conc_new = conc.copy()
    
    # Difusión simple
    diff_coeff = 0.1
    for j in range(1, H-1):
        for i in range(1, W-1):
            laplacian = (conc[j+1,i] + conc[j-1,i] + conc[j,i+1] + conc[j,i-1] - 4*conc[j,i])
            conc_new[j,i] += diff_coeff * laplacian
    
    # Advección por viento (simple)
    wind_u, wind_v = 0.5, 0.1  # m/s
    for j in range(1, H-1):
        for i in range(1, W-1):
            if wind_u > 0:
                conc_new[j,i] -= wind_u * 0.1 * (conc[j,i] - conc[j,i-1])
            if wind_v > 0:
                conc_new[j,i] -= wind_v * 0.1 * (conc[j,i] - conc[j+1,i])
    
    return np.maximum(conc_new, 0)

def add_emissions(conc, x, y, emission_rate, minx, maxy, res, W, H):
    """Añadir emisiones con penacho gaussiano"""
    i = int((x - minx) / res)
    j = int((maxy - y) / res)
    
    if not (0 <= i < W and 0 <= j < H):
        return
    
    # Penacho gaussiano
    sigma = 4.0
    emission_total = emission_rate * 0.5  # Por paso
    
    for di in range(-8, 9):
        for dj in range(-8, 9):
            ii, jj = i + di, j + dj
            if 0 <= ii < W and 0 <= jj < H:
                dist2 = di*di + dj*dj
                weight = np.exp(-dist2 / (2 * sigma*sigma))
                conc[jj, ii] += emission_total * weight

if __name__ == "__main__":
    main()