from __future__ import annotations

from dataclasses import dataclass, field

from civilisation.agents.citizen import Agent
from civilisation.scenario.models import CivilizationConfig


@dataclass
class CivilizationState:
    config: CivilizationConfig
    population: int
    virtual_population: int = 0
    tech_level: int = 0
    food_stores: float = 100.0
    settlement_x: float = 0.0
    settlement_y: float = 0.0
    agents: list[Agent] = field(default_factory=list)
    color: tuple[int, int, int] = (200, 80, 80)

    @property
    def total_population(self) -> int:
        return self.population + self.virtual_population

    @property
    def active_agent_count(self) -> int:
        return sum(1 for a in self.agents if a.alive)
