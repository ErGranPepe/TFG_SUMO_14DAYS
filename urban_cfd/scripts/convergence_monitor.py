"""
Convergence monitoring for CFD simulation quality.
"""

import numpy as np

class ConvergenceMonitor:
    """Monitor CFD convergence with professional standards"""
    
    def __init__(self):
        self.residual_history = []
        self.target_residual = 1e-6  # Professional CFD standard
        self.max_residual = 1e-3     # Warning threshold
        self.convergence_window = 10  # Check last N iterations
        
    def calculate_residuals(self, U, V, p, div, dt):
        """Calculate normalized residuals"""
        
        # Velocity residuals (normalized by reference velocity)
        U_ref = max(np.max(np.abs(U)), 1e-6)
        V_ref = max(np.max(np.abs(V)), 1e-6)
        
        # Continuity residual (most important)
        continuity_residual = np.max(np.abs(div)) / U_ref
        
        # Momentum residuals (simplified)
        momentum_u_residual = np.max(np.abs(np.gradient(U)[1])) / U_ref
        momentum_v_residual = np.max(np.abs(np.gradient(V)[0])) / V_ref
        
        # Overall residual (L2 norm)
        overall_residual = np.sqrt(continuity_residual**2 + 
                                 momentum_u_residual**2 + 
                                 momentum_v_residual**2)
        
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
        """Assess convergence quality"""
        if not self.residual_history:
            return "NO_DATA"
            
        current_residual = self.residual_history[-1]
        
        if current_residual < 1e-7:
            return "EXCELLENT"  # Research quality
        elif current_residual < 1e-6:
            return "VERY_GOOD"  # Professional standard
        elif current_residual < 1e-5:
            return "GOOD"       # Engineering acceptable
        elif current_residual < 1e-4:
            return "ACCEPTABLE" # Basic convergence
        else:
            return "POOR"       # Needs improvement