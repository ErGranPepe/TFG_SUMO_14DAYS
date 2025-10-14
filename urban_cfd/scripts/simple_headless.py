"""
Simple headless simulation runner.
"""

import numpy as np
import pickle
import gzip
from pathlib import Path
from utils import parse_args

def run_simple_headless(args):
    """Run basic headless simulation"""
    
    print(f"[HEADLESS] Starting simulation...")
    print(f"[HEADLESS] Steps: {args.steps}")
    print(f"[HEADLESS] Output: {args.record_file}")
    
    # Simple simulation data
    frames = []
    
    for frame in range(args.steps):
        # Simulate basic data
        H, W = 50, 50
        field = np.random.random((H, W)) * 20  # Random NO2 field
        vehicles = [(np.random.random()*100, np.random.random()*100) for _ in range(args.nveh)]
        wind_speed = 2.0 + np.random.random()
        wind_dir = 45 + np.random.random()*20
        
        frame_data = {
            'frame_num': frame,
            't_sim': frame * 0.5,
            'NO2_field': field,
            'vehicle_positions': vehicles,
            'wind_speed': wind_speed,
            'wind_dir': wind_dir
        }
        
        frames.append(frame_data)
        
        if frame % 5 == 0:
            print(f"[HEADLESS] Frame {frame}/{args.steps}")
    
    # Save data
    metadata = {
        'H': H, 'W': W, 'RES': 5.0,
        'bbox': (0, 100, 0, 100),
        'extent': (0, 100, 0, 100),
        'total_frames': len(frames)
    }
    
    data = {'metadata': metadata, 'frames': frames}
    
    with gzip.open(args.record_file, 'wb') as f:
        pickle.dump(data, f)
    
    file_size = Path(args.record_file).stat().st_size / 1024
    print(f"[HEADLESS] Saved {file_size:.1f} KB to {args.record_file}")

if __name__ == "__main__":
    args = parse_args()
    
    if args.headless:
        run_simple_headless(args)
    elif args.playback:
        from simulation_recorder import SimulationPlayer
        player = SimulationPlayer(args.playback)
        player.play()
    else:
        print("Use --headless 1 or --playback file.dat")