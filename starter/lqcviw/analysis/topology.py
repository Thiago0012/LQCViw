"""NCI samples from a regular scalar electron density grid (e/bohr³)."""
import numpy as np

from ..io.wavefunction import BOHR_ANGSTROM


def nci_samples(grid, density_floor=1e-7):
    density = grid.values
    if min(density.shape) < 5 or density.size > 500_000:
        raise ValueError("NCI exige pelo menos 5 pontos por eixo e no máximo 500 mil pontos")
    if not np.isfinite(density_floor) or density_floor <= 0:
        raise ValueError("limiar de densidade inválido")
    axes_bohr = grid.axes_angstrom / BOHR_ANGSTROM
    inverse = np.linalg.inv(axes_bohr)
    interior = (slice(2, -2),) * 3
    gradients = np.stack(np.gradient(density, edge_order=2), axis=-1)
    cartesian = gradients[interior] @ inverse.T
    hessian = np.empty(cartesian.shape[:-1] + (3, 3))
    for i in range(3):
        for j in range(i, 3):
            derivative = np.gradient(gradients[..., i], axis=j, edge_order=2)
            hessian[..., i, j] = hessian[..., j, i] = derivative[interior]
    rho = density[interior]
    mask = rho > density_floor
    physical = inverse @ hessian[mask] @ inverse.T
    lambda2 = np.linalg.eigvalsh(physical)[:, 1]
    reduced_gradient = np.linalg.norm(cartesian[mask], axis=1) / (
        2 * (3 * np.pi ** 2) ** (1 / 3) * rho[mask] ** (4 / 3)
    )
    return np.sign(lambda2) * rho[mask], reduced_gradient
