from __future__ import annotations

import numpy as np

from civilisation.world.tiles import Biome

RES_FOOD = 1
RES_STONE = 2
RES_IRON = 4
RES_WOOD = 8
RES_GOLD = 16
RES_FISH = 32
RES_COAL = 64
RES_OIL = 128


def place_resources(
    biomes: np.ndarray,
    elevation: np.ndarray,
    seed: int,
) -> np.ndarray:
    rng = np.random.default_rng(seed + 5555)
    h, w = biomes.shape
    resources = np.zeros((h, w), dtype=np.uint8)

    land = biomes >= Biome.BEACH
    food_mask = land & np.isin(
        biomes,
        [Biome.GRASSLAND, Biome.FOREST, Biome.WETLAND, Biome.TROPICAL],
    )
    resources[food_mask & (rng.random((h, w)) < 0.35)] |= RES_FOOD

    stone_mask = land & (elevation > 0.55)
    resources[stone_mask & (rng.random((h, w)) < 0.2)] |= RES_STONE

    iron_mask = land & (biomes == Biome.MOUNTAIN)
    resources[iron_mask & (rng.random((h, w)) < 0.15)] |= RES_IRON

    wood_mask = land & np.isin(biomes, [Biome.FOREST, Biome.BOREAL, Biome.TROPICAL])
    resources[wood_mask & (rng.random((h, w)) < 0.4)] |= RES_WOOD

    gold_mask = land & (elevation > 0.65) & (elevation < 0.78)
    resources[gold_mask & (rng.random((h, w)) < 0.03)] |= RES_GOLD

    # Fish along coasts and shallow water adjacent to land
    coast = np.isin(biomes, [Biome.BEACH, Biome.SHALLOW_WATER])
    resources[coast & (rng.random((h, w)) < 0.45)] |= RES_FISH

    # Coal near hills (mid-high elevation, non-mountain)
    coal_mask = land & (elevation > 0.5) & (elevation < 0.72) & (biomes != Biome.MOUNTAIN)
    resources[coal_mask & (rng.random((h, w)) < 0.12)] |= RES_COAL

    # Oil in low-elevation geological basins (desert / savanna-like zones)
    oil_mask = land & (elevation < 0.45) & np.isin(biomes, [Biome.DESERT, Biome.GRASSLAND])
    resources[oil_mask & (rng.random((h, w)) < 0.04)] |= RES_OIL

    return resources


def find_spawn_zones(
    biomes: np.ndarray,
    resources: np.ndarray,
    count: int,
    seed: int,
    *,
    existing: list[tuple[int, int]] | None = None,
) -> list[tuple[int, int]]:
    rng = np.random.default_rng(seed + 12345)
    h, w = biomes.shape
    habitable = (
        np.isin(biomes, [Biome.GRASSLAND, Biome.FOREST, Biome.BOREAL, Biome.TROPICAL])
        & ((resources & RES_FOOD) > 0)
    )
    ys, xs = np.where(habitable)
    if len(xs) == 0:
        ys, xs = np.where(biomes >= Biome.BEACH)

    indices = rng.choice(len(xs), size=min(count * 20, len(xs)), replace=False)
    candidates = [(int(xs[i]), int(ys[i])) for i in indices]
    chosen: list[tuple[int, int]] = list(existing or [])
    min_dist = min(w, h) // 10

    for cx, cy in candidates:
        if len(chosen) >= count:
            break
        if all(abs(cx - px) + abs(cy - py) > min_dist for px, py in chosen):
            chosen.append((cx, cy))

    while len(chosen) < count and candidates:
        chosen.append(candidates[len(chosen) % len(candidates)])

    return chosen[:count]
