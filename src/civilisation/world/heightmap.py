from __future__ import annotations

import numpy as np
from opensimplex import OpenSimplex

from civilisation.config import SEA_LEVEL

# Generate terrain at this resolution (per axis) then upscale — keeps load times under ~3s.
_LOW_RES_TARGET = 256


def generate_noise_map(
    width: int,
    height: int,
    seed: int,
    *,
    scale: float = 140.0,
    octaves: int = 4,
) -> np.ndarray:
    """Seeded multi-octave Simplex noise in [0, 1], generated at low res then upscaled."""
    factor = max(1, max(width, height) // _LOW_RES_TARGET)
    low_w = max(2, (width + factor - 1) // factor)
    low_h = max(2, (height + factor - 1) // factor)
    small = _generate_heightmap_raw(low_w, low_h, seed, scale=scale, octaves=octaves)
    return _bilinear_upscale(small, height, width).astype(np.float32)


def generate_heightmap(
    width: int,
    height: int,
    seed: int,
    *,
    scale: float = 180.0,
    octaves: int = 4,
) -> np.ndarray:
    factor = max(1, max(width, height) // _LOW_RES_TARGET)
    low_w = max(2, (width + factor - 1) // factor)
    low_h = max(2, (height + factor - 1) // factor)
    small = _generate_heightmap_raw(low_w, low_h, seed, scale=scale, octaves=octaves)
    upscaled = _bilinear_upscale(small, height, width)
    return upscaled.astype(np.float32)


def _bilinear_upscale(small: np.ndarray, target_h: int, target_w: int) -> np.ndarray:
    """Smooth upscale — avoids blocky chunk-like artefacts from np.repeat."""
    sh, sw = small.shape
    if sh == target_h and sw == target_w:
        return small.copy()
    y_idx = np.linspace(0, sh - 1, target_h)
    x_idx = np.linspace(0, sw - 1, target_w)
    y0 = np.floor(y_idx).astype(np.intp)
    x0 = np.floor(x_idx).astype(np.intp)
    y1 = np.clip(y0 + 1, 0, sh - 1)
    x1 = np.clip(x0 + 1, 0, sw - 1)
    wy = (y_idx - y0).astype(np.float64)
    wx = (x_idx - x0).astype(np.float64)
    out = np.empty((target_h, target_w), dtype=np.float64)
    for i, (ya, yb, fy) in enumerate(zip(y0, y1, wy)):
        row_a = small[ya]
        row_b = small[yb]
        c00 = row_a[x0]
        c10 = row_a[x1]
        c01 = row_b[x0]
        c11 = row_b[x1]
        out[i] = (
            c00 * (1 - wx) * (1 - fy)
            + c10 * wx * (1 - fy)
            + c01 * (1 - wx) * fy
            + c11 * wx * fy
        )
    return out


def _generate_heightmap_raw(
    width: int,
    height: int,
    seed: int,
    *,
    scale: float,
    octaves: int,
) -> np.ndarray:
    noise = OpenSimplex(seed)
    xs = np.arange(width, dtype=np.float64)
    ys = np.arange(height, dtype=np.float64)

    elevation = np.zeros((height, width), dtype=np.float64)
    amplitude = 1.0
    frequency = 1.0
    max_amp = 0.0
    rng = np.random.default_rng(seed)

    for _ in range(octaves):
        ox, oy = rng.random() * 10000, rng.random() * 10000
        inv_scale = (scale / frequency) ** -1
        for y in range(height):
            ny = (ys[y] + oy) * inv_scale
            for x in range(width):
                nx = (xs[x] + ox) * inv_scale
                elevation[y, x] += noise.noise2(nx, ny) * amplitude
        max_amp += amplitude
        amplitude *= 0.5
        frequency *= 2.0

    elevation = (elevation / max_amp + 1.0) / 2.0
    return elevation


def apply_water_mask(elevation: np.ndarray, sea_level: float = SEA_LEVEL) -> np.ndarray:
    """Return water mask (True = water). Simple sea-level threshold."""
    return elevation < sea_level
