from __future__ import annotations

import pygame

from civilisation.config import CHUNK_SIZE
from civilisation.renderer.modes import RenderMode, apply_hillshade, biome_color
from civilisation.renderer.camera import Camera
from civilisation.world.chunk import ChunkCache
from civilisation.world.tiles import Biome
from civilisation.world.world import World


class TileMapRenderer:
    def __init__(self, world: World, camera: Camera):
        self.world = world
        self.camera = camera
        self._chunks = ChunkCache(world)
        self._last_lod = -1
        self._last_tile_px = 0
        self._last_mode: RenderMode | None = None
        self.render_mode = RenderMode.PIXEL

    def toggle_render_mode(self) -> RenderMode:
        self.render_mode = (
            RenderMode.SATELLITE
            if self.render_mode == RenderMode.PIXEL
            else RenderMode.PIXEL
        )
        self._chunks.clear()
        return self.render_mode

    def _maybe_invalidate_cache(self, lod: int, tile_px: int) -> None:
        if (
            lod != self._last_lod
            or abs(tile_px - self._last_tile_px) > 1
            or self.render_mode != self._last_mode
        ):
            self._chunks.clear()
            self._last_lod = lod
            self._last_tile_px = tile_px
            self._last_mode = self.render_mode

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((20, 20, 25))
        tile_px = self.camera.tile_px
        lod = self.camera.lod_level()
        self._maybe_invalidate_cache(lod, tile_px)
        vw, vh = self.camera.viewport_width, self.camera.viewport_height
        step = max(1, 2 ** lod)

        for cx, cy in self._chunks.visible_chunks(
            self.camera.x, self.camera.y, tile_px, vw, vh, lod
        ):
            chunk_surf = self._chunks.get_surface(cx, cy, lod, tile_px, self.render_mode)
            if chunk_surf is None:
                continue
            x0 = cx * CHUNK_SIZE
            y0 = cy * CHUNK_SIZE
            sx, sy = self.camera.world_to_screen(x0, y0)
            surface.blit(chunk_surf, (sx, sy))

    def render_agents(
        self,
        surface: pygame.Surface,
        agents: list,
        civ_colors: list[tuple[int, int, int]],
    ) -> None:
        if self.camera.lod_level() > 1:
            return
        tile_px = self.camera.tile_px
        radius = max(2, tile_px // 2)
        vw, vh = self.camera.viewport_width, self.camera.viewport_height
        for agent in agents:
            if not agent.alive:
                continue
            sx, sy = self.camera.world_to_screen(agent.x, agent.y)
            if sx < -radius or sy < -radius or sx > vw + radius or sy > vh + radius:
                continue
            color = civ_colors[agent.civ_index % len(civ_colors)]
            pygame.draw.circle(surface, color, (sx + radius // 2, sy + radius // 2), radius)

    def render_territory_markers(
        self,
        surface: pygame.Surface,
        settlements: list[tuple[float, float, tuple[int, int, int], str]],
    ) -> None:
        vw, vh = self.camera.viewport_width, self.camera.viewport_height
        marker_r = max(4, min(10, self.camera.tile_px))
        for x, y, color, name in settlements:
            sx, sy = self.camera.world_to_screen(x, y)
            if sx < -20 or sy < -20 or sx > vw + 20 or sy > vh + 20:
                continue
            pygame.draw.circle(surface, color, (sx, sy), marker_r, 2)
