from __future__ import annotations

from dataclasses import dataclass

import pygame

from civilisation.config import CHUNK_SIZE
from civilisation.renderer.modes import RenderMode, apply_hillshade, biome_color
from civilisation.world.tiles import Biome
from civilisation.world.world import World


@dataclass(frozen=True)
class ChunkKey:
    cx: int
    cy: int
    lod: int
    mode: RenderMode


class ChunkCache:
    """Pre-rendered chunk surfaces keyed by (chunk_x, chunk_y, lod, mode)."""

    def __init__(self, world: World):
        self.world = world
        self._cache: dict[ChunkKey, pygame.Surface] = {}
        self._max_entries = 128

    def clear(self) -> None:
        self._cache.clear()

    def get_surface(
        self,
        cx: int,
        cy: int,
        lod: int,
        tile_px: int,
        mode: RenderMode,
    ) -> pygame.Surface | None:
        key = ChunkKey(cx, cy, lod, mode)
        if key in self._cache:
            return self._cache[key]
        surf = self._build_chunk(cx, cy, lod, tile_px, mode)
        if surf is not None:
            if len(self._cache) >= self._max_entries:
                oldest = next(iter(self._cache))
                del self._cache[oldest]
            self._cache[key] = surf
        return surf

    def _tile_color(self, x: int, y: int, biome: Biome, mode: RenderMode) -> tuple[int, int, int]:
        color = biome_color(biome, mode)
        if mode != RenderMode.SATELLITE:
            return color
        elev = float(self.world.tiles.elevation[y, x])
        h, w = self.world.tiles.elevation.shape
        ex = min(w - 1, x + 1)
        ey = min(h - 1, y + 1)
        slope = abs(float(self.world.tiles.elevation[y, ex]) - elev) + abs(
            float(self.world.tiles.elevation[ey, x]) - elev
        )
        return apply_hillshade(color, elev, slope)

    def _build_chunk(
        self, cx: int, cy: int, lod: int, tile_px: int, mode: RenderMode
    ) -> pygame.Surface | None:
        x0, y0, x1, y1 = self.world.get_chunk(cx, cy)
        if x0 >= self.world.width or y0 >= self.world.height:
            return None

        step = max(1, 2 ** lod)
        cw = max(1, (x1 - x0 + step - 1) // step)
        ch = max(1, (y1 - y0 + step - 1) // step)
        px = max(1, tile_px * step)
        surf = pygame.Surface((cw * px, ch * px))
        biomes = self.world.tiles.biome
        rivers = self.world.tiles.is_river

        for j, y in enumerate(range(y0, y1, step)):
            for i, x in enumerate(range(x0, x1, step)):
                biome = Biome(int(biomes[y, x]))
                color = self._tile_color(x, y, biome, mode)
                if lod == 0 and rivers[y, x]:
                    if mode == RenderMode.PIXEL:
                        color = (
                            min(255, color[0] + 10),
                            min(255, color[1] + 20),
                            min(255, color[2] + 40),
                        )
                    else:
                        color = (40, 100, 160)
                rect = pygame.Rect(i * px, j * px, px + 1, px + 1)
                pygame.draw.rect(surf, color, rect)
        return surf

    def visible_chunks(
        self, cam_x: float, cam_y: float, tile_px: int, vw: int, vh: int, lod: int
    ) -> list[tuple[int, int]]:
        step = max(1, 2 ** lod)
        eff_px = tile_px * step
        start_cx = max(0, int(cam_x) // CHUNK_SIZE - 1)
        start_cy = max(0, int(cam_y) // CHUNK_SIZE - 1)
        end_cx = min(
            self.world.chunk_count_x(),
            int((cam_x + vw / eff_px) / CHUNK_SIZE) + 2,
        )
        end_cy = min(
            self.world.chunk_count_y(),
            int((cam_y + vh / eff_px) / CHUNK_SIZE) + 2,
        )
        return [(cx, cy) for cx in range(start_cx, end_cx) for cy in range(start_cy, end_cy)]
