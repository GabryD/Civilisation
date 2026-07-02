from __future__ import annotations

import pytest

from civilisation.engine.clock import SimulationClock
from civilisation.renderer.camera import Camera


def test_zoom_anchored_to_cursor():
    cam = Camera(800, 600)
    cam.x = 100.0
    cam.y = 50.0
    cam.zoom = 1.0
    mx, my = 400, 300
    wx_before, wy_before = cam.screen_to_world(mx, my)
    cam.adjust_zoom(0.5, mx, my)
    wx_after, wy_after = cam.screen_to_world(mx, my)
    assert abs(wx_before - wx_after) < 0.01
    assert abs(wy_before - wy_after) < 0.01


def test_different_seeds_produce_different_worlds():
    from civilisation.world.world import World

    w1 = World(256, 256, seed=42)
    w2 = World(256, 256, seed=99)
    assert w1.tiles.elevation[50, 50] != w2.tiles.elevation[50, 50]


def test_same_seed_produces_identical_worlds():
    from civilisation.world.world import World

    w1 = World(256, 256, seed=42)
    w2 = World(256, 256, seed=42)
    assert w1.tiles.elevation[50, 50] == w2.tiles.elevation[50, 50]


def test_sim_clock_decoupled_from_frame_rate():
    clock = SimulationClock(ticks_per_second=240.0)
    clock.set_speed(1.0)
    ticks_60fps = sum(clock.advance(1 / 60) for _ in range(60))
    clock.reset()
    ticks_30fps = sum(clock.advance(1 / 30) for _ in range(30))
    assert ticks_60fps == ticks_30fps == 240
