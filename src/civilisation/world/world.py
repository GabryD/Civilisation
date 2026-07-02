from __future__ import annotations

import numpy as np

from civilisation.config import CHUNK_SIZE
from civilisation.world.biomes import assign_biomes, compute_moisture, compute_temperature
from civilisation.world.heightmap import apply_water_mask, generate_heightmap
from civilisation.world.resources import find_spawn_zones, place_resources
from civilisation.world.rivers import carve_rivers
from civilisation.world.terrain import compute_terrain_properties
from civilisation.world.tiles import TileData


class World:
    def __init__(self, width: int, height: int, seed: int, resource_richness: float = 1.0):
        self.width = width
        self.height = height
        self.seed = seed
        self.resource_richness = resource_richness
        self.tiles = self._generate()
        self.spawn_points: list[tuple[int, int]] = []

    def _generate(self) -> TileData:
        elevation = generate_heightmap(self.width, self.height, self.seed)
        water = apply_water_mask(elevation)
        temperature = compute_temperature(elevation, self.height, self.seed)
        moisture = compute_moisture(elevation, self.seed)
        biomes = assign_biomes(elevation, temperature, moisture)
        resources = place_resources(biomes, elevation, self.seed)
        terrain = compute_terrain_properties(biomes, elevation, moisture, temperature, resources)
        is_river = carve_rivers(elevation, self.seed)
        terrain["is_river"] = is_river
        terrain["water_access"] = np.clip(
            terrain["water_access"] + is_river.astype(np.float32) * 0.5,
            0,
            1,
        )
        if self.resource_richness != 1.0:
            terrain["food_yield"] *= self.resource_richness
            terrain["ore_deposit"] *= self.resource_richness

        habitable = (~water) & (biomes >= 2) & ((resources & 1) > 0)
        return TileData(
            elevation=elevation,
            moisture=moisture,
            temperature=temperature,
            biome=biomes,
            resources=resources,
            habitable=habitable,
            **terrain,
        )

    def assign_spawns(self, count: int, positions: list[tuple[int, int] | None] | None = None) -> list[tuple[int, int]]:
        if positions and all(p is not None for p in positions):
            self.spawn_points = [(int(p[0]), int(p[1])) for p in positions if p]  # type: ignore
            return self.spawn_points

        self.spawn_points = find_spawn_zones(
            self.tiles.biome,
            self.tiles.resources,
            count,
            self.seed,
        )
        return self.spawn_points

    def get_chunk(self, chunk_x: int, chunk_y: int) -> tuple[int, int, int, int]:
        x0 = chunk_x * CHUNK_SIZE
        y0 = chunk_y * CHUNK_SIZE
        x1 = min(x0 + CHUNK_SIZE, self.width)
        y1 = min(y0 + CHUNK_SIZE, self.height)
        return x0, y0, x1, y1

    def chunk_count_x(self) -> int:
        return (self.width + CHUNK_SIZE - 1) // CHUNK_SIZE

    def chunk_count_y(self) -> int:
        return (self.height + CHUNK_SIZE - 1) // CHUNK_SIZE

    def is_land(self, x: int, y: int) -> bool:
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        return bool(self.tiles.habitable[y, x] or self.tiles.biome[y, x] >= 2)

    def biome_name_at(self, x: float, y: float) -> str:
        from civilisation.world.tiles import BIOME_NAMES, Biome

        ty, tx = self.tiles.sample(x, y)
        biome = Biome(int(self.tiles.biome[ty, tx]))
        return BIOME_NAMES.get(biome, "land")
