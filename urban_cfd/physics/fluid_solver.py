"""
Main fluid solver integrating all CFD components.
"""

import numpy as np
from urban_cfd.physics.numerical_methods import (
    advect_vec, diffuse_vec_var, divergence,
    pressure_poisson_rb_tol, project, vorticity_confinement
)
from urban_cfd.physics.turbulence import (
    advect_turb_scalar, diffuse_turb_k, diffuse_turb_eps,
    sources_k_eps, compute_nu_t, wall_functions
)
from urban_cfd.core.config import U_CAP, V_CAP, SPONGE_STR

# Global variables for boundary conditions
CHI_WALL = None
NX_WALL = None
NY_WALL = None
SPONGE = None
HEIGHT_RASTER = None
Dwall = None
FX = None
FY = None

def apply_bc_one_inlet(U,V,U0,V0,k,eps,k_in,eps_in,mask,inlet,side):
    """Un lado inlet con variación; resto outflow (Neumann simple). Añade BC para k/eps"""
    H,W = U.shape
    # Outflow: copiar desde interior para velocidad
    U[:,0]   = U[:,1];   V[:,0]   = V[:,1]
    U[:,-1]  = U[:,-2];  V[:,-1]  = V[:,-2]
    U[0,:]   = U[1,:];   V[0,:]   = V[1,:]
    U[-1,:]  = U[-2,:];  V[-1,:]  = V[-2,:]
    
    # Outflow para turbulencia: copiar desde interior
    k[:,0] = k[:,1]; eps[:,0] = eps[:,1]
    k[:,-1] = k[:,-2]; eps[:,-1] = eps[:,-2]
    k[0,:] = k[1,:]; eps[0,:] = eps[1,:]
    k[-1,:] = k[-2,:]; eps[-1,:] = eps[-2,:]
    
    # Inlet override
    if side=='left':
        U[:,0]=inlet['leftU'];  V[:,0]=inlet['leftV']
        k[:,0] = k_in; eps[:,0] = eps_in
    elif side=='right':
        U[:,-1]=inlet['rightU']; V[:,-1]=inlet['rightV']
        k[:,-1] = k_in; eps[:,-1] = eps_in
    elif side=='top':
        U[0,:]=inlet['topU'];   V[0,:]=inlet['topV']
        k[0,:] = k_in; eps[0,:] = eps_in
    else:  # bottom
        U[-1,:]=inlet['botU'];  V[-1,:]=inlet['botV']
        k[-1,:] = k_in; eps[-1,:] = eps_in
    
    # Aplicar condiciones de obstáculo solo a velocidad
    U[mask==1]=0.0; V[mask==1]=0.0

def fluid_step(U,V,k,eps,dt,dx,nu, U0,V0,mask,eps_conf=0.0, inlet=None, side='left',
               c_mu=0.09, sig_k=1.0, sig_eps=1.3, c1_eps=1.44, c2_eps=1.92):
    global CHI_WALL, NX_WALL, NY_WALL, SPONGE, Dwall, FX, FY, HEIGHT_RASTER
    
    # 1) advección
    U,V = advect_vec(U,V,dt,dx)
    
    # 2) k-eps: advección y difusión (preliminar nu_t con anterior)
    # Forzar que k y eps sean arrays 2D float32
    k = np.asarray(k, dtype=np.float32)
    eps = np.asarray(eps, dtype=np.float32)
    
    if k.ndim == 0:
        k = np.full(U.shape, float(k), dtype=np.float32)
    elif k.ndim == 1:
        k = np.tile(k, (U.shape[0], 1)).astype(np.float32)
    
    if eps.ndim == 0:
        eps = np.full(U.shape, float(eps), dtype=np.float32)
    elif eps.ndim == 1:
        eps = np.tile(eps, (U.shape[0], 1)).astype(np.float32)
    
    nu_t_old = compute_nu_t(k, eps, c_mu)
    k = advect_turb_scalar(k, U, V, dt, dx)
    eps = advect_turb_scalar(eps, U, V, dt, dx)
    # Clip to prevent negative values after advection
    np.clip(k, 1e-6, None, out=k)
    np.clip(eps, 1e-8, None, out=eps)
    k = diffuse_turb_k(k, eps, nu, nu_t_old, dt, dx, sig_k)
    eps = diffuse_turb_eps(eps, k, nu, nu_t_old, dt, dx, sig_eps)
    
    # 3) Producción y sinks
    from urban_cfd.physics.numerical_methods import strain_mag
    S = strain_mag(U, V, dx)
    S2 = S * S  # |S|^2 = S_code^2
    nu_t = compute_nu_t(k, eps, c_mu)
    k, eps = sources_k_eps(k, eps, nu_t, S2, dt, c_mu, c1_eps, c2_eps, Dwall, mask)
    
    # Aplicar funciones de pared (ACTIVADO para estabilidad turbulenta)
    if Dwall is not None:
        wall_functions(k, eps, U, V, nu, Dwall, mask, c_mu)
    
    # 4) Difusión momentum con nu_t
    nu_eff = (nu + nu_t).astype(np.float32)
    U,V = diffuse_vec_var(U,V,nu_eff,dt,dx)
    
    # 5) vorticidad + ráfagas
    U,V = vorticity_confinement(U,V,dx,eps_conf,mask)
    if FX is not None:
        U += dt*FX; V += dt*FY
    
    # 6) proyección con tolerancia ultra-alta para reducir residuos a 1e-6
    div = divergence(U,V,dx)
    residual = np.max(np.abs(div))
    p, residual = pressure_poisson_rb_tol(np.zeros_like(U), div, mask, dx, iters=1000, tol=1e-8)
    U,V = project(U,V,p,dx,mask)
    
    # 7) pared (slip parcial + Brinkman, modulado por altura si disponible)
    if CHI_WALL is not None and NX_WALL is not None:
        from urban_cfd.core.config import WALL_SLIP, BRINK_LAMBDA
        w  = CHI_WALL
        Un = U*NX_WALL + V*NY_WALL
        U -= (1.0 - WALL_SLIP)*w*Un*NX_WALL
        V -= (1.0 - WALL_SLIP)*w*Un*NY_WALL
        # Brinkman modulado por altura (mayor fricción en edificios altos)
        if HEIGHT_RASTER is not None:
            h_factor = np.minimum(HEIGHT_RASTER / 10.0, 2.0)  # Escala con h/10m, cap 2x
            U -= dt*BRINK_LAMBDA*w*h_factor*U
            V -= dt*BRINK_LAMBDA*w*h_factor*V
        else:
            U -= dt*BRINK_LAMBDA*w*U
            V -= dt*BRINK_LAMBDA*w*V
    
    # 8) sponge hacia el inlet medio
    if SPONGE is not None and inlet is not None:
        U -= dt*SPONGE_STR*SPONGE*(U - inlet['Umean'])
        V -= dt*SPONGE_STR*SPONGE*(V - inlet['Vmean'])
    
    # 9) contornos con detección NaN
    nan_check_U = np.any(~np.isfinite(U))
    nan_check_V = np.any(~np.isfinite(V))
    if nan_check_U or nan_check_V:
        print(f"NaN detected in fluid_step - U: {nan_check_U}, V: {nan_check_V}")
    np.nan_to_num(U, copy=False, nan=0.0, posinf=U_CAP, neginf=-U_CAP)
    np.nan_to_num(V, copy=False, nan=0.0, posinf=V_CAP, neginf=-V_CAP)
    np.clip(U, -U_CAP, U_CAP, out=U)
    np.clip(V, -V_CAP, V_CAP, out=V)
    apply_bc_one_inlet(U,V,U0,V0,k,eps,inlet['k_inlet'],inlet['eps_inlet'],mask,inlet,side)
    return U,V,k,eps,nu_t