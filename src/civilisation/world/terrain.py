from __future__ import annotations

import numpy as np

from civilisation.world.tiles import Biome


def compute_terrain_properties(
    biomes: np.ndarray,
    elevation: np.ndarray,
    moisture: np.ndarray,
    temperature: np.ndarray,
    resources: np.ndarray,
) -> dict[str, np.ndarray]:
    h, w = biomes.shape
    fertility = np.zeros((h, w), dtype=np.float32)
    traversal = np.ones((h, w), dtype=np.float32)
    water_access = np.zeros((h, w), dtype=np.float32)
    shelter = np.zeros((h, w), dtype=np.float32)
    disease_risk = np.zeros((h, w), dtype=np.float32)
    flood_risk = np.zeros((h, w), dtype=np.float32)
    visibility = np.ones((h, w), dtype=np.float32)
    resource_abundance = np.zeros((h, w), dtype=np.float32)

    land = biomes >= Biome.BEACH
    fertility[land] = 0.3 + moisture[land] * 0.4 + (1.0 - np.abs(temperature[land] - 0.5)) * 0.2
    fertility[biomes == Biome.FOREST] += 0.15
    fertility[biomes == Biome.GRASSLAND] += 0.1
    fertility[biomes == Biome.DESERT] *= 0.3
    fertility[biomes == Biome.TUNDRA] *= 0.4
    fertility[biomes == Biome.MOUNTAIN] *= 0.2

    traversal[biomes == Biome.MOUNTAIN] = 3.0
    traversal[biomes == Biome.WETLAND] = 2.0
    traversal[biomes == Biome.FOREST] = 1.5
    traversal[biomes == Biome.DESERT] = 1.3
    traversal[biomes >= Biome.DEEP_WATER] = 5.0
    traversal[biomes == Biome.SHALLOW_WATER] = 2.5

    water_access[biomes >= Biome.SHALLOW_WATER] = 1.0
    water_access[land & (moisture > 0.6)] = 0.7
    water_access[land & (moisture > 0.4)] = 0.4
    water_access[land] = np.maximum(water_access[land], 0.1)

    shelter[biomes == Biome.FOREST] = 0.8
    shelter[biomes == Biome.MOUNTAIN] = 0.7
    shelter[biomes == Biome.BOREAL] = 0.5
    shelter[biomes == Biome.GRASSLAND] = 0.2
    shelter[biomes == Biome.DESERT] = 0.1

    disease_risk[biomes == Biome.WETLAND] = 0.6
    disease_risk[biomes == Biome.TROPICAL] = 0.5
    disease_risk[moisture > 0.75] += 0.2
    disease_risk[temperature > 0.7] += 0.15

    flood_risk[elevation < 0.35] = 0.5
    flood_risk[(elevation >= 0.35) & (elevation < 0.42)] = 0.25
    flood_risk[biomes == Biome.WETLAND] += 0.3

    visibility[biomes == Biome.FOREST] = 0.5
    visibility[biomes == Biome.MOUNTAIN] = 0.7
    visibility[biomes == Biome.DESERT] = 1.0

    resource_abundance = np.where(resources > 0, 0.5, 0.0).astype(np.float32)
    resource_abundance[resources & 1] += 0.3
    resource_abundance[resources & 8] += 0.2
    resource_abundance[resources & 2] += 0.15

    food_yield = np.where(resources & 1, 1.0, fertility * 0.3).astype(np.float32)
    food_yield[biomes < Biome.BEACH] = 0.0

    ore_deposit = np.where(resources & (2 | 4), 1.0, 0.0).astype(np.float32)
    oil_deposit = np.where(
        (biomes == Biome.DESERT) & (elevation < 0.5) & (elevation > 0.25),
        0.3,
        0.0,
    ).astype(np.float32)

    return {
        "fertility": np.clip(fertility, 0, 1),
        "traversal_cost": traversal,
        "water_access": np.clip(water_access, 0, 1),
        "shelter_quality": np.clip(shelter, 0, 1),
        "disease_risk": np.clip(disease_risk, 0, 1),
        "flood_risk": np.clip(flood_risk, 0, 1),
        "visibility": np.clip(visibility, 0, 1),
        "resource_abundance": np.clip(resource_abundance, 0, 1),
        "food_yield": np.clip(food_yield, 0, 2),
        "ore_deposit": ore_deposit,
        "oil_deposit": oil_deposit,
        "wood_stock": np.where(biomes == Biome.FOREST, 1.0, 0.2).astype(np.float32),
        "fish_stock": np.where(biomes >= Biome.SHALLOW_WATER, 0.8, 0.0).astype(np.float32),
        "is_river": np.zeros((h, w), dtype=bool),
    }
