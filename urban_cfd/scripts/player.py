"""
Simple simulation player for recorded data.
"""

import sys
from simulation_recorder import SimulationPlayer

def main():
    if len(sys.argv) != 2:
        print("Usage: python player.py simulation.dat")
        return
        
    filename = sys.argv[1]
    print(f"Playing {filename}...")
    
    player = SimulationPlayer(filename)
    player.play()

if __name__ == "__main__":
    main()