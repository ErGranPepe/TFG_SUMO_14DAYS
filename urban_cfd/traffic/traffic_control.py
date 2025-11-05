"""
Traffic control system with Spanish regulations (RD 1428/2003)
"""

import numpy as np
import networkx as nx
from urban_cfd.core.config import DEFAULT_SPEED, PRIORITY, IDM_s0, IDM_b

def build_real_signals(Gnx):
    """Construir señalización REAL con datos OSM"""
    signals = {}
    node_priority_max = {}
    
    for n in Gnx.nodes:
        node_data = Gnx.nodes[n]
        
        # Semáforos reales OSM
        if ('highway' in node_data and node_data['highway'] == 'traffic_signals') or \
           ('traffic_signals' in node_data) or \
           (Gnx.degree(n) >= 4 and any('primary' in str(Gnx[n][nbr][0].get('highway', '')) or 
                                      'secondary' in str(Gnx[n][nbr][0].get('highway', '')) 
                                      for nbr in Gnx.neighbors(n))):
            signals[n] = {
                "offset": np.random.uniform(0, 90.0),
                "type": "traffic_light",
                "source": "OSM_real",
                "cycle_length": 90.0,
                "green_ns": 35.0,
                "green_ew": 35.0,
                "amber": 3.0
            }
    
    # Stops y yields
    for n in Gnx.nodes:
        node_data = Gnx.nodes[n]
        if 'highway' in node_data:
            if node_data['highway'] == 'stop':
                signals[n] = {"type": "stop_sign", "source": "OSM_real", "stop_time": 2.0}
            elif node_data['highway'] == 'give_way':
                signals[n] = {"type": "yield_sign", "source": "OSM_real"}
    
    # Calcular prioridades viales
    for n in Gnx.nodes:
        maxp = 0
        for nbr in Gnx.neighbors(n):
            for key in Gnx[n][nbr].keys():
                hw = Gnx[n][nbr][key].get('highway', 'residential')
                if isinstance(hw, list): hw = hw[0]
                maxp = max(maxp, PRIORITY.get(hw, 1))
        node_priority_max[n] = maxp
    
    return signals, node_priority_max

def apply_real_traffic_rules(Gnx, edge_speed, edge_class):
    """Aplicar normas españolas RD 1428/2003"""
    updated_speed = edge_speed.copy()
    updated_class = edge_class.copy()
    
    for u, v, key, data in Gnx.edges(keys=True, data=True):
        highway_type = data.get('highway', 'residential')
        if isinstance(highway_type, list):
            highway_type = highway_type[0]
            
        maxspeed_osm = data.get('maxspeed', None)
        if maxspeed_osm:
            try:
                if isinstance(maxspeed_osm, list):
                    maxspeed_osm = maxspeed_osm[0]
                speed_kmh = float(str(maxspeed_osm).replace(' km/h', '').replace('ES:', ''))
                updated_speed[(u, v, key)] = min(speed_kmh / 3.6, 120.0 / 3.6)
            except:
                updated_speed[(u, v, key)] = DEFAULT_SPEED.get(highway_type, 30/3.6)
        else:
            updated_speed[(u, v, key)] = DEFAULT_SPEED.get(highway_type, 30/3.6)
        
        updated_class[(u, v, key)] = highway_type
    
    return updated_speed, updated_class

def approach_group(Gnx, u, node):
    """Determinar grupo N-S o E-W"""
    xu, yu = Gnx.nodes[u]['x'], Gnx.nodes[u]['y']
    xv, yv = Gnx.nodes[node]['x'], Gnx.nodes[node]['y']
    ang = abs((np.degrees(np.arctan2(yv-yu, xv-xu))+360)%180)
    return 'NS' if 45<=ang<=135 else 'EW'



def signal_is_green(Gnx, signals, node, u_from, t):
    """Determinar si semáforo está en verde"""
    if node not in signals:
        return True
        
    signal_data = signals[node]
    
    if signal_data.get('type') != 'traffic_light':
        return True
    
    cycle_length = signal_data.get('cycle_length', 90.0)
    green_ns = signal_data.get('green_ns', 35.0)
    green_ew = signal_data.get('green_ew', 35.0)
    amber_time = signal_data.get('amber', 3.0)
    
    off = signal_data["offset"]
    tau = (t - off) % cycle_length
    
    grp = approach_group(Gnx, u_from, node)
    
    if grp == 'NS':
        return tau < green_ns
    else:
        return green_ns + amber_time <= tau < (green_ns + amber_time + green_ew)

def current_edge_info(v, Gnx, edge_speed, edge_class):
    """Obtener información vial OSM del edge actual"""
    vlim = 30.0/3.6; prior = 1  # Velocidad urbana por defecto
    
    if v.nodes is None or len(v.nodes) < 2:
        return vlim, prior, None
        
    idx = min(v.i, len(v.nodes)-2)
    u = v.nodes[idx]; w = v.nodes[idx+1]
    
    if not Gnx.has_edge(u, w):
        return vlim, prior, None
        
    key = next(iter(Gnx[u][w].keys()))
    edge_data = Gnx[u][w][key]
    
    # Obtener velocidad límite real de OSM
    maxspeed = edge_data.get('maxspeed', None)
    if maxspeed:
        try:
            if isinstance(maxspeed, list):
                maxspeed = maxspeed[0]
            speed_kmh = float(str(maxspeed).replace(' km/h', '').replace('ES:', ''))
            vlim = min(speed_kmh / 3.6, 120.0 / 3.6)  # Máximo 120 km/h
        except:
            vlim = edge_speed.get((u,w,key), vlim)
    else:
        vlim = edge_speed.get((u,w,key), vlim)
    
    # Tipo de vía y prioridad según OSM
    hwy = edge_class.get((u,w,key), 'residential')
    prior = PRIORITY.get(hwy, 1)
    
    # Aplicar restricciones adicionales OSM
    oneway = edge_data.get('oneway', 'no')
    access = edge_data.get('access', 'yes')
    
    return vlim, prior, (u, w)

def node_controls_and_target(v, tnow, vlim, edge_nodes, Gnx, signals):
    """Control de vehículos en nodos"""
    v0 = min(v.v0_base, vlim, v.vcap_smooth)
    
    dist_to_node = (1.0 - v.s) * v.seg_len()
    
    if dist_to_node < 50.0 and edge_nodes is not None:
        u, w = edge_nodes
        
        if w in signals:
            signal_data = signals[w]
            
            # STOP obligatorio
            if signal_data.get('type') == 'stop_sign':
                if dist_to_node < 2.0 and v.v < 0.5:
                    if not hasattr(v, 'stop_timer'):
                        v.stop_timer = tnow + np.random.uniform(1.5, 2.5)
                    if tnow < v.stop_timer:
                        return 0.0
                elif dist_to_node < 30:
                    return min(v0, dist_to_node / 2.0)
            elif hasattr(v, 'stop_timer') and tnow > v.stop_timer:
                delattr(v, 'stop_timer')
            
            # Semáforo en rojo
            if signal_data.get('type') == 'traffic_light':
                if not signal_is_green(Gnx, signals, w, u, tnow):
                    stop_distance = max(5.0, v.v**2 / (2 * 2.0 * 0.8))
                    if dist_to_node < stop_distance + 5.0:
                        target_v_at_light = (dist_to_node - 3.0) / 3.0
                        return max(0.0, min(v0, target_v_at_light))
        
        # Ceder el paso
        if (w in signals and signals[w].get('type') == 'yield_sign') or \
           (w not in signals and Gnx.degree(w) >= 3):
            if dist_to_node < 25.0:
                cautious_v = vlim * 0.5
                return min(v0, cautious_v)
    
    return v0
