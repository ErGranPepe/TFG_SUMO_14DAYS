"""
Turbulence modeling module for k-epsilon RANS and DES.
"""

import numpy as np
from numba import njit
from urban_cfd.core.config import C_MU, K_BG_SOURCE, TAU_K_BG

@njit(cache=True, fastmath=True)
def advect_turb_scalar(phi, U, V, dt, dx):
    H,W = phi.shape
    out = np.zeros_like(phi)
    invdx = 1.0/dx
    for j in range(H):
        for i in range(W):
            x = i - U[j,i]*dt*invdx
            y = j - V[j,i]*dt*invdx
            if x < 0.0: x = 0.0
            if y < 0.0: y = 0.0
            if x > W-1.0001: x = W-1.0001
            if y > H-1.0001: y = H-1.0001
            x0=int(x); y0=int(y)
            x1=x0+1 if x0+1<W else x0; y1=y0+1 if y0+1<H else y0
            dxr=x-x0; dyr=y-y0
            out[j,i] = (phi[y0,x0]*(1-dxr)*(1-dyr) + phi[y0,x1]*dxr*(1-dyr) +
                        phi[y1,x0]*(1-dxr)*dyr       + phi[y1,x1]*dxr*dyr)
    return out

@njit(cache=True, fastmath=True)
def diffuse_turb_k(k, eps, nu, nu_t, dt, dx, sig_k):
    H, W = k.shape
    invdx2 = 1.0 / (dx * dx)
    ko = k.copy()
    for j in range(1, H-1):
        for i in range(1, W-1):
            diff_k = (nu + nu_t[j, i] / sig_k)
            lapk = (ko[j, i+1] + ko[j, i-1] + ko[j+1, i] + ko[j-1, i] - 4 * ko[j, i]) * invdx2
            k[j, i] = ko[j, i] + dt * diff_k * lapk
    k[:, 0] = k[:, 1]; k[:, -1] = k[:, -2]; k[0, :] = k[1, :]; k[-1, :] = k[-2, :]
    return k

@njit(cache=True, fastmath=True)
def diffuse_turb_eps(eps, k, nu, nu_t, dt, dx, sig_eps):
    H, W = eps.shape
    invdx2 = 1.0 / (dx * dx)
    eps_o = eps.copy()
    for j in range(1, H-1):
        for i in range(1, W-1):
            diff_eps = (nu + nu_t[j, i] / sig_eps)
            lapeps = (eps_o[j, i+1] + eps_o[j, i-1] + eps_o[j+1, i] + eps_o[j-1, i] - 4 * eps_o[j, i]) * invdx2
            eps[j, i] = eps_o[j, i] + dt * diff_eps * lapeps
    eps[:, 0] = eps[:, 1]; eps[:, -1] = eps[:, -2]; eps[0, :] = eps[1, :]; eps[-1, :] = eps[-2, :]
    return eps

def compute_des_length_scale(k, eps, dx, c_mu=0.09, c_des=0.65):
    """DES length scale: L_DES = min(L_RANS, C_DES * Δ)"""
    L_RANS = (k ** 1.5) / np.maximum(eps, 1e-12)
    L_LES = c_des * dx
    return np.minimum(L_RANS, L_LES)

def sources_k_eps(k, eps, nu_t, S2, dt, c_mu, c1_eps, c2_eps, Dwall=None, obstacles=None, DES_ON=True, C_DES=0.65, dx=2.0):
    H, W = k.shape
    
    # Producción base
    P = nu_t * S2
    
    # Enhancement near-wall
    if Dwall is not None and obstacles is not None:
        wall_zone = (Dwall < 20.0) & (obstacles == 0)
        enhancement = np.ones_like(k, dtype=np.float32)
        enhancement[wall_zone] = 1.0 + 2.0 * np.exp(-Dwall[wall_zone] / 8.0)
        P *= enhancement
    
    dt_limited = min(dt, 0.08)
    
    # DES modification
    if DES_ON:
        L_DES = compute_des_length_scale(k, eps, dx, c_mu, C_DES)
        eps_DES = (k ** 1.5) / L_DES
        eps = np.maximum(eps, eps_DES)
    
    # Fuente fondo ambiental
    k_bg_injection = K_BG_SOURCE / TAU_K_BG * dt_limited
    
    # Ecuaciones con boost
    k_source = (P - eps + K_BG_SOURCE / TAU_K_BG) * dt_limited
    eps_k_ratio = eps / np.maximum(k, 1e-8)
    eps_source = eps_k_ratio * (c1_eps * P - c2_eps * eps) * dt_limited
    
    eps_source = np.clip(eps_source, -0.4*eps, 2.0*eps)
    
    k_new = k + k_source
    eps_new = eps + eps_source
    
    # Límites urbanos
    k_min, k_max = 0.05, 3.0
    eps_min, eps_max = 5e-5, 0.2
    
    np.clip(k_new, k_min, k_max, out=k_new)
    np.clip(eps_new, eps_min, eps_max, out=eps_new)
    
    # Debug reducido
    if np.random.random() < 0.001:
        print(f"  k-eps: P_max={np.max(P):.4f}, k_mean={np.mean(k_new):.4f}, eps_mean={np.mean(eps_new):.6f}")
    
    return k_new, eps_new

@njit(cache=True, fastmath=True)
def compute_nu_t(k, eps, c_mu):
    nu_t = c_mu * (k ** 2) / np.maximum(eps, 1e-12)
    # Clip viscosidad turbulenta para estabilidad urbana
    return np.clip(nu_t, 0.0, 0.5)  # Máximo 0.5 m²/s típico urbano

@njit(cache=True, fastmath=True)
def wall_functions(k, eps, U, V, nu, Dwall, obstacles, c_mu, kappa=0.41, E=9.8):
    """
    Aplica funciones de pared simplificadas para k y epsilon.
    Esto es CRUCIAL para que el modelo k-epsilon sea estable y realista.
    """
    H, W = k.shape
    for j in range(1, H-1):
        for i in range(1, W-1):
            if obstacles[j,i] != 0: 
                continue
            near_wall = (obstacles[j-1,i] or obstacles[j+1,i] or obstacles[j,i-1] or obstacles[j,i+1])
            if not near_wall or Dwall[j,i] <= 1e-6 or Dwall[j,i] > 5.0:
                continue

            Umag = np.hypot(U[j,i], V[j,i]) + 1e-9
            # 1) seed u* desde k (clásico)
            u_star = np.sqrt(max(k[j,i],1e-6)) * c_mu**0.25
            # 2) una iteración ley log
            y_plus = u_star * Dwall[j,i] / max(nu,1e-12)
            if y_plus > 11.0:
                u_star = kappa * Umag / max(np.log(E * y_plus), 1e-6)
                y_plus = u_star * Dwall[j,i] / max(nu,1e-12)

            # set k, eps con valores mínimos garantizados
            k_wall = max((u_star*u_star) / np.sqrt(c_mu), 0.001)
            eps_wall = max((u_star*u_star*u_star) / (kappa * max(Dwall[j,i],1e-6)), 1e-6)
            
            # Solo aplicar si mejora los valores existentes
            if k_wall > k[j,i]:
                k[j,i] = k_wall
            if eps_wall > eps[j,i]:
                eps[j,i] = eps_wall

def turbulence_health_check(k, eps, obstacles, t_sim, k_target=0.15, eps_target=1e-4):
    mask_fluid = obstacles == 0
    k_mean = float(np.mean(k[mask_fluid]))
    eps_mean = float(np.mean(eps[mask_fluid]))
    k_p10 = float(np.percentile(k[mask_fluid], 10))
    
    if k_p10 < k_target * 0.3:
        print(f"[WARN] [{t_sim:.1f}s] Turbulencia colapsada (k_p10={k_p10:.4f}), REINYECTANDO...")
        
        k_inject = np.random.uniform(k_target * 0.8, k_target * 1.2, k.shape).astype(np.float32)
        eps_inject = np.random.uniform(eps_target * 0.8, eps_target * 1.2, eps.shape).astype(np.float32)
        
        low_k = k < k_target * 0.5
        k[low_k & mask_fluid] = k_inject[low_k & mask_fluid]
        eps[low_k & mask_fluid] = eps_inject[low_k & mask_fluid]
        
        return True
    
    return False