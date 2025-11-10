"""
Scientific validation metrics and CAT validation (Chang & Hanna 2004)
"""

import numpy as np

def metrics(y_true, y_pred):
    """
    Compute scientific validation metrics (Chang & Hanna, 2004)
    
    Args:
        y_true: Observed values (µg/m³)
        y_pred: Predicted values (µg/m³)
    
    Returns:
        dict: Validation metrics
            - N: Number of samples
            - BIAS: Mean bias
            - MB: Mean bias (%)
            - MFB: Mean fractional bias (criterion: ±0.3)
            - MFE: Mean fractional error (criterion: <0.5)
            - NMSE: Normalized mean square error
            - FAC2: Fraction within factor of 2 (criterion: >0.5)
            - R: Pearson correlation (criterion: >0.8)
            - R2: Coefficient of determination
            - RMSE: Root mean square error
    
    Reference:
        Chang, J.C., & Hanna, S.R. (2004). Air quality model performance evaluation.
        Meteorology and Atmospheric Physics, 87(1-3), 167-196.
    """
    y_true = np.array(y_true, dtype=float)
    y_pred = np.array(y_pred, dtype=float)
    m = min(len(y_true), len(y_pred))
    if m == 0:
        return dict(N=0)
    y_true = y_true[:m]
    y_pred = y_pred[:m]
    eps = 1e-9
    
    # Mean bias
    bias = np.mean(y_pred - y_true)
    mb = bias / (np.mean(y_true) + eps) * 100  # Percentage
    
    # Mean fractional bias (Chang & Hanna 2004)
    mfb = np.mean(2.0 * (y_pred - y_true) / (y_pred + y_true + eps))
    
    # Mean fractional error
    mfe = np.mean(2.0 * np.abs(y_pred - y_true) / (y_pred + y_true + eps))
    
    # Normalized mean square error
    nmse = np.mean((y_pred - y_true)**2) / (np.mean(y_true) * np.mean(y_pred) + eps)
    
    # Factor of 2
    ratio = (y_pred + eps) / (y_true + eps)
    fac2 = np.mean((ratio >= 0.5) & (ratio <= 2.0))
    
    # Pearson correlation
    y0 = y_pred - y_pred.mean()
    x0 = y_true - y_true.mean()
    r = float(np.dot(y0, x0) / (np.sqrt((y0**2).sum() * (x0**2).sum()) + eps))
    
    # R² coefficient of determination
    ss_res = np.sum((y_true - y_pred)**2)
    ss_tot = np.sum((y_true - y_true.mean())**2)
    r2 = 1.0 - (ss_res / (ss_tot + eps))
    
    # RMSE
    rmse = np.sqrt(np.mean((y_pred - y_true)**2))
    
    return dict(N=m, BIAS=bias, MB=mb, MFB=mfb, MFE=mfe, NMSE=nmse, 
                FAC2=fac2, R=r, R2=r2, RMSE=rmse)

def validate_cat(sim_no2, obs_no2, t_sim):
    """Validate against CAT Móstoles data"""
    bias = sim_no2 - obs_no2
    rel_error = abs(bias) / max(obs_no2, 1.0) * 100
    
    return {
        'sim_no2': sim_no2,
        'obs_no2': obs_no2,
        'bias': bias,
        'rel_error': rel_error,
        't_sim': t_sim
    }

def auto_calibrate_lambda(no2_metric, obs_no2, ef_scale, bounds=(100, 1000)):
    """
    Auto-calibrate emission factor λ (ef_scale)
    
    Args:
        no2_metric: Simulated NO2 concentration (µg/m³)
        obs_no2: Observed NO2 concentration (µg/m³)
        ef_scale: Current emission scale factor
        bounds: (min, max) bounds for ef_scale
    
    Returns:
        float: New calibrated ef_scale
    """
    if no2_metric > 1e-6:
        factor = obs_no2 / no2_metric
        ef_scale_new = float(np.clip(ef_scale * factor, bounds[0], bounds[1]))
        return ef_scale_new
    return ef_scale

def check_acceptance_criteria(metrics_dict):
    """
    Check if validation meets Chang & Hanna (2004) acceptance criteria
    
    Args:
        metrics_dict: Dictionary with validation metrics
    
    Returns:
        dict: Pass/fail status for each criterion
    """
    criteria = {
        'MFB': (-0.3, 0.3),   # ±30%
        'MFE': (0.0, 0.5),    # <50%
        'FAC2': (0.5, 1.0),   # >50%
        'R': (0.8, 1.0)       # >0.8 excellent
    }
    
    results = {}
    for metric, (min_val, max_val) in criteria.items():
        value = metrics_dict.get(metric, 0)
        results[metric] = {
            'value': value,
            'range': (min_val, max_val),
            'pass': min_val <= value <= max_val
        }
    
    return results
