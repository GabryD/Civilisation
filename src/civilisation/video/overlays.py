from __future__ import annotations

import pygame

from civilisation.engine.tick import SimulationEngine


class OverlayRenderer:
    def __init__(self, style: str = "youtube"):
        self.style = style
        pygame.font.init()
        self._font_lg = pygame.font.SysFont("consolas", 22)
        self._font_md = pygame.font.SysFont("consolas", 16)
        self._font_sm = pygame.font.SysFont("consolas", 13)

    def render(self, surface: pygame.Surface, engine: SimulationEngine) -> None:
        year = int(engine.state.year)
        if self.style == "minimal":
            self._draw_text(surface, f"Year {year}", 10, 10, (220, 220, 220))
        elif self.style == "documentary":
            self._draw_lower_third(surface, engine, year)
        else:
            self._draw_youtube_hud(surface, engine, year)

        if engine.events.latest_banner:
            self._draw_banner(surface, engine.events.latest_banner)

        if hasattr(engine, "chronicle") and engine.chronicle.history:
            self._draw_lineage(surface, engine)

    def _draw_lineage(self, surface: pygame.Surface, engine: SimulationEngine) -> None:
        founders = engine.agent_manager.genealogy.founders
        if not founders:
            return
        y = surface.get_height() - 80
        for i, fid in enumerate(founders[:3]):
            agent = engine.agent_manager.get_agent(fid)
            if not agent:
                continue
            count = engine.agent_manager.genealogy.descendant_count(fid)
            living = engine.agent_manager.genealogy.living_descendants(fid)
            text = f"Descendants of {agent.name}: {count:,} ({living} living)"
            self._draw_text(surface, text, 12, y + i * 16, (180, 200, 220))

    def _draw_text(
        self,
        surface: pygame.Surface,
        text: str,
        x: int,
        y: int,
        color: tuple[int, int, int],
    ) -> None:
        img = self._font_md.render(text, True, color)
        surface.blit(img, (x, y))

    def _draw_youtube_hud(self, surface: pygame.Surface, engine: SimulationEngine, year: int) -> None:
        w = surface.get_width()
        bar = pygame.Surface((w, 36), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 160))
        surface.blit(bar, (0, 0))
        self._draw_text(surface, f"Year {year}", 12, 8, (255, 255, 255))
        self._draw_text(surface, engine.scenario.name, 120, 8, (200, 200, 200))

        y_off = 44
        for i, civ in enumerate(engine.agent_manager.civs):
            pop = civ.total_population
            label = f"{civ.config.name}: {pop:,}"
            self._draw_text(surface, label, 12, y_off + i * 18, civ.color)

    def _draw_lower_third(self, surface: pygame.Surface, engine: SimulationEngine, year: int) -> None:
        w, h = surface.get_size()
        bar_h = 60
        bar = pygame.Surface((w, bar_h), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 180))
        surface.blit(bar, (0, h - bar_h))
        self._draw_text(surface, engine.scenario.name, 20, h - bar_h + 8, (255, 255, 255))
        self._draw_text(surface, f"Year {year}", 20, h - bar_h + 32, (180, 180, 180))

    def _draw_banner(self, surface: pygame.Surface, message: str) -> None:
        w = surface.get_width()
        banner_h = 40
        banner = pygame.Surface((w - 40, banner_h), pygame.SRCALPHA)
        banner.fill((180, 40, 40, 200) if self.style == "youtube" else (40, 60, 120, 200))
        x = 20
        y = surface.get_height() // 2 - banner_h // 2
        surface.blit(banner, (x, y))
        img = self._font_lg.render(message[:80], True, (255, 255, 255))
        surface.blit(img, (x + 12, y + 10))
