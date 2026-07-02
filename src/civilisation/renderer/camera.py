from __future__ import annotations

import pygame

from civilisation.config import TILE_SIZE
from civilisation.world.tiles import BIOME_COLORS, Biome
from civilisation.world.world import World


class Camera:
    ZOOM_MIN = 0.25
    ZOOM_MAX = 8.0

    def __init__(self, viewport_width: int, viewport_height: int):
        self.viewport_width = viewport_width
        self.viewport_height = viewport_height
        self.x = 0.0
        self.y = 0.0
        self.zoom = 1.0
        self.target_zoom = 1.0
        self.target_x: float | None = None
        self.target_y: float | None = None
        self.lerp_speed = 0.08
        self.zoom_lerp_speed = 0.15

    @property
    def tile_px(self) -> int:
        return max(1, int(TILE_SIZE * self.zoom))

    def lod_level(self) -> int:
        """0 = full detail, higher = coarser aggregation for distant zoom."""
        if self.zoom >= 1.5:
            return 0
        if self.zoom >= 0.75:
            return 1
        if self.zoom >= 0.4:
            return 2
        return 3

    def scale_name(self) -> str:
        z = self.zoom
        if z >= 4.0:
            return "village"
        if z >= 1.5:
            return "region"
        if z >= 0.6:
            return "country"
        if z >= 0.3:
            return "continental"
        return "world"

    def world_to_screen(self, wx: float, wy: float) -> tuple[int, int]:
        tile_px = max(1, int(TILE_SIZE * self.zoom))
        sx = int((wx - self.x) * tile_px)
        sy = int((wy - self.y) * tile_px)
        return sx, sy

    def screen_to_world(self, sx: int, sy: int) -> tuple[float, float]:
        tile_px = max(1, int(TILE_SIZE * self.zoom))
        wx = sx / tile_px + self.x
        wy = sy / tile_px + self.y
        return wx, wy

    def set_target(self, wx: float, wy: float) -> None:
        self.target_x = wx
        self.target_y = wy

    def update(self) -> None:
        if self.target_x is not None and self.target_y is not None:
            self.x += (self.target_x - self.x) * self.lerp_speed
            self.y += (self.target_y - self.y) * self.lerp_speed
        if abs(self.zoom - self.target_zoom) > 0.001:
            self.zoom += (self.target_zoom - self.zoom) * self.zoom_lerp_speed
        else:
            self.zoom = self.target_zoom

    def center_on(self, wx: float, wy: float) -> None:
        tile_px = max(1, int(TILE_SIZE * self.zoom))
        visible_tiles_x = self.viewport_width / tile_px
        visible_tiles_y = self.viewport_height / tile_px
        self.x = wx - visible_tiles_x / 2
        self.y = wy - visible_tiles_y / 2
        self.target_x = None
        self.target_y = None

    def handle_scroll(self, dx: int, dy: int) -> None:
        tile_px = max(1, int(TILE_SIZE * self.zoom))
        self.x -= dx / tile_px
        self.y -= dy / tile_px
        self.target_x = None
        self.target_y = None

    def adjust_zoom(
        self,
        delta: float,
        screen_x: float | None = None,
        screen_y: float | None = None,
    ) -> None:
        """Zoom toward the point under the cursor (or viewport centre)."""
        if screen_x is None:
            screen_x = self.viewport_width / 2
        if screen_y is None:
            screen_y = self.viewport_height / 2

        old_zoom = self.zoom
        new_zoom = max(self.ZOOM_MIN, min(self.ZOOM_MAX, old_zoom + delta))
        if new_zoom == old_zoom:
            return

        # Keep the world tile under the cursor fixed on screen.
        wx, wy = self.screen_to_world(int(screen_x), int(screen_y))
        self.target_zoom = new_zoom
        self.zoom = new_zoom
        tile_px = max(1, int(TILE_SIZE * self.zoom))
        self.x = wx - screen_x / tile_px
        self.y = wy - screen_y / tile_px
        self.target_x = None
        self.target_y = None
