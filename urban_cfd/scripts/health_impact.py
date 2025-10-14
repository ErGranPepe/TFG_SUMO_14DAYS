"""
Health Impact Assessment Module for Urban CFD

Calculates Attributable Risk Fraction (ARF) for respiratory diseases
based on PM2.5 exposure maps derived from NO2/NOx concentrations.

Epidemiological data based on WHO and meta-analyses for PM2.5 health effects.
"""

import numpy as np
from numba import njit

# Epidemiological parameters for PM2.5 health effects
# Based on WHO Global Air Quality Guidelines and meta-analyses
PM25_BETA_ASTHMA = 0.012  # Relative risk increase per µg/m³ PM2.5 (asthma incidence)
PM25_BETA_RESP = 0.008    # Respiratory diseases
PM25_BETA_CVD = 0.015     # Cardiovascular diseases

# Reference PM2.5 concentration (WHO AQG annual mean: 5 µg/m³)
PM25_REF = 5.0

# Conversion factors from NO2 to PM2.5
# Based on urban air quality studies (approximate)
NO2_TO_PM25_RATIO = 0.3  # PM2.5 ≈ 0.3 * NO2 in urban areas with traffic

@njit(cache=True)
def convert_no2_to_pm25(no2_conc):
    """
    Convert NO2 concentration to equivalent PM2.5 exposure.

    Parameters:
    no2_conc (float or array): NO2 concentration in µg/m³

    Returns:
    float or array: Equivalent PM2.5 concentration in µg/m³
    """
    return no2_conc * NO2_TO_PM25_RATIO

@njit(cache=True)
def calculate_relative_risk(pm25_conc, beta, pm25_ref=PM25_REF):
    """
    Calculate relative risk for a given PM2.5 concentration.

    RR = exp(beta * (PM2.5 - PM2.5_ref))

    Parameters:
    pm25_conc (float or array): PM2.5 concentration in µg/m³
    beta (float): Epidemiological coefficient (per µg/m³)
    pm25_ref (float): Reference PM2.5 concentration

    Returns:
    float or array: Relative risk
    """
    exposure = np.maximum(pm25_conc - pm25_ref, 0.0)  # No risk below reference
    return np.exp(beta * exposure)

@njit(cache=True)
def calculate_arf(relative_risk):
    """
    Calculate Attributable Risk Fraction from relative risk.

    ARF = (RR - 1) / RR

    Parameters:
    relative_risk (float or array): Relative risk

    Returns:
    float or array: Attributable Risk Fraction (0-1)
    """
    return (relative_risk - 1.0) / relative_risk

def calculate_population_arf(pm25_map, population_density=None, disease='asthma'):
    """
    Calculate population-weighted ARF for a given PM2.5 exposure map.

    Parameters:
    pm25_map (2D array): PM2.5 concentration map in µg/m³
    population_density (2D array, optional): Population density per cell
    disease (str): Disease type ('asthma', 'respiratory', 'cvd')

    Returns:
    dict: ARF statistics including mean, max, population-weighted mean
    """
    # Select epidemiological parameters
    beta_dict = {
        'asthma': PM25_BETA_ASTHMA,
        'respiratory': PM25_BETA_RESP,
        'cvd': PM25_BETA_CVD
    }
    beta = beta_dict.get(disease, PM25_BETA_ASTHMA)

    # Calculate RR and ARF maps
    rr_map = calculate_relative_risk(pm25_map, beta)
    arf_map = calculate_arf(rr_map)

    # Basic statistics
    results = {
        'mean_arf': float(np.mean(arf_map)),
        'max_arf': float(np.max(arf_map)),
        'p95_arf': float(np.percentile(arf_map, 95)),
        'disease': disease,
        'beta': beta
    }

    # Population-weighted if density provided
    if population_density is not None:
        total_pop = np.sum(population_density)
        if total_pop > 0:
            weighted_arf = np.sum(arf_map * population_density) / total_pop
            results['population_weighted_arf'] = float(weighted_arf)
        else:
            results['population_weighted_arf'] = results['mean_arf']

    return results, arf_map, rr_map

def estimate_disease_burden(arf_stats, baseline_incidence, population):
    """
    Estimate disease burden attributable to PM2.5 exposure.

    Parameters:
    arf_stats (dict): ARF statistics from calculate_population_arf
    baseline_incidence (float): Baseline disease incidence rate
    population (int): Total population

    Returns:
    dict: Estimated attributable cases and rates
    """
    arf = arf_stats.get('population_weighted_arf', arf_stats['mean_arf'])

    attributable_cases = arf * baseline_incidence * population
    attributable_rate = arf * baseline_incidence

    return {
        'attributable_cases': int(attributable_cases),
        'attributable_rate_per_1000': attributable_rate * 1000,
        'baseline_incidence': baseline_incidence,
        'population': population,
        'arf_used': arf
    }

# Example usage and validation
if __name__ == "__main__":
    # Test with sample data
    np.random.seed(42)
    sample_pm25 = np.random.uniform(5, 50, (10, 10))  # Sample PM2.5 map

    results, arf_map, rr_map = calculate_population_arf(sample_pm25, disease='asthma')

    print("Health Impact Assessment Results:")
    print(f"Mean ARF: {results['mean_arf']:.4f}")
    print(f"Max ARF: {results['max_arf']:.4f}")
    print(f"P95 ARF: {results['p95_arf']:.4f}")
    print(f"Disease: {results['disease']}")
    print(f"Beta coefficient: {results['beta']}")

    # Example burden estimation (hypothetical)
    # Asthma incidence in children: ~10 per 1000
    burden = estimate_disease_burden(results, baseline_incidence=0.01, population=10000)
    print(f"\nEstimated attributable asthma cases: {burden['attributable_cases']}")
    print(f"Attributable rate per 1000: {burden['attributable_rate_per_1000']:.2f}")
