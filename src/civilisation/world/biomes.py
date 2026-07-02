from __future__ import annotations

import numpy as np

from civilisation.config import SEA_LEVEL
from civilisation.world.heightmap import generate_noise_map
from civilisation.world.tiles import Biome


def compute_temperature(elevation: np.ndarray, height: int, seed: int = 0) -> np.ndarray:
    """Latitude gradient plus elevation lapse rate, perturbed by seeded noise."""
    lat = np.linspace(1.0, 0.0, height, dtype=np.float32)[:, np.newaxis]
    lat = np.broadcast_to(lat, elevation.shape)
    temp = lat * 0.7 + (1.0 - elevation) * 0.1
    temp -= np.clip(elevation - 0.75, 0, None) * 0.5
    if seed:
        noise = generate_noise_map(
            elevation.shape[1], elevation.shape[0], seed + 2000, scale=200.0, octaves=2
        )
        temp += (noise - 0.5) * 0.15
    return np.clip(temp, 0.0, 1.0)


def compute_moisture(elevation: np.ndarray, seed: int) -> np.ndarray:
    """Multi-octave moisture noise combined with coastal and elevation effects."""
    h, w = elevation.shape
    noise = generate_noise_map(w, h, seed + 999, scale=140.0, octaves=4)
    moisture = noise * 0.55 + (1.0 - elevation) * 0.25
    moisture = np.where(elevation < SEA_LEVEL, 1.0, moisture)
    return np.clip(moisture, 0.0, 1.0)


def assign_biomes(
    elevation: np.ndarray,
    temperature: np.ndarray,
    moisture: np.ndarray,
) -> np.ndarray:
    biomes = np.full(elevation.shape, Biome.GRASSLAND, dtype=np.int8)

    water = elevation < SEA_LEVEL
    shallow = water & (elevation > SEA_LEVEL - 0.05)
    deep = water & ~shallow
    biomes[deep] = Biome.DEEP_WATER
    biomes[shallow] = Biome.SHALLOW_WATER

    land = ~water
    beach = land & (elevation < SEA_LEVEL + 0.03)
    biomes[beach] = Biome.BEACH

    land_not_beach = land & ~beach
    mountain = land_not_beach & (elevation > 0.78)
    biomes[mountain] = Biome.MOUNTAIN

    normal = land_not_beach & ~mountain
    cold = normal & (temperature < 0.25)
    biomes[cold] = Biome.TUNDRA

    hot_dry = normal & (temperature > 0.65) & (moisture < 0.35)
    biomes[hot_dry] = Biome.DESERT

    wet = normal & (moisture > 0.7) & (temperature > 0.4)
    biomes[wet] = Biome.WETLAND

    tropical = normal & (temperature > 0.7) & (moisture > 0.45) & (moisture <= 0.7)
    biomes[tropical] = Biome.TROPICAL

    forest = normal & (moisture > 0.45) & (temperature < 0.55) & (biomes == Biome.GRASSLAND)
    biomes[forest] = Biome.FOREST

    boreal = normal & (temperature < 0.45) & (moisture > 0.35) & (biomes == Biome.GRASSLAND)
    biomes[boreal] = Biome.BOREAL

    return biomes
