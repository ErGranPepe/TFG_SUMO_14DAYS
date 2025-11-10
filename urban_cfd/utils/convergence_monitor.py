"""
Convergence monitoring for CFD simulation quality.
"""

import numpy as np

class ConvergenceMonitor:
    """Monitor CFD convergence with professional standards"""
    
    def __init__(self):
        self.residual_history = []
        self.target_residual = 1e-6  # Target for academic standards
        self.max_residual = 1e-4     # Warning threshold
        self.convergence_window = 50  # Check last N iterations
        
    def calculate_residuals(self, U, V, p, div, dt):
        """Calculate normalized residuals with enhanced precision"""

        # Velocity residuals (normalized by reference velocity)
        U_ref = max(np.max(np.abs(U)), 1e-6)
        V_ref = max(np.max(np.abs(V)), 1e-6)

        # Continuity residual (most important) - normalized by characteristic velocity
        continuity_residual = np.max(np.abs(div)) / max(U_ref, V_ref)

        # Momentum residuals (simplified) - use RMS instead of max for stability
        momentum_u_residual = np.sqrt(np.mean(np.abs(np.gradient(U)[1])**2)) / U_ref
        momentum_v_residual = np.sqrt(np.mean(np.abs(np.gradient(V)[0])**2)) / V_ref

        # Turbulence residuals (k and eps gradients)
        # Note: k and eps are not passed, so we'll focus on flow residuals

        # Overall residual (weighted L2 norm with emphasis on continuity)
        overall_residual = np.sqrt(0.5 * continuity_residual**2 +
                                 0.25 * momentum_u_residual**2 +
                                 0.25 * momentum_v_residual**2)

        # Apply temporal smoothing for stability
        if len(self.residual_history) > 0:
            prev_residual = self.residual_history[-1]
            overall_residual = 0.7 * overall_residual + 0.3 * prev_residual

        residuals = {
            'continuity': continuity_residual,
            'momentum_u': momentum_u_residual,
            'momentum_v': momentum_v_residual,
            'overall': overall_residual
        }

        self.residual_history.append(overall_residual)

        return residuals
        
    def check_convergence(self):
        """Check if simulation has converged"""
        if len(self.residual_history) < self.convergence_window:
            return False, "Insufficient data"
            
        recent_residuals = self.residual_history[-self.convergence_window:]
        max_recent = max(recent_residuals)
        
        if max_recent < self.target_residual:
            return True, f"CONVERGED: Residual {max_recent:.2e} < {self.target_residual:.2e}"
        elif max_recent > self.max_residual:
            return False, f"WARNING: High residual {max_recent:.2e} > {self.max_residual:.2e}"
        else:
            return False, f"CONVERGING: Residual {max_recent:.2e}"
            
    def get_convergence_quality(self):
        """Assess convergence quality with stricter standards"""
        if not self.residual_history:
            return "NO_DATA"

        current_residual = self.residual_history[-1]

        if current_residual < 1e-9:
            return "EXCELLENT"  # Research quality
        elif current_residual < 1e-8:
            return "VERY_GOOD"  # Professional standard
        elif current_residual < 1e-7:
            return "GOOD"       # Engineering acceptable
        elif current_residual < 1e-6:
            return "ACCEPTABLE" # Basic convergence
        elif current_residual < 1e-5:
            return "FAIR"       # Needs improvement
        else:
            return "POOR"       # Critical improvement needed
