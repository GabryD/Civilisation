from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class WorldConfig:
    seed: int
    width: int
    height: int


@dataclass
class TimeConfig:
    tick_unit: str
    duration_years: int

    @property
    def ticks_per_year(self) -> int:
        return {"day": 365, "month": 12, "year": 1}[self.tick_unit]

    @property
    def total_ticks(self) -> int:
        return self.duration_years * self.ticks_per_year


@dataclass
class CivilizationConfig:
    name: str
    population: int
    intelligence: float
    era: str
    modifiers: dict[str, float] = field(default_factory=dict)
    start_x: int | None = None
    start_y: int | None = None


@dataclass
class VideoConfig:
    camera_mode: str = "auto"
    keyframes: list[dict[str, Any]] = field(default_factory=list)
    overlay_style: str = "youtube"
    output_path: str = "output/videos/run.mp4"
    width: int = 1280
    height: int = 720
    fps: int = 30


@dataclass
class ScenarioConfig:
    name: str
    world: WorldConfig
    time: TimeConfig
    civilizations: list[CivilizationConfig]
    mode: str = "auto"
    global_modifiers: dict[str, float] = field(default_factory=dict)
    scripted_events: list[dict[str, Any]] = field(default_factory=list)
    victory_conditions: list[dict[str, Any]] = field(default_factory=list)
    video: VideoConfig = field(default_factory=VideoConfig)
    raw: dict[str, Any] = field(default_factory=dict)
