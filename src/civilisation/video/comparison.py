from __future__ import annotations

from pathlib import Path

import pygame

from civilisation.config import PROJECT_ROOT
from civilisation.engine.tick import SimulationEngine
from civilisation.renderer.camera import Camera
from civilisation.renderer.tile_map import TileMapRenderer
from civilisation.scenario.loader import load_scenario
from civilisation.video.overlays import OverlayRenderer
from civilisation.video.recorder import VideoRecorder


class ComparisonExporter:
    """Side-by-side export of multiple scenarios (2-4 panels)."""

    def __init__(
        self,
        scenario_paths: list[str | Path],
        output_path: str | Path,
        *,
        ticks_to_simulate: int = 100,
    ):
        self.scenario_paths = [Path(p) for p in scenario_paths]
        self.output_path = Path(output_path)
        if not self.output_path.is_absolute():
            self.output_path = PROJECT_ROOT / self.output_path
        self.ticks_to_simulate = ticks_to_simulate

    def export(self) -> Path:
        if not (2 <= len(self.scenario_paths) <= 4):
            raise ValueError("Comparison export requires 2-4 scenarios")

        pygame.init()
        panel_w, panel_h = 640, 360
        cols = 2 if len(self.scenario_paths) <= 2 else 2
        rows = (len(self.scenario_paths) + 1) // 2
        out_w, out_h = panel_w * cols, panel_h * rows
        composite = pygame.Surface((out_w, out_h))
        recorder = VideoRecorder(self.output_path, out_w, out_h, fps=24)
        recorder.start()

        engines = []
        renderers = []
        cameras = []
        overlays = []

        for path in self.scenario_paths:
            scenario = load_scenario(path)
            engine = SimulationEngine(scenario)
            engine.start()
            cam = Camera(panel_w, panel_h)
            cam.zoom = 1.2
            if engine.agent_manager.civs:
                c = engine.agent_manager.civs[0]
                cam.center_on(c.settlement_x, c.settlement_y)
            engines.append(engine)
            cameras.append(cam)
            renderers.append(TileMapRenderer(engine.world, cam))
            overlays.append(OverlayRenderer(scenario.video.overlay_style))

        for _ in range(self.ticks_to_simulate):
            composite.fill((15, 15, 20))
            for i, engine in enumerate(engines):
                engine.tick_once()
                col, row = i % cols, i // cols
                panel = pygame.Surface((panel_w, panel_h))
                renderers[i].render(panel)
                agents = [a for c in engine.agent_manager.civs for a in c.agents if a.alive]
                civ_colors = [c.color for c in engine.agent_manager.civs]
                renderers[i].render_agents(panel, agents, civ_colors)
                overlays[i].render(panel, engine)
                composite.blit(panel, (col * panel_w, row * panel_h))
            recorder.write_frame(composite)

        path = recorder.stop()
        pygame.quit()
        return path
