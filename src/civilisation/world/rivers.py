from __future__ import annotations

import numpy as np

from civilisation.config import SEA_LEVEL


def carve_rivers(elevation: np.ndarray, seed: int, count: int = 12) -> np.ndarray:
    """Mark river tiles flowing downhill toward sea."""
    rng = np.random.default_rng(seed + 7777)
    h, w = elevation.shape
    is_river = np.zeros((h, w), dtype=bool)
    land = elevation >= SEA_LEVEL
    if not land.any():
        return is_river

    ys, xs = np.where(land & (elevation > 0.45))
    if len(xs) == 0:
        return is_river

    for _ in range(count):
        idx = rng.integers(0, len(xs))
        x, y = int(xs[idx]), int(ys[idx])
        for _step in range(500):
            if elevation[y, x] < SEA_LEVEL:
                break
            is_river[y, x] = True
            best = None
            best_e = elevation[y, x]
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and elevation[ny, nx] < best_e:
                        best_e = elevation[ny, nx]
                        best = (nx, ny)
            if best is None:
                break
            x, y = best
    return is_river
