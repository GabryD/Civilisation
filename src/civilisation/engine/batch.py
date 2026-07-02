from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Any

from civilisation.scenario.loader import load_scenario, parse_scenario
from civilisation.scenario.models import ScenarioConfig


def _run_headless(scenario_dict: dict[str, Any], seed_offset: int) -> dict[str, Any]:
    from civilisation.engine.tick import SimulationEngine

    scenario = parse_scenario(scenario_dict)
    scenario.world.seed += seed_offset
    engine = SimulationEngine(scenario)
    engine.start()
    while engine.state.running and not engine.state.finished:
        engine.tick_once()
    return {
        "seed": scenario.world.seed,
        "ticks": engine.state.tick,
        "final_year": engine.state.year,
        "populations": [c.total_population for c in engine.agent_manager.civs],
        "tech_levels": [c.tech_level for c in engine.agent_manager.civs],
    }


def run_batch(
    scenario: ScenarioConfig,
    count: int,
    *,
    max_workers: int = 4,
) -> list[dict[str, Any]]:
    from civilisation.scenario.loader import scenario_to_dict

    base = scenario_to_dict(scenario)
    results = []
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_run_headless, base, i): i for i in range(count)
        }
        for fut in as_completed(futures):
            results.append(fut.result())
    return results
