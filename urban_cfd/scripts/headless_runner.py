"""
Headless simulation runner and player.
"""

import numpy as np
from simulation_modular import CFDSimulation
from simulation_recorder import SimulationRecorder, SimulationPlayer
from utils import parse_args

def run_headless_simulation(args):
    """Run simulation in headless mode"""
    
    print(f"[HEADLESS] Starting simulation...")
    print(f"[HEADLESS] Output file: {args.record_file}")
    
    # Create simulation
    sim = CFDSimulation(args)
    
    # Setup domain and flow
    domain_data = sim.setup_domain()
    flow_data = sim.setup_flow_field(domain_data)
    bc_data = sim.setup_boundary_conditions(domain_data)
    
    # Setup chemical fields
    H, W = domain_data['H'], domain_data['W']
    N_NO = np.zeros((H,W), dtype=np.float32)
    N_NO2 = np.zeros((H,W), dtype=np.float32)
    
    # Setup vehicles
    vehicles = sim.setup_vehicles(domain_data)
    
    # Setup recorder
    recorder = SimulationRecorder(args.record_file)
    recorder.set_metadata(domain_data, args)
    
    # Run headless simulation
    sim.run_headless_simulation(domain_data, flow_data, bc_data, N_NO, N_NO2, vehicles, recorder)

def play_simulation(filename):
    """Play recorded simulation"""
    player = SimulationPlayer(filename)
    player.play()

if __name__ == "__main__":
    args = parse_args()
    
    if args.playback:
        print(f"[PLAYER] Playing back {args.playback}")
        play_simulation(args.playback)
    elif args.headless:
        run_headless_simulation(args)
    else:
        print("Use --headless 1 to record or --playback file.dat to play")