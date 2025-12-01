"""
Domain Manager for CFD Simulation
Handles OSM data, obstacles, mesh, and domain configuration
"""

import numpy as np
from typing import Tuple, Optional
from pathlib import Path
import osmnx as ox
import networkx as nx
from shapely.geometry import box

try:
    from urban_cfd.utils.osm_utils import build_osm, prepare_network
    from urban_cfd.physics.numerical_methods import edt_chamfer
except ImportError:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from utils.osm_utils import build_osm, prepare_network
    from physics.numerical_methods import edt_chamfer


class DomainManager:
    """Manages simulation domain, obstacles, mesh, and OSM data"""
    
    def __init__(self, config):
        self.config = config
        
        # Domain properties
        self.center_lat, self.center_lon = config.domain.center
        self.dist = config.domain.dist
        self.res = config.domain.res
        
        # Grid properties
        self.W = None  # Width in cells
        self.H = None  # Height in cells
        self.minx = None
        self.miny = None
        self.maxx = None
        self.maxy = None
        
        # OSM data
        self.G = None  # NetworkX graph
        self.nodes_gdf = None
        self.edges_gdf = None
        
        # Obstacles and geometry
        self.obstacles = None
        self.buildings_geom = None
        self.height_raster = None
        self.Dwall = None  # Distance to walls
        
        # Network data
        self.edge_speed = {}
        self.edge_class = {}
        self.signals = {}
        
        # Mixing height field
        self.hmix_field = None
        
    def initialize_domain(self):
        """Build domain from OSM data"""
        print(f"Initializing domain at ({self.center_lat}, {self.center_lon})...")
        
        # Download and process OSM data
        result = build_osm(
            self.center_lat, 
            self.center_lon, 
            self.dist, 
            self.res
        )
        
        self.G, self.nodes_gdf, self.edges_gdf, bounds, self.obstacles, \
            self.buildings_geom, self.height_raster = result
        
        self.minx, self.miny, self.maxx, self.maxy = bounds
        self.H, self.W = self.obstacles.shape
        
        print(f"Domain grid: {self.W}x{self.H} @ {self.res:.1f}m")
        print(f"Bounds: ({self.minx:.0f}, {self.miny:.0f}) to ({self.maxx:.0f}, {self.maxy:.0f})")
        
        # Prepare network for traffic
        self.G, self.edge_speed, self.edge_class = prepare_network(self.G)
        
        # Compute distance to walls
        self._compute_wall_distance()
        
        # Initialize mixing height field
        self._initialize_mixing_height()
        
        return self
        
    def _compute_wall_distance(self):
        """Compute Euclidean distance transform to walls"""
        print("Computing wall distance field...")
        self.Dwall = edt_chamfer(self.obstacles, self.res)
        print(f"Wall distance: min={np.min(self.Dwall):.1f}m, max={np.max(self.Dwall):.1f}m")
        
    def _initialize_mixing_height(self, base_height: float = 60.0):
        """Initialize mixing height field based on building heights"""
        self.hmix_field = np.full((self.H, self.W), base_height, dtype=np.float32)
        
        if self.height_raster is not None:
            # Modulate mixing height by building height
            # Taller buildings -> lower effective mixing height near them
            building_effect = np.clip(self.height_raster / 12.0, 0.5, 2.0)
            self.hmix_field *= (1.0 / building_effect)
            
        # Ensure minimum mixing height
        np.clip(self.hmix_field, 20.0, 200.0, out=self.hmix_field)
        
    def world_to_cell(self, xw: float, yw: float) -> Tuple[float, float]:
        """Convert world coordinates to cell coordinates"""
        xc = (xw - self.minx) / self.res
        yc = (self.maxy - yw) / self.res
        return yc, xc
        
    def cell_to_world(self, yc: float, xc: float) -> Tuple[float, float]:
        """Convert cell coordinates to world coordinates"""
        xw = self.minx + xc * self.res
        yw = self.maxy - yc * self.res
        return xw, yw
        
    def is_in_bounds(self, xw: float, yw: float) -> bool:
        """Check if world coordinates are within domain"""
        return self.minx <= xw <= self.maxx and self.miny <= yw <= self.maxy
        
    def get_extent(self) -> Tuple[float, float, float, float]:
        """Get domain extent for plotting (left, right, bottom, top)"""
        return self.minx, self.maxx, self.miny, self.maxy
        
    def detect_traffic_signals(self) -> dict:
        """Detect and classify traffic control points from OSM"""
        signals = {}
        
        for node in self.G.nodes():
            node_data = self.G.nodes[node]
            
            # Check for traffic lights
            if node_data.get('highway') == 'traffic_signals':
                signals[node] = {
                    'type': 'traffic_light',
                    'cycle_len': 60.0,
                    'green_ns': 30.0,
                    'green_ew': 30.0
                }
                
            # Check for stop signs
            elif node_data.get('highway') == 'stop':
                signals[node] = {
                    'type': 'stop_sign'
                }
                
            # Check for give way / yield
            elif node_data.get('highway') == 'give_way':
                signals[node] = {
                    'type': 'yield_sign'
                }
                
            # Generate traffic lights at major intersections
            elif self.G.degree(node) >= 4:
                signals[node] = {
                    'type': 'generated',
                    'cycle_len': 60.0,
                    'green_ns': 30.0,
                    'green_ew': 30.0
                }
                
        self.signals = signals
        print(f"Detected {len(signals)} traffic control points")
        return signals
        
    def get_observation_cell(self, obs_lat: float, obs_lon: float) -> Tuple[int, int]:
        """Convert lat/lon observation point to cell indices"""
        if not np.isfinite(obs_lat) or not np.isfinite(obs_lon):
            # Default to center
            return self.H // 2, self.W // 2
            
        # Use OSM graph projection
        from pyproj import Transformer
        transformer = Transformer.from_crs("EPSG:4326", "EPSG:25830", always_xy=True)
        xw, yw = transformer.transform(obs_lon, obs_lat)
        
        if not self.is_in_bounds(xw, yw):
            print(f"Warning: Observation point outside domain, using center")
            return self.H // 2, self.W // 2
            
        yc, xc = self.world_to_cell(xw, yw)
        yi = int(np.clip(yc, 0, self.H - 1))
        xi = int(np.clip(xc, 0, self.W - 1))
        
        return yi, xi
        
    def create_sponge_layer(self, pad: int = 22, strength: float = 0.5):
        """Create sponge layer for boundary damping"""
        sponge = np.zeros((self.H, self.W), dtype=np.float32)
        
        for j in range(self.H):
            for i in range(self.W):
                d = min(i, j, self.W - 1 - i, self.H - 1 - j)
                if d < pad:
                    sponge[j, i] = strength * (1.0 - d / pad)
                    
        return sponge
        
    def get_summary(self) -> dict:
        """Get domain summary statistics"""
        obstacle_fraction = np.sum(self.obstacles) / (self.H * self.W)
        
        return {
            'grid_size': (self.W, self.H),
            'resolution': self.res,
            'bounds': (self.minx, self.miny, self.maxx, self.maxy),
            'obstacle_fraction': obstacle_fraction,
            'num_nodes': self.G.number_of_nodes() if self.G else 0,
            'num_edges': self.G.number_of_edges() if self.G else 0,
            'num_signals': len(self.signals)
        }
        
    def __repr__(self):
        return f"DomainManager({self.W}x{self.H} @ {self.res}m, obstacles={np.sum(self.obstacles)})"
