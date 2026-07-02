from __future__ import annotations

from pathlib import Path

import pygame

from civilisation.config import PROJECT_ROOT
from civilisation.engine.save_load import ReplayStore
from civilisation.engine.tick import SimulationEngine
from civilisation.renderer.camera import Camera
from civilisation.renderer.tile_map import TileMapRenderer
from civilisation.scenario.loader import load_scenario
from civilisation.video.overlays import OverlayRenderer
from civilisation.video.recorder import VideoRecorder


class ReplayRenderer:
    """Render a saved replay file to MP4 without running live simulation."""

    def __init__(
        self,
        scenario_path: str | Path,
        replay_path: str | Path,
        output_path: str | Path | None = None,
    ):
        self.scenario = load_scenario(scenario_path)
        self.replay = ReplayStore.load(replay_path)
        self.output_path = output_path or self.scenario.video.output_path

    def render(self) -> Path:
        w = self.scenario.video.width
        h = self.scenario.video.height
        pygame.init()
        surface = pygame.Surface((w, h))
        engine = SimulationEngine(self.scenario)
        camera = Camera(w, h)
        camera.zoom = 1.5
        renderer = TileMapRenderer(engine.world, camera)
        overlays = OverlayRenderer(self.scenario.video.overlay_style)
        recorder = VideoRecorder(self.output_path, w, h, self.scenario.video.fps)
        recorder.start()

        civ_colors = [c.color for c in engine.agent_manager.civs]

        for snap in self.replay.snapshots:
            engine.state.tick = snap.tick
            engine.state.year = snap.year
            camera.center_on(snap.camera_x, snap.camera_y)
            renderer.render(surface)
            overlays.render(surface, engine)
            recorder.write_frame(surface)

        path = recorder.stop()
        pygame.quit()
        return path
