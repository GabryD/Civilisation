from __future__ import annotations

import enum
from dataclasses import dataclass

import numpy as np


class Biome(enum.IntEnum):
    DEEP_WATER = 0
    SHALLOW_WATER = 1
    BEACH = 2
    GRASSLAND = 3
    FOREST = 4
    BOREAL = 5
    DESERT = 6
    TUNDRA = 7
    WETLAND = 8
    TROPICAL = 9
    MOUNTAIN = 10


BIOME_COLORS: dict[Biome, tuple[int, int, int]] = {
    Biome.DEEP_WATER: (20, 60, 140),
    Biome.SHALLOW_WATER: (50, 120, 200),
    Biome.BEACH: (210, 195, 140),
    Biome.GRASSLAND: (90, 160, 70),
    Biome.FOREST: (40, 110, 45),
    Biome.BOREAL: (60, 90, 70),
    Biome.DESERT: (210, 185, 120),
    Biome.TUNDRA: (180, 190, 175),
    Biome.WETLAND: (70, 130, 90),
    Biome.TROPICAL: (30, 140, 60),
    Biome.MOUNTAIN: (120, 115, 110),
}

BIOME_NAMES: dict[Biome, str] = {
    Biome.DEEP_WATER: "deep water",
    Biome.SHALLOW_WATER: "shallow water",
    Biome.BEACH: "beach",
    Biome.GRASSLAND: "grassland",
    Biome.FOREST: "forest",
    Biome.BOREAL: "boreal forest",
    Biome.DESERT: "desert",
    Biome.TUNDRA: "tundra",
    Biome.WETLAND: "wetland",
    Biome.TROPICAL: "jungle",
    Biome.MOUNTAIN: "mountain",
}


@dataclass
class TileData:
    elevation: np.ndarray
    moisture: np.ndarray
    temperature: np.ndarray
    biome: np.ndarray
    resources: np.ndarray  # bit flags: food, stone, iron, wood, gold, fish, coal, oil
    habitable: np.ndarray
    fertility: np.ndarray
    traversal_cost: np.ndarray
    water_access: np.ndarray
    shelter_quality: np.ndarray
    disease_risk: np.ndarray
    flood_risk: np.ndarray
    visibility: np.ndarray
    resource_abundance: np.ndarray
    food_yield: np.ndarray
    ore_deposit: np.ndarray
    oil_deposit: np.ndarray
    wood_stock: np.ndarray
    fish_stock: np.ndarray
    is_river: np.ndarray
    # Dynamic simulation fields (mutated during play)
    terrain_type: np.ndarray | None = None
    building: np.ndarray | None = None
    owner_faction_id: np.ndarray | None = None
    road: np.ndarray | None = None

    def __post_init__(self) -> None:
        h, w = self.elevation.shape
        if self.terrain_type is None:
            self.terrain_type = self.biome.copy()
        if self.building is None:
            self.building = np.zeros((h, w), dtype=np.int16)
        if self.owner_faction_id is None:
            self.owner_faction_id = np.full((h, w), -1, dtype=np.int16)
        if self.road is None:
            self.road = np.zeros((h, w), dtype=bool)

    def tile_index(self, x: int, y: int) -> tuple[int, int]:
        return max(0, min(self.elevation.shape[1] - 1, x)), max(
            0, min(self.elevation.shape[0] - 1, y)
        )

    def sample(self, x: float, y: float) -> int:
        tx, ty = self.tile_index(int(x), int(y))
        return ty, tx
