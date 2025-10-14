#!/usr/bin/env python3
"""
Script to run the urban CFD simulation and save results to file
"""

import matplotlib
# matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
# plt.ioff()  # Turn off interactive mode

# Import the simulation module
from simulation import main

if __name__ == "__main__":
    # Run the simulation
    print("Starting urban CFD simulation...")
    try:
        main()
        print("Simulation completed successfully!")
    except Exception as e:
        print(f"Simulation failed with error: {e}")
        import traceback
        traceback.print_exc()
