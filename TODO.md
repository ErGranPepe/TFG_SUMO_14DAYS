# Integrate ConvergenceMonitor into simulation_modular.py

## Tasks
- [x] Modify run_headless method to use ConvergenceMonitor.calculate_residuals
- [x] Modify run_animation method to use ConvergenceMonitor.calculate_residuals
- [x] Update HUD display to show convergence status
- [x] Add convergence checking logic to potentially stop early when converged
- [x] Test the integration

## Details
- ConvergenceMonitor is already imported and initialized in run_animation
- Need to call calculate_residuals after computing basic residual (divergence)
- Need to call check_convergence periodically and report status
- For headless mode, can stop early if converged
- For animation mode, show convergence in HUD
