from __future__ import annotations

import queue
import random
import threading

import pygame
import pygame_gui
from pygame_gui.elements import UIButton

from civilisation.app.chat_panel import ChatPanel
from civilisation.config import PROJECT_ROOT
from civilisation.engine.clock import SimulationClock
from civilisation.engine.tick import SimulationEngine
from civilisation.renderer.camera import Camera
from civilisation.renderer.tile_map import TileMapRenderer
from civilisation.scenario.loader import load_scenario
from civilisation.scenario.models import (
    CivilizationConfig,
    ScenarioConfig,
    TimeConfig,
    VideoConfig,
    WorldConfig,
)
from civilisation.video.auto_camera import AutoCamera
from civilisation.video.overlays import OverlayRenderer
from civilisation.video.recorder import VideoRecorder


class IntegratedApp:
    WINDOW_WIDTH = 1400
    WINDOW_HEIGHT = 800
    MAP_WIDTH = WINDOW_WIDTH - ChatPanel.CHAT_WIDTH
    SAVE_REPLAY_EVERY = 60
    SIM_TICKS_PER_SECOND = 240.0  # matches prior 4 ticks/frame @ 60 fps at 1× speed

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((self.WINDOW_WIDTH, self.WINDOW_HEIGHT))
        pygame.display.set_caption("Civilisation AI Simulator")
        self.clock = pygame.time.Clock()
        self.sim_clock = SimulationClock(self.SIM_TICKS_PER_SECOND)
        self.manager = pygame_gui.UIManager((self.WINDOW_WIDTH, self.WINDOW_HEIGHT))
        self.map_surface = pygame.Surface((self.MAP_WIDTH, self.WINDOW_HEIGHT - 40))

        self.engine: SimulationEngine | None = None
        self.camera: Camera | None = None
        self.renderer: TileMapRenderer | None = None
        self.auto_camera: AutoCamera | None = None
        self.overlays: OverlayRenderer | None = None
        self.recorder: VideoRecorder | None = None
        self.recording = False
        self._loading = False
        self._load_queue: queue.Queue = queue.Queue()

        self.chat = ChatPanel(self.manager, self.WINDOW_HEIGHT, self._on_scenario_ready_async)

        self._run_btn = UIButton(
            relative_rect=pygame.Rect(8, 8, 90, 28),
            text="Run Sim",
            manager=self.manager,
        )
        self._pause_btn = UIButton(
            relative_rect=pygame.Rect(106, 8, 90, 28),
            text="Pause",
            manager=self.manager,
        )
        self._record_btn = UIButton(
            relative_rect=pygame.Rect(204, 8, 110, 28),
            text="Record Video",
            manager=self.manager,
        )
        self._load_btn = UIButton(
            relative_rect=pygame.Rect(322, 8, 120, 28),
            text="Load Example",
            manager=self.manager,
        )
        self._random_btn = UIButton(
            relative_rect=pygame.Rect(450, 8, 130, 28),
            text="Random World",
            manager=self.manager,
        )
        self._status = "Click Load Example, Random World, or describe a scenario in chat"

    def _apply_engine(self, scenario: ScenarioConfig, engine: SimulationEngine) -> None:
        self.engine = engine
        self.sim_clock.reset()
        self.camera = Camera(self.MAP_WIDTH, self.WINDOW_HEIGHT - 40)
        self.camera.zoom = 1.5
        if self.engine.agent_manager.civs:
            c = self.engine.agent_manager.civs[0]
            self.camera.center_on(c.settlement_x, c.settlement_y)
        self.renderer = TileMapRenderer(self.engine.world, self.camera)
        self.auto_camera = AutoCamera(self.camera, self.engine)
        self.overlays = OverlayRenderer(scenario.video.overlay_style)
        self.engine.start()
        self._status = f"Running: {scenario.name}"

    def _start_load(self, scenario: ScenarioConfig, *, label: str) -> None:
        if self._loading:
            self.chat.append_message("System", "Already loading a scenario...")
            return
        self._loading = True
        self._status = f"Generating world for {label}..."
        self.chat.append_message("System", f"Loading {label} — generating terrain...")

        def worker() -> None:
            try:
                engine = SimulationEngine(scenario)
                self._load_queue.put(("ok", scenario, engine))
            except Exception as exc:
                self._load_queue.put(("err", str(exc), None))

        threading.Thread(target=worker, daemon=True).start()

    def _on_scenario_ready_async(self, scenario: ScenarioConfig) -> None:
        self._start_load(scenario, label=scenario.name)

    def _load_random_world(self) -> None:
        seed = random.randint(1, 2_147_483_647)
        scenario = ScenarioConfig(
            name=f"Random World (seed {seed})",
            mode="genesis",
            world=WorldConfig(seed=seed, width=2000, height=2000),
            time=TimeConfig(tick_unit="year", duration_years=1000),
            civilizations=[
                CivilizationConfig(
                    name="First People",
                    population=2,
                    intelligence=5,
                    era="stone_age",
                )
            ],
            global_modifiers={
                "disease_rate": 0.5,
                "climate_stability": 1.0,
                "resource_richness": 1.2,
            },
            video=VideoConfig(output_path="output/videos/random_world.mp4"),
        )
        self.chat.load_scenario(scenario)
        self._start_load(scenario, label=scenario.name)

    def _load_example(self) -> None:
        example = PROJECT_ROOT / "scenarios" / "examples" / "adam_and_eve.json"
        if not example.exists():
            self._status = f"Example not found: {example}"
            self.chat.append_message("System", self._status)
            return
        scenario = load_scenario(example)
        self.chat.load_scenario(scenario)
        self._start_load(scenario, label=scenario.name)

    def _poll_load_queue(self) -> None:
        try:
            while True:
                kind, a, b = self._load_queue.get_nowait()
                self._loading = False
                if kind == "ok":
                    scenario: ScenarioConfig = a
                    engine: SimulationEngine = b
                    self._apply_engine(scenario, engine)
                    self.chat.append_message("System", f"Ready: {scenario.name}")
                else:
                    error = str(a)
                    self._status = f"Load failed: {error}"
                    self.chat.append_message("System", f"Load failed: {error}")
        except queue.Empty:
            pass

    def _toggle_recording(self) -> None:
        if not self.engine:
            self._status = "Load a scenario first"
            return
        if self.recording and self.recorder:
            path = self.recorder.stop()
            self.recording = False
            self._status = f"Saved video: {path}"
            return
        v = self.engine.scenario.video
        self.recorder = VideoRecorder(
            v.output_path, self.MAP_WIDTH, self.WINDOW_HEIGHT - 40, v.fps
        )
        try:
            self.recorder.start()
            self.recording = True
            self._status = "Recording..."
        except RuntimeError as e:
            self._status = str(e)

    def run(self) -> None:
        dragging = False
        last_mouse = (0, 0)

        while True:
            dt = self.clock.tick(60) / 1000.0
            self.manager.update(dt)
            self.chat.poll_responses()
            self._poll_load_queue()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    if self.recording and self.recorder:
                        self.recorder.stop()
                    pygame.quit()
                    return

                if self.chat.handle_event(event):
                    continue

                if event.type == pygame_gui.UI_BUTTON_PRESSED:
                    if event.ui_element == self._run_btn and self.engine:
                        self.engine.resume()
                        self._status = "Running"
                    elif event.ui_element == self._pause_btn and self.engine:
                        self.engine.pause()
                        self._status = "Paused"
                    elif event.ui_element == self._record_btn:
                        self._toggle_recording()
                    elif event.ui_element == self._load_btn:
                        self._load_example()
                    elif event.ui_element == self._random_btn:
                        self._load_random_world()

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if event.pos[0] < self.MAP_WIDTH:
                        dragging = True
                        last_mouse = event.pos
                if event.type == pygame.MOUSEBUTTONUP:
                    dragging = False
                if event.type == pygame.MOUSEMOTION and dragging and self.camera:
                    dx = event.pos[0] - last_mouse[0]
                    dy = event.pos[1] - last_mouse[1]
                    self.camera.handle_scroll(dx, dy)
                    last_mouse = event.pos
                if event.type == pygame.MOUSEWHEEL and self.camera:
                    mx, my = pygame.mouse.get_pos()
                    if mx < self.MAP_WIDTH:
                        self.camera.adjust_zoom(event.y * 0.15, mx, my)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_v and self.renderer:
                    mode = self.renderer.toggle_render_mode()
                    self._status = f"Render: {mode.value}"

                self.manager.process_events(event)

            if self.engine and self.engine.state.running and not self.engine.state.paused:
                ticks = self.sim_clock.advance(dt)
                for _ in range(ticks):
                    self.engine.tick_once()
                if ticks and self.auto_camera:
                    self.auto_camera.update()
                if self.engine.state.tick % self.SAVE_REPLAY_EVERY == 0 and self.camera:
                    self.engine.capture_snapshot(self.camera.x, self.camera.y)

            self._render()

            if self.recording and self.recorder:
                self.recorder.write_frame(self.map_surface)

    def _render(self) -> None:
        if self.camera:
            self.camera.update()
        self.map_surface.fill((20, 20, 25))

        if self._loading:
            font = pygame.font.SysFont("consolas", 18)
            text = font.render(self._status, True, (200, 200, 200))
            self.map_surface.blit(text, (20, 20))

        if self.engine and self.renderer and self.camera:
            self.renderer.render(self.map_surface)
            agents = [a for c in self.engine.agent_manager.civs for a in c.agents if a.alive]
            civ_colors = [c.color for c in self.engine.agent_manager.civs]
            self.renderer.render_agents(self.map_surface, agents, civ_colors)
            settlements = [
                (c.settlement_x, c.settlement_y, c.color, c.config.name)
                for c in self.engine.agent_manager.civs
            ]
            self.renderer.render_territory_markers(self.map_surface, settlements)
            if self.overlays:
                self.overlays.render(self.map_surface, self.engine)

        self.screen.fill((30, 30, 35))
        self.screen.blit(self.map_surface, (0, 40))

        pygame.draw.line(
            self.screen, (60, 60, 70),
            (self.MAP_WIDTH, 0), (self.MAP_WIDTH, self.WINDOW_HEIGHT), 1,
        )

        font = pygame.font.SysFont("consolas", 14)
        year_text = ""
        if self.engine:
            year_text = f"  Year: {int(self.engine.state.year)}"
        status_surf = font.render(self._status + year_text, True, (200, 200, 200))
        self.screen.blit(status_surf, (460, 14))

        self.manager.draw_ui(self.screen)
        pygame.display.flip()
