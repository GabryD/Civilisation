from __future__ import annotations

import enum

from civilisation.world.tiles import Biome


class RenderMode(enum.Enum):
    PIXEL = "pixel"
    SATELLITE = "satellite"


def _hex(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


PIXEL_BIOME_COLORS: dict[Biome, tuple[int, int, int]] = {
    Biome.DEEP_WATER: _hex("#1a6699"),
    Biome.SHALLOW_WATER: _hex("#3a9ecc"),
    Biome.BEACH: _hex("#e8d5a0"),
    Biome.GRASSLAND: _hex("#5a8f3c"),
    Biome.FOREST: _hex("#2d6a2d"),
    Biome.BOREAL: _hex("#2d6a2d"),
    Biome.DESERT: _hex("#c8a84b"),
    Biome.TUNDRA: _hex("#ddeeff"),
    Biome.WETLAND: _hex("#4a7a5a"),
    Biome.TROPICAL: _hex("#2d6a2d"),
    Biome.MOUNTAIN: _hex("#8b7355"),
}

SATELLITE_BIOME_COLORS: dict[Biome, tuple[int, int, int]] = {
    Biome.DEEP_WATER: _hex("#1a5f8a"),
    Biome.SHALLOW_WATER: _hex("#2a7faa"),
    Biome.BEACH: _hex("#d4c4a0"),
    Biome.GRASSLAND: _hex("#8db36a"),
    Biome.FOREST: _hex("#3a6b2a"),
    Biome.BOREAL: _hex("#4a7a3a"),
    Biome.DESERT: _hex("#d4b483"),
    Biome.TUNDRA: _hex("#c8d8e8"),
    Biome.WETLAND: _hex("#5a8a5a"),
    Biome.TROPICAL: _hex("#3a7a2a"),
    Biome.MOUNTAIN: _hex("#9c8c7a"),
}

ROAD_COLOR_PIXEL = _hex("#8b6914")
RIVER_COLOR_PIXEL = (58, 120, 200)
ROAD_COLOR_SATELLITE = (140, 140, 140)


def biome_color(biome: Biome, mode: RenderMode) -> tuple[int, int, int]:
    palette = PIXEL_BIOME_COLORS if mode == RenderMode.PIXEL else SATELLITE_BIOME_COLORS
    return palette.get(biome, (100, 100, 100))


def apply_hillshade(
    color: tuple[int, int, int],
    elevation: float,
    slope: float,
) -> tuple[int, int, int]:
    """Northwest light source hillshading for satellite mode."""
    light = 0.55 + elevation * 0.25 - slope * 0.35
    light = max(0.35, min(1.25, light))
    return (
        min(255, int(color[0] * light)),
        min(255, int(color[1] * light)),
        min(255, int(color[2] * light)),
    )
