"""
Numerical methods for CFD simulation using Numba JIT optimization.
"""

import numpy as np
from numba import njit
from math import sqrt

@njit(cache=True, fastmath=True)
def advect_scalar(phi, U, V, dt, dx):
    H,W = phi.shape
    out = np.zeros_like(phi)
    invdx = 1.0/dx
    for j in range(H):
        for i in range(W):
            x = i - U[j,i]*dt*invdx
            y = j - V[j,i]*dt*invdx
            # clamp en vez de anular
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
def advect_vec(U,V,dt,dx):
    return advect_scalar(U,U,V,dt,dx), advect_scalar(V,U,V,dt,dx)

@njit(cache=True, fastmath=True)
def diffuse_vec(U,V,nu,dt,dx):
    H,W=U.shape
    invdx2=1.0/(dx*dx)
    Uo=U.copy(); Vo=V.copy()
    for j in range(1,H-1):
        for i in range(1,W-1):
            lapU=(Uo[j,i+1]+Uo[j,i-1]+Uo[j+1,i]+Uo[j-1,i]-4*Uo[j,i])*invdx2
            lapV=(Vo[j,i+1]+Vo[j,i-1]+Vo[j+1,i]+Vo[j-1,i]-4*Vo[j,i])*invdx2
            U[j,i]=Uo[j,i]+dt*nu*lapU
            V[j,i]=Vo[j,i]+dt*nu*lapV
    U[:,0]=U[:,1]; U[:,-1]=U[:,-2]; U[0,:]=U[1,:]; U[-1,:]=U[-2]
    V[:,0]=V[:,1]; V[:,-1]=V[:,-2]; V[0,:]=V[1,:]; V[-1,:]=V[-2]
    return U,V

@njit(cache=True, fastmath=True)
def divergence(U,V,dx):
    H,W=U.shape
    div=np.zeros_like(U)
    inv2dx=0.5/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            div[j,i]=(U[j,i+1]-U[j,i-1]+V[j+1,i]-V[j-1,i])*inv2dx
    return div

@njit(cache=True, fastmath=True)
def pressure_poisson_rb_tol(p, div, mask, dx, iters=2000, tol=1e-6):
    """
    Solves the pressure Poisson equation using a Red-Black Successive Over-Relaxation (SOR) method.
    Iterates until the L-infinity norm of the residual is below a given tolerance.
    """
    H,W = p.shape
    dx2 = dx*dx
    invdx2 = 1.0 / dx2
    omega = 1.8  # SOR factor for faster convergence
    residual = 0.0

    for iteration in range(iters):
        max_residual = 0.0

        # Red-Black Gauss-Seidel with SOR
        for rb in range(2):  # 0 for red, 1 for black
            for j in range(1, H-1):
                for i in range(1, W-1):
                    if (i + j) % 2 != rb:
                        continue
                    
                    if mask[j,i] == 1:
                        p[j,i] = 0.0
                        continue

                    old_p = p[j,i]

                    # 5-point stencil for Laplacian
                    sum_neighbors = p[j,i+1] + p[j,i-1] + p[j+1,i] + p[j-1,i]
                    rhs = div[j,i]

                    # Gauss-Seidel update
                    new_p = (sum_neighbors - rhs * dx2) / 4.0

                    # Apply SOR
                    p[j,i] = old_p + omega * (new_p - old_p)

        # Neumann boundary conditions (zero-gradient)
        p[:,0] = p[:,1]; p[:,-1] = p[:,-2]
        p[0,:] = p[1,:]; p[-1,:] = p[-2,:]

        # Check for convergence by calculating the residual
        for j in range(1, H-1):
            for i in range(1, W-1):
                if mask[j,i] == 1:
                    continue
                lap_p = (p[j,i+1] + p[j,i-1] + p[j+1,i] + p[j-1,i] - 4.0 * p[j,i]) * invdx2
                res = abs(lap_p - div[j,i])
                if res > max_residual:
                    max_residual = res
        residual = max_residual

        if residual < tol:
            break

    return p, residual

@njit(cache=True, fastmath=True)
def project(U,V,p,dx,mask):
    H,W=U.shape; inv2dx=0.5/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            if mask[j,i]==1:
                U[j,i]=0.0; V[j,i]=0.0
            else:
                U[j,i]-=(p[j,i+1]-p[j,i-1])*inv2dx
                V[j,i]-=(p[j+1,i]-p[j-1,i])*inv2dx
    U[:,0]=U[:,1]; U[:,-1]=U[:,-2]; U[0,:]=U[1,:]; U[-1,:]=U[-2]
    V[:,0]=V[:,1]; V[:,-1]=V[:,-2]; V[0,:]=V[1,:]; V[-1,:]=V[-2]
    return U,V

@njit(cache=True, fastmath=True)
def vorticity(U,V,dx):
    H,W=U.shape
    w=np.zeros_like(U); inv2dx=0.5/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            w[j,i]=(V[j,i+1]-V[j,i-1] - (U[j+1,i]-U[j-1,i]))*inv2dx
    return w

@njit(cache=True, fastmath=True)
def vorticity_confinement(U,V,dx,eps,mask):
    if eps<=0: return U,V
    H,W=U.shape
    w=vorticity(U,V,dx)
    Nx=np.zeros_like(U); Ny=np.zeros_like(U)
    for j in range(1,H-1):
        for i in range(1,W-1):
            Nx[j,i]=(abs(w[j,i+1])-abs(w[j,i-1]))*0.5
            Ny[j,i]=(abs(w[j+1,i])-abs(w[j-1,i]))*0.5
            nmag=sqrt(Nx[j,i]*Nx[j,i]+Ny[j,i]*Ny[j,i])+1e-12
            Nx[j,i]/=nmag; Ny[j,i]/=nmag
    for j in range(1,H-1):
        for i in range(1,W-1):
            if mask[j,i]==1: continue
            f=eps*dx*w[j,i]
            U[j,i]+=f*Ny[j,i]
            V[j,i]-=f*Nx[j,i]
    return U,V

@njit(cache=True, fastmath=True)
def strain_mag(U,V,dx):
    H,W=U.shape
    S=np.zeros_like(U)
    inv2dx=0.5/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            du_dx=(U[j,i+1]-U[j,i-1])*inv2dx
            dv_dy=(V[j+1,i]-V[j-1,i])*inv2dx
            du_dy=(U[j+1,i]-U[j-1,i])*inv2dx
            dv_dx=(V[j,i+1]-V[j,i-1])*inv2dx
            sxx=du_dx; syy=dv_dy; sxy=0.5*(du_dy+dv_dx)
            S[j,i]=np.sqrt(2*(sxx*sxx+syy*syy)+4*sxy*sxy)
    S[:,0]=S[:,1]; S[:,-1]=S[:,-2]; S[0,:]=S[1,:]; S[-1,:]=S[-2]
    return S

@njit(cache=True, fastmath=True)
def diffuse_vec_var(U,V,nu,dt,dx):
    H,W=U.shape; invdx2=1.0/(dx*dx)
    Uo=U.copy(); Vo=V.copy()
    for j in range(1,H-1):
        for i in range(1,W-1):
            lapU=(Uo[j,i+1]+Uo[j,i-1]+Uo[j+1,i]+Uo[j-1,i]-4*Uo[j,i])*invdx2
            lapV=(Vo[j,i+1]+Vo[j,i-1]+Vo[j+1,i]+Vo[j-1,i]-4*Vo[j,i])*invdx2
            U[j,i]=Uo[j,i]+dt*nu[j,i]*lapU
            V[j,i]=Vo[j,i]+dt*nu[j,i]*lapV
    U[:,0]=U[:,1]; U[:,-1]=U[:,-2]; U[0,:]=U[1,:]; U[-1,:]=U[-2]
    V[:,0]=V[:,1]; V[:,-1]=V[:,-2]; V[0,:]=V[1,:]; V[-1,:]=V[-2]
    return U,V

@njit(cache=True, fastmath=True)
def edt_chamfer(mask, dx):
    INF=1e9
    H,W=mask.shape
    D=np.full((H,W), INF, dtype=np.float32)
    for j in range(H):
        for i in range(W):
            if mask[j,i]==1: D[j,i]=0.0
    for j in range(H):
        for i in range(W):
            v=D[j,i]
            if i>0:   v=min(v, D[j, i-1]+dx)
            if j>0:   v=min(v, D[j-1, i]+dx)
            if i>0 and j>0: v=min(v, D[j-1,i-1]+1.4*dx)
            if i<W-1 and j>0: v=min(v, D[j-1,i+1]+1.4*dx)
            D[j,i]=v
    for j in range(H-1,-1,-1):
        for i in range(W-1,-1,-1):
            v=D[j,i]
            if i<W-1: v=min(v, D[j, i+1]+dx)
            if j<H-1: v=min(v, D[j+1, i]+dx)
            if i<W-1 and j<H-1: v=min(v, D[j+1,i+1]+1.4*dx)
            if i>0 and j<H-1: v=min(v, D[j+1,i-1]+1.4*dx)
            D[j,i]=v
    return D

@njit(fastmath=True, cache=True)
def diffuse_scalar_var(N, K, dt, dx):
    H,W = N.shape
    out = N.copy()
    invdx = 1.0/dx
    for j in range(1,H-1):
        for i in range(1,W-1):
            Ke = 0.5*(K[j,i]+K[j,i+1])
            Kw = 0.5*(K[j,i]+K[j,i-1])
            Kn = 0.5*(K[j,i]+K[j+1,i])
            Ks = 0.5*(K[j,i]+K[j-1,i])
            dNdxe = (N[j,i+1]-N[j,i])*invdx
            dNdxw = (N[j,i]-N[j,i-1])*invdx
            dNdyn = (N[j+1,i]-N[j,i])*invdx
            dNdys = (N[j,i]-N[j-1,i])*invdx
            flux = (Ke*dNdxe - Kw*dNdxw + Kn*dNdyn - Ks*dNdys)*invdx
            out[j,i] = N[j,i] + dt*flux
    out[:,0]=out[:,1]; out[:,-1]=out[:, -2]; out[0,:]=out[1,:]; out[-1,:]=out[-2]
    return out

@njit(fastmath=True, cache=True)
def deposit_gaussian_conservative(N, y, x, q, sigma, dx, obstacles):
    H,W=N.shape
    r=int(3.0*sigma/dx)+1; cy=int(y); cx=int(x)
    S=0.0
    for j in range(cy-r,cy+r+1):
        if j<0 or j>=H: continue
        for i in range(cx-r,cx+r+1):
            if i<0 or i>=W: continue
            if obstacles[j,i]!=0: continue
            dy=(j-y)*dx; dxm=(i-x)*dx
            S+=np.exp(-(dxm*dxm+dy*dy)/(2.0*sigma*sigma))
    if S<=0: return
    scale=q/S
    for j in range(cy-r,cy+r+1):
        if j<0 or j>=H: continue
        for i in range(cx-r,cx+r+1):
            if i<0 or i>=W: continue
            if obstacles[j,i]!=0: continue
            dy=(j-y)*dx; dxm=(i-x)*dx
            w=np.exp(-(dxm*dxm+dy*dy)/(2.0*sigma*sigma))
            N[j,i]+=scale*w