from __future__ import annotations

import pytest

from civilisation.config import PROJECT_ROOT
from civilisation.scenario.loader import load_scenario, parse_scenario
from civilisation.scenario.models import CivilizationConfig, ScenarioConfig, TimeConfig, WorldConfig


@pytest.fixture
def small_scenario() -> ScenarioConfig:
    return ScenarioConfig(
        name="Test",
        world=WorldConfig(seed=99, width=256, height=256),
        time=TimeConfig(tick_unit="year", duration_years=100),
        civilizations=[
            CivilizationConfig(
                name="Test Civ",
                population=5,
                intelligence=10,
                era="stone_age",
            )
        ],
        mode="genesis",
    )


@pytest.fixture
def adam_scenario():
    return load_scenario(PROJECT_ROOT / "scenarios" / "examples" / "adam_and_eve.json")


def test_engine_initializes(small_scenario):
    from civilisation.engine.tick import SimulationEngine

    engine = SimulationEngine(small_scenario)
    assert engine.world.width == 256
    assert len(engine.agent_manager.civs) == 1
    assert engine.world.tiles.fertility is not None


def test_engine_ticks(small_scenario):
    from civilisation.engine.tick import SimulationEngine

    engine = SimulationEngine(small_scenario)
    engine.start()
    for _ in range(50):
        engine.tick_once()
    assert engine.state.tick == 50
    assert engine.state.year > 0


def test_world_generation_seeded(small_scenario):
    from civilisation.engine.tick import SimulationEngine

    engine = SimulationEngine(small_scenario)
    h1 = engine.world.tiles.elevation[50, 50]
    engine2 = SimulationEngine(small_scenario)
    h2 = engine2.world.tiles.elevation[50, 50]
    assert h1 == h2


def test_genesis_agents_have_names(adam_scenario):
    from civilisation.engine.tick import SimulationEngine

    engine = SimulationEngine(adam_scenario)
    assert engine.genesis_mode
    agents = engine.agent_manager.all_alive()
    assert len(agents) == 2
    names = {a.name for a in agents}
    assert "Adam" in names or "Eve" in names


def test_golden_genesis_run(adam_scenario):
    from civilisation.engine.tick import SimulationEngine

    engine = SimulationEngine(adam_scenario)
    engine.start()
    for _ in range(500):
        engine.tick_once()
    agents = engine.agent_manager.all_alive()
    assert len(agents) >= 1
    for a in agents:
        assert a.health == a.health  # no NaN
        assert 0 <= a.hunger <= 1
    assert engine.chronicle.history


def test_terrain_properties(small_scenario):
    from civilisation.engine.tick import SimulationEngine

    engine = SimulationEngine(small_scenario)
    tiles = engine.world.tiles
    assert tiles.traversal_cost.shape == tiles.elevation.shape
    assert tiles.food_yield.shape == tiles.elevation.shape


def test_chronicle_records_events(small_scenario):
    from civilisation.engine.tick import SimulationEngine

    engine = SimulationEngine(small_scenario)
    engine.start()
    for _ in range(100):
        engine.tick_once()
    assert len(engine.chronicle.history) > 0
