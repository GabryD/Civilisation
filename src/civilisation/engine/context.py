from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from civilisation.agents.registry import AgentRegistry
from civilisation.engine.events import EventBus
from civilisation.ecology.wildlife import EcologyState
from civilisation.factions.registry import FactionRegistry
from civilisation.scenario.models import ScenarioConfig
from civilisation.systems.climate_state import ClimateState
from civilisation.systems.disease_state import DiseaseState
from civilisation.systems.economy_state import EconomyState
from civilisation.systems.exploration_state import ExplorationState
from civilisation.systems.technology_state import TechnologyState
from civilisation.systems.world_director_state import WorldDirectorState
from civilisation.world.world import World

if TYPE_CHECKING:
    from civilisation.systems.chronicle import Chronicle


@dataclass
class SimulationState:
    tick: int = 0
    year: float = 0.0
    running: bool = False
    paused: bool = False
    finished: bool = False


@dataclass
class SimContext:
    scenario: ScenarioConfig
    world: World
    state: SimulationState
    agents: AgentRegistry
    events: EventBus
    chronicle: Chronicle
    factions: FactionRegistry
    economy: EconomyState
    ecology: EcologyState
    climate: ClimateState
    disease: DiseaseState
    technology: TechnologyState
    exploration: ExplorationState
    world_director: WorldDirectorState
    ticks_per_year: int
    total_ticks: int
    genesis_mode: bool = False
    scripted_fired: set[int] = field(default_factory=set)
    last_pop: list[int] = field(default_factory=list)
    _base_seed: int = 0

    def subsystem_rng(self, subsystem_id: int) -> random.Random:
        return random.Random(self._base_seed + self.state.tick * 997 + subsystem_id)

    @property
    def resource_richness(self) -> float:
        return self.scenario.global_modifiers.get("resource_richness", 1.0)

    @property
    def disease_rate(self) -> float:
        return self.scenario.global_modifiers.get("disease_rate", 1.0)

    @property
    def climate_stability(self) -> float:
        return self.scenario.global_modifiers.get("climate_stability", 1.0)
