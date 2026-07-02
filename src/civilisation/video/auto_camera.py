from __future__ import annotations

from civilisation.engine.events import EventBus
from civilisation.engine.tick import SimulationEngine
from civilisation.renderer.camera import Camera


class AutoCamera:
    def __init__(self, camera: Camera, engine: SimulationEngine):
        self.camera = camera
        self.engine = engine
        self._last_event_tick = 0

    def update(self) -> None:
        if self.engine.scenario.video.camera_mode == "static":
            return

        event = self.engine.events.most_interesting(self._last_event_tick)
        if event:
            self._last_event_tick = event.tick
            self.camera.set_target(
                event.x - self.camera.viewport_width / (2 * max(1, self.camera.zoom * 4)),
                event.y - self.camera.viewport_height / (2 * max(1, self.camera.zoom * 4)),
            )
        else:
            civs = self.engine.agent_manager.civs
            if civs:
                largest = max(civs, key=lambda c: c.total_population)
                self.camera.set_target(largest.settlement_x, largest.settlement_y)

        self._apply_keyframes()
        self.camera.update()

    def _apply_keyframes(self) -> None:
        year = int(self.engine.state.year)
        for kf in self.engine.scenario.video.keyframes:
            if kf.get("year") == year and kf.get("action") == "pan_to":
                civ_idx = kf.get("civ", 0)
                civs = self.engine.agent_manager.civs
                if 0 <= civ_idx < len(civs):
                    c = civs[civ_idx]
                    self.camera.set_target(c.settlement_x, c.settlement_y)
