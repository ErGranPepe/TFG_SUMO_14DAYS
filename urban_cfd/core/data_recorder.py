"""
Optimized binary data recorder for headless simulations
Stores complete simulation state with minimal disk usage
"""

import numpy as np
import pickle
import gzip
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import struct


@dataclass
class FrameData:
    """Single simulation frame data structure"""
    frame_num: int
    t_sim: float
    
    # Fields (stored as float16 to save space)
    U: np.ndarray
    V: np.ndarray
    k: np.ndarray
    eps: np.ndarray
    N_NO: np.ndarray
    N_NO2: np.ndarray
    
    # Vehicle data
    vehicle_positions: List[Tuple[float, float]]
    vehicle_velocities: List[float]
    
    # Metrics
    wind_speed: float
    wind_dir: float
    no2_max: float
    no2_p95: float
    nu_t_max: float


class SimulationRecorder:
    """
    Records simulation data to optimized binary format
    
    Format:
    - Metadata (pickled dict)
    - Frame count
    - Frames (compressed numpy arrays + vehicle data)
    """
    
    def __init__(self, output_file: str, compress: bool = True):
        self.output_file = Path(output_file)
        self.compress = compress
        self.frames: List[FrameData] = []
        self.metadata = {}
        self.max_memory_frames = 100  # Flush to disk every N frames
        
    def set_metadata(self, **kwargs):
        """Store simulation metadata"""
        self.metadata.update(kwargs)
        
    def record_frame(
        self,
        frame_num: int,
        t_sim: float,
        U: np.ndarray,
        V: np.ndarray,
        k: np.ndarray,
        eps: np.ndarray,
        N_NO: np.ndarray,
        N_NO2: np.ndarray,
        vehicle_positions: List[Tuple[float, float]],
        vehicle_velocities: List[float],
        wind_speed: float,
        wind_dir: float,
        no2_max: float,
        no2_p95: float,
        nu_t_max: float
    ):
        """Record a single frame with efficient compression"""
        
        # Convert to float16 for storage (50% size reduction)
        frame = FrameData(
            frame_num=frame_num,
            t_sim=float(t_sim),
            U=U.astype(np.float16),
            V=V.astype(np.float16),
            k=k.astype(np.float16),
            eps=eps.astype(np.float16),
            N_NO=N_NO.astype(np.float16),
            N_NO2=N_NO2.astype(np.float16),
            vehicle_positions=vehicle_positions.copy() if vehicle_positions else [],
            vehicle_velocities=vehicle_velocities.copy() if vehicle_velocities else [],
            wind_speed=float(wind_speed),
            wind_dir=float(wind_dir),
            no2_max=float(no2_max),
            no2_p95=float(no2_p95),
            nu_t_max=float(nu_t_max)
        )
        
        self.frames.append(frame)
        
        # Auto-flush if too many frames in memory
        if len(self.frames) >= self.max_memory_frames:
            self._flush_to_disk()
    
    def _flush_to_disk(self):
        """Flush accumulated frames to disk"""
        pass  # Incremental write not implemented yet
    
    def save(self) -> float:
        """Save all frames to disk and return file size in MB"""
        self.metadata['total_frames'] = len(self.frames)
        self.metadata['compression'] = self.compress
        
        print(f"[RECORDER] Saving {len(self.frames)} frames to {self.output_file}")
        
        data = {
            'metadata': self.metadata,
            'frames': self.frames
        }
        
        if self.compress:
            with gzip.open(self.output_file, 'wb', compresslevel=6) as f:
                pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
        else:
            with open(self.output_file, 'wb') as f:
                pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
        
        file_size = self.output_file.stat().st_size / (1024 * 1024)
        print(f"[RECORDER] Saved {file_size:.1f} MB")
        
        return file_size
    
    def get_stats(self) -> Dict:
        """Get recording statistics"""
        if not self.frames:
            return {}
        
        total_size = sum(
            f.U.nbytes + f.V.nbytes + f.k.nbytes + f.eps.nbytes +
            f.N_NO.nbytes + f.N_NO2.nbytes
            for f in self.frames
        )
        
        return {
            'total_frames': len(self.frames),
            'memory_size_mb': total_size / (1024 * 1024),
            'avg_frame_size_kb': (total_size / len(self.frames)) / 1024
        }


class SimulationPlayer:
    """
    Loads and plays back recorded simulations
    """
    
    def __init__(self, input_file: str):
        self.input_file = Path(input_file)
        self.data = None
        self.metadata = None
        self.frames: List[FrameData] = []
        
    def load(self):
        """Load simulation data from file"""
        if not self.input_file.exists():
            raise FileNotFoundError(f"Recording not found: {self.input_file}")
        
        print(f"[PLAYER] Loading {self.input_file}")
        
        # Auto-detect compression
        try:
            with gzip.open(self.input_file, 'rb') as f:
                self.data = pickle.load(f)
        except gzip.BadGzipFile:
            with open(self.input_file, 'rb') as f:
                self.data = pickle.load(f)
        
        self.metadata = self.data['metadata']
        self.frames = self.data['frames']
        
        print(f"[PLAYER] Loaded {len(self.frames)} frames")
        print(f"[PLAYER] Domain: {self.metadata.get('W', '?')}x{self.metadata.get('H', '?')} @ {self.metadata.get('RES', '?')}m")
        
        file_size = self.input_file.stat().st_size / (1024 * 1024)
        print(f"[PLAYER] File size: {file_size:.1f} MB")
        
    def get_frame(self, frame_num: int) -> Optional[FrameData]:
        """Get specific frame data"""
        if not self.frames or frame_num >= len(self.frames):
            return None
        return self.frames[frame_num]
    
    def get_metadata(self) -> Dict:
        """Get simulation metadata"""
        return self.metadata if self.metadata else {}
    
    def get_frame_count(self) -> int:
        """Get total number of frames"""
        return len(self.frames) if self.frames else 0
    
    def get_time_range(self) -> Tuple[float, float]:
        """Get simulation time range"""
        if not self.frames:
            return (0.0, 0.0)
        return (self.frames[0].t_sim, self.frames[-1].t_sim)
    
    def export_timeseries(self, output_csv: str):
        """Export metrics timeseries to CSV"""
        import csv
        
        with open(output_csv, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                'frame', 't_sim', 'wind_speed', 'wind_dir',
                'no2_max', 'no2_p95', 'nu_t_max', 'n_vehicles'
            ])
            
            for frame in self.frames:
                writer.writerow([
                    frame.frame_num,
                    frame.t_sim,
                    frame.wind_speed,
                    frame.wind_dir,
                    frame.no2_max,
                    frame.no2_p95,
                    frame.nu_t_max,
                    len(frame.vehicle_positions)
                ])
        
        print(f"[PLAYER] Exported timeseries to {output_csv}")


class StreamingRecorder:
    """
    Memory-efficient streaming recorder for very long simulations
    Writes frames incrementally to avoid memory issues
    """
    
    def __init__(self, output_file: str):
        self.output_file = Path(output_file)
        self.file_handle = None
        self.frame_count = 0
        self.metadata = {}
        
    def __enter__(self):
        self.file_handle = gzip.open(self.output_file, 'wb', compresslevel=6)
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.file_handle:
            self.file_handle.close()
        
    def set_metadata(self, **kwargs):
        """Set metadata and write header"""
        self.metadata.update(kwargs)
        # Write metadata first
        pickle.dump(self.metadata, self.file_handle, protocol=pickle.HIGHEST_PROTOCOL)
        
    def record_frame(self, frame: FrameData):
        """Write frame immediately to disk"""
        pickle.dump(frame, self.file_handle, protocol=pickle.HIGHEST_PROTOCOL)
        self.frame_count += 1
