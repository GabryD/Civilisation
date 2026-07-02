from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ClimateState:
    season: int = 0  # 0-3
    season_tick: int = 0
    temperature_modifier: float = 0.0
    rainfall_modifier: float = 0.0
    drought_years: int = 0
    long_term_drift: float = 0.0
    active_weather: list[dict] = field(default_factory=list)
    climate_stability: float = 1.0

    def season_name(self) -> str:
        return ["spring", "summer", "autumn", "winter"][self.season % 4]
