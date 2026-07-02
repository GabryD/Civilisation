from __future__ import annotations

from civilisation.systems.agents import tick_agents
from civilisation.systems.climate import tick_climate
from civilisation.systems.diplomacy import tick_diplomacy
from civilisation.systems.disease import tick_disease
from civilisation.systems.ecology import tick_ecology
from civilisation.systems.economy import tick_economy
from civilisation.systems.exploration import tick_exploration
from civilisation.systems.factions import tick_factions
from civilisation.systems.knowledge import tick_knowledge
from civilisation.systems.population_events import tick_population_events
from civilisation.systems.scripted import tick_scripted_events
from civilisation.systems.technology import tick_technology
from civilisation.systems.warfare import tick_warfare
from civilisation.systems.world_director import tick_world_director

SYSTEM_PIPELINE = [
    tick_climate,
    tick_ecology,
    tick_agents,
    tick_knowledge,
    tick_economy,
    tick_factions,
    tick_diplomacy,
    tick_warfare,
    tick_disease,
    tick_technology,
    tick_exploration,
    tick_world_director,
    tick_scripted_events,
    tick_population_events,
]
