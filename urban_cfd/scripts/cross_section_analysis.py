import numpy as np

def find_target_vehicle(vehicles, px, py):
    if not vehicles:
        return None, None
    return vehicles[0], (px[0], py[0])  # Primer vehículo

def analyze_and_plot_cross_section(ax, vehicle, field, extent, res):
    # Corte simple transversal (línea perp. a trayectoria)
    x, y = vehicle.pos_world()
    # Calcular dirección de la trayectoria
    if len(vehicle.P) > 1:
        dx_dir = vehicle.P[1][0] - vehicle.P[0][0]
        dy_dir = vehicle.P[1][1] - vehicle.P[0][1]
        mag = np.sqrt(dx_dir**2 + dy_dir**2)
        if mag > 0:
            dx_dir /= mag
            dy_dir /= mag
        else:
            dx_dir, dy_dir = 1, 0
    else:
        dx_dir, dy_dir = 1, 0  # Default east

    # Vector perpendicular
    perp_x, perp_y = -dy_dir, dx_dir

    # Línea transversal de 100m
    line_x = [x - 50*perp_x, x + 50*perp_x]
    line_y = [y - 50*perp_y, y + 50*perp_y]
    ax.plot(line_x, line_y, 'w--', lw=1, alpha=0.5)  # Línea blanca

    # Perfil a lo largo de la línea
    dist = np.linspace(-50, 50, 101)
    prof = []
    for d in dist:
        world_x = x + d * perp_x
        world_y = y + d * perp_y
        # Convertir a índices de grid
        j = int((extent[3] - world_y) / res)
        i = int((world_x - extent[0]) / res)
        if 0 <= j < field.shape[0] and 0 <= i < field.shape[1]:
            prof.append(field[j, i])
        else:
            prof.append(0.0)

    # Eje derecho para perfil
    ax_twin = ax.twinx()
    ax_twin.plot(dist, prof, 'c-', lw=2, label='Plume Profile')
    ax_twin.set_ylabel('NO₂ [µg/m³]', color='c')
    ax_twin.tick_params(axis='y', labelcolor='c')
    return [ax_twin]

def clear_analysis_plots(elements):
    for el in elements:
        el.remove()
