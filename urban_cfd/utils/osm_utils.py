"""
OpenStreetMap utilities for building road networks and obstacles.
"""

import numpy as np
import osmnx as ox
import networkx as nx
from shapely.geometry import box, Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.errors import TopologicalError
from rasterio import features
from rasterio.transform import from_origin
from urban_cfd.core.config import DEFAULT_SPEED, PRIORITY

def parse_height(h_val, default=12.0):
    """Parsea de forma robusta el valor de altura de OSM."""
    if h_val is None or (isinstance(h_val, float) and np.isnan(h_val)):
        return default
    if isinstance(h_val, (int, float)):
        return float(h_val)
    if isinstance(h_val, str):
        try:
            return float(h_val.lower().replace('m', '').strip())
        except ValueError:
            return default
    return default

def build_osm(center_lat, center_lon, dist_m, res_m):
    ox.settings.use_cache    = True
    ox.settings.cache_folder = "./osm_cache"
    print("Descargando OSM...")
    G_ll = ox.graph_from_point((center_lat, center_lon), dist=dist_m, network_type="drive")
    G    = ox.project_graph(G_ll, to_crs="EPSG:25830")
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(G)
    minx, miny, maxx, maxy = edges_gdf.total_bounds
    W = int(np.ceil((maxx-minx)/res_m)); H = int(np.ceil((maxy-miny)/res_m))
    if W<20 or H<20: raise SystemExit("Dominio pequeño. Sube DIST o baja RES.")
    print(f"Malla: {W}x{H} @ {res_m} m")

    # edificios -> obstáculos (mejorado: intenta extraer alturas para z0/Brinkman)
    poly_ll  = box(*ox.graph_to_gdfs(G_ll)[1].total_bounds)
    feats_ll = ox.features_from_polygon(poly_ll, tags={"building": True}).to_crs(edges_gdf.crs)
    geoms = []
    heights = []  # Para rasterizar alturas
    for idx, row in feats_ll.iterrows():
        g = row.geometry
        h_raw = row.get('height', None)
        if g is None or g.is_empty: continue
        if not isinstance(g,(Polygon,MultiPolygon)): continue
        try:
            gg = g.buffer(0)
            if isinstance(gg,(Polygon,MultiPolygon)):
                geoms.append(gg)
                heights.append(parse_height(h_raw, default=12.0))
        except TopologicalError:
            continue
    domain = box(minx, miny, maxx, maxy)
    buildings_geom = unary_union(geoms).intersection(domain) if geoms else Polygon()

    aff = from_origin(minx, maxy, res_m, res_m)
    shapes = []
    if isinstance(buildings_geom, Polygon):
        shapes=[(buildings_geom,1)]
    elif isinstance(buildings_geom, MultiPolygon):
        shapes=[(p,1) for p in buildings_geom.geoms]

    obstacles = features.rasterize(
        shapes=shapes, out_shape=(H,W), transform=aff,
        fill=0, all_touched=True, dtype=np.uint8
    )

    # Rasterizar alturas (para modular Brinkman/H_mix)
    height_raster = np.full((H,W), 12.0, dtype=np.float32)  # Default
    if len(heights) > 0 and len(shapes) > 0:
        try:
            height_raster = features.rasterize(
                shapes=shapes, out_shape=(H,W), transform=aff,
                fill=12.0, all_touched=True, dtype=np.float32, default_value=12.0
            )
            # Asignar alturas promedios por polígono (simplificado)
            for shp, h in zip(shapes, heights):
                # Rasterizar individual, pero para simplicidad, usa uniform y modula global
                pass  # Por ahora, usa default; extender si OSM tiene heights
        except:
            pass

    return G, nodes_gdf, edges_gdf, (minx, miny, maxx, maxy), obstacles, buildings_geom, height_raster

def parse_maxspeed(ms):
    if ms is None: return None
    if isinstance(ms,list): ms = ms[0]
    try:
        s = str(ms).replace(' km/h','')
        val = float(s)
        return max(10.0, min(120.0, val)) / 3.6
    except:
        return None

def prepare_network(G):
    largest_cc = max(nx.weakly_connected_components(G), key=len)
    Gnx = G.subgraph(largest_cc).copy()
    edge_speed = {}
    edge_class = {}
    for u,v,key,data in Gnx.edges(keys=True, data=True):
        hwy = data.get('highway', None)
        if isinstance(hwy,list): hwy=hwy[0]
        ms = parse_maxspeed(data.get('maxspeed', None))
        vdef = DEFAULT_SPEED.get(hwy, 30/3.6)
        edge_speed[(u,v,key)] = ms or vdef
        edge_class[(u,v,key)] = hwy or 'residential'
    return Gnx, edge_speed, edge_class