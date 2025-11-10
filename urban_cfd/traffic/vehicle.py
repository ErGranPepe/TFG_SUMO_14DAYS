"""
Vehicle dynamics and traffic simulation module.
"""

import numpy as np
import networkx as nx
from math import cos, sin, radians, pi, sqrt
from urban_cfd.core.config import IDM_a, IDM_b, IDM_T, IDM_s0, TURN_PENALTY, A_LAT_MAX, STOP_PROB, STOP_TMEAN

def resample_polyline(P, ds=2.0):
    if len(P)<2: return P
    d = np.r_[0, np.cumsum(np.hypot(np.diff(P[:,0]), np.diff(P[:,1])))]
    L = d[-1]
    if L<ds: return P
    s = np.arange(0, L+ds, ds)
    x = np.interp(s, d, P[:,0]); y = np.interp(s, d, P[:,1])
    return np.column_stack((x,y))

def edge_polyline(G, path):
    xs, ys = [], []
    for i in range(len(path)-1):
        u, v = path[i], path[i+1]
        # Buscar el edge en ambas direcciones para ser robusto
        if G.has_edge(u, v):
            data = G.get_edge_data(u, v)[0]
        else:
            data = G.get_edge_data(v, u)[0]
        geom = data.get('geometry', None)
        if geom is None:
            xs += [G.nodes[u]['x'], G.nodes[v]['x']]
            ys += [G.nodes[u]['y'], G.nodes[v]['y']]
        else:
            xg, yg = geom.xy
            xs += list(xg); ys += list(yg)
    P = np.column_stack((np.array(xs), np.array(ys)))
    keep=[0]
    for i in range(1,len(P)):
        if np.hypot(*(P[i]-P[i-1]))>1e-6: keep.append(i)
    return P[keep]

def polyline_cumlen(P):
    return np.r_[0.0, np.cumsum(np.hypot(np.diff(P[:,0]), np.diff(P[:,1])))]

def pick_node_inside(nodes_xy, bbox, rng):
    minx, miny, maxx, maxy = bbox
    while True:
        idx = rng.randint(0, len(nodes_xy)) if hasattr(rng, 'randint') else rng.integers(len(nodes_xy))
        nid,x,y = nodes_xy[idx]
        if (minx<=x<=maxx) and (miny<=y<=maxy): return nid

def make_route(Gnx, nodes_xy, bbox, rng):
    """Crear ruta REAL respetando dirección y normas OSM"""
    minx, miny, maxx, maxy = bbox
    w, h = maxx - minx, maxy - miny
    
    for _ in range(100):
        # Seleccionar nodos aleatorios de forma más distribuida
        o = pick_node_inside(nodes_xy, (minx, miny, maxx, maxy), rng)
        d = pick_node_inside(nodes_xy, (minx, miny, maxx, maxy), rng)
        
        if o == d:
            continue

        try:
            # Crear grafo dirigido respetando oneway
            G_directed = nx.DiGraph()
            for u, v, key, data in Gnx.edges(keys=True, data=True):
                oneway = data.get('oneway', 'no')
                highway = data.get('highway', 'residential')
                length = data.get('length', 100)
                
                # Solo calles válidas
                if highway in ['motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'service', 'living_street']:
                    if oneway == 'yes':
                        G_directed.add_edge(u, v, weight=length, highway=highway)
                    elif oneway == '-1' or oneway == 'reverse':
                        G_directed.add_edge(v, u, weight=length, highway=highway)
                    else:  # bidireccional
                        G_directed.add_edge(u, v, weight=length, highway=highway)
                        G_directed.add_edge(v, u, weight=length, highway=highway)
            
            # Ruta respetando dirección
            if G_directed.has_node(o) and G_directed.has_node(d):
                p = nx.shortest_path(G_directed, o, d, weight='weight')
                
                if len(p) >= 2:  # Ruta mínima
                    P = edge_polyline(Gnx, p)
                    P = resample_polyline(P, ds=3.0)
                    
                    if len(P) >= 3:
                        return P, p
                        
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            continue
            
    return None, None

def turn_angle(prev, curr, nxt):
    v1 = curr - prev; v2 = nxt - curr
    a1 = np.arctan2(v1[1], v1[0]); a2 = np.arctan2(v2[1], v2[0])
    return abs((a2 - a1 + pi) % (2*pi) - pi)

def curvature_radius(p0,p1,p2):
    x1,y1=p0; x2,y2=p1; x3,y3=p2
    a = x1*(y2-y3)-y1*(x2-x3)+x2*y3-x3*y2
    if abs(a) < 1e-6: return 1.0e9
    b = (x1*x1+y1*y1)*(y3-y2)+(x2*x2+y2*y2)*(y1-y3)+(x3*x3+y3*y3)*(y2-y1)
    c = (x1*x1+y1*y1)*(x2-x3)+(x2*x2+y2*y2)*(x3-x1)+(x3*x3+y3*y3)*(x1-x2)
    cx = -b/(2*a); cy = -c/(2*a)
    R = sqrt((x1-cx)**2+(y1-cy)**2)
    return max(R, 1.0)

class Vehicle:
    __slots__=("P","nodes","i","s","v","v0_base","st","st_left","rid",
               "cumlen","turn_timer","compliance","a_scale","b_scale","T","tau",
               "vlead_est","gap_est","vcap_smooth")
    
    def __init__(self,P,nodes,v0_base,rid,rng):
        self.P=P; self.nodes=nodes
        self.i=0; self.s=0.0; self.v=max(0.5, v0_base*0.5)  # Velocidad inicial más alta
        self.v0_base=v0_base
        self.st=False; self.st_left=0.0
        self.rid=rid
        self.cumlen=polyline_cumlen(P)
        self.turn_timer=0.0
        self.compliance=np.clip(rng.normal(1.0,0.08),0.8,1.25)
        self.a_scale=np.clip(rng.normal(1.0,0.2),0.6,1.6)
        self.b_scale=np.clip(rng.normal(1.0,0.2),0.6,1.6)
        self.T=np.clip(rng.normal(IDM_T,0.2),0.7,1.8)
        self.tau=np.clip(rng.normal(0.6,0.2),0.3,1.2)
        self.vlead_est=0.0; self.gap_est=20.0
        self.vcap_smooth = 50/3.6
        
    def seg_len(self):
        i=min(self.i,len(self.P)-2)
        p0,p1=self.P[i],self.P[i+1]
        return float(np.hypot(*(p1-p0)))
        
    def s_abs(self):
        i=min(self.i,len(self.P)-2)
        return float(self.cumlen[i] + self.s*self.seg_len())
        
    def pos_world(self):
        i=min(self.i,len(self.P)-2)
        p0,p1=self.P[i],self.P[i+1]
        return p0*(1-self.s)+p1*self.s
        
    def dist_ahead(self, leader):
        if leader is None or leader.rid!=self.rid: return 1e9
        return max(0.5, leader.s_abs() - self.s_abs())
        
    def advance(self, dt, leader=None, v0_target=None):
        if leader is not None:
            gap = self.dist_ahead(leader)
            # Estimación más simple y directa para evitar inestabilidades
            self.gap_est = gap
            self.vlead_est = leader.v
        else:
            self.gap_est = 1e9 # Sin líder, gap "infinito"
            self.vlead_est = self.v
        
        v0_target = self.v0_base if v0_target is None else v0_target
        v0_target *= self.compliance
        i = min(self.i, len(self.P)-2)
        if 0 < i < len(self.P)-1:
            R = curvature_radius(self.P[i-1], self.P[i], self.P[i+1])
            vcap = sqrt(max(A_LAT_MAX, 0.1)*max(R,1.0))
            self.vcap_smooth += 0.5*(vcap - self.vcap_smooth)
            v0_target = min(v0_target, self.vcap_smooth)
        if self.turn_timer>0.0:
            v0_target *= (1.0 - TURN_PENALTY*0.7)
            self.turn_timer -= dt
        if not self.st and np.random.random()<STOP_PROB*dt:
            self.st=True; self.st_left=np.random.default_rng().exponential(STOP_TMEAN*0.6)
        a_eff = IDM_a*self.a_scale; b_eff = IDM_b*self.b_scale
        if self.st:
            self.st_left -= dt
            a = -min(b_eff, self.v/max(dt,1e-6))
            if self.st_left<=0: self.st=False
        else:
            a_free = a_eff*(1 - (self.v/max(0.1,v0_target))**4)
            a_int = 0.0
            if leader is not None and leader.rid==self.rid:
                s_star = IDM_s0 + self.v*self.T + (self.v*(self.v - self.vlead_est))/(2*sqrt(a_eff*b_eff))
                gap = max(IDM_s0, self.gap_est)
                a_int = -a_eff*(s_star/gap)**2
            a = np.clip(a_free + a_int, -b_eff, a_eff)
        v_prev=self.v
        self.v=max(0.0, self.v + a*dt)
        ds=self.v*dt
        moved=False
        i_prev = self.i
        while ds>1e-6 and self.i<len(self.P)-1:
            p0,p1=self.P[self.i],self.P[self.i+1]
            L=np.hypot(*(p1-p0)); rem=(1.0-self.s)*L
            if ds<rem:
                self.s += ds/L; ds=0.0
            else:
                ds -= rem; self.i += 1; self.s = 0.0
                moved=True
        if moved and self.i>0 and self.i<len(self.P)-1:
            ang = turn_angle(self.P[self.i-1], self.P[self.i], self.P[self.i+1])
            if ang>np.deg2rad(30):
                self.turn_timer = 2.0
        return a, v_prev, (self.i!=i_prev)