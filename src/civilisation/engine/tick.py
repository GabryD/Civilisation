from __future__ import annotations

from civilisation.agents.registry import AgentRegistry
from civilisation.engine.context import SimContext, SimulationState
from civilisation.engine.events import EventBus, EventType, SimEvent
from civilisation.engine.save_load import ReplayStore, TickSnapshot
from civilisation.factions.registry import FactionRegistry
from civilisation.ecology.wildlife import EcologyState
from civilisation.scenario.models import ScenarioConfig
from civilisation.scenario.presets import era_defaults
from civilisation.systems.pipeline import SYSTEM_PIPELINE
from civilisation.systems.chronicle import Chronicle
from civilisation.systems.climate_state import ClimateState
from civilisation.systems.disease_state import DiseaseState
from civilisation.systems.economy_state import EconomyState
from civilisation.systems.exploration_state import ExplorationState
from civilisation.systems.technology_state import TechnologyState
from civilisation.systems.world_director_state import WorldDirectorState
from civilisation.world.world import World


def _is_genesis_mode(scenario: ScenarioConfig) -> bool:
    mode = scenario.raw.get("mode", "")
    if mode == "genesis":
        return True
    if mode == "injected":
        return False
    total_pop = sum(c.population for c in scenario.civilizations)
    return total_pop <= 10


class SimulationEngine:
    def __init__(self, scenario: ScenarioConfig):
        self.scenario = scenario
        self.genesis_mode = _is_genesis_mode(scenario)
        richness = scenario.global_modifiers.get("resource_richness", 1.0)
        self.world = World(
            scenario.world.width,
            scenario.world.height,
            scenario.world.seed,
            resource_richness=richness,
        )
        spawns: list[tuple[int, int] | None] = []
        for civ in scenario.civilizations:
            if civ.start_x is not None and civ.start_y is not None:
                spawns.append((civ.start_x, civ.start_y))
            else:
                spawns.append(None)

        if any(s is None for s in spawns):
            assigned = self.world.assign_spawns(len(scenario.civilizations))
            for i, s in enumerate(spawns):
                if s is None:
                    spawns[i] = assigned[i]

        agent_registry = AgentRegistry(scenario.world.seed)
        agent_registry.initialize(
            scenario.civilizations,
            spawns,  # type: ignore[arg-type]
            genesis_mode=self.genesis_mode,
        )
        for i, civ in enumerate(agent_registry.civs):
            preset = era_defaults(civ.config.era)
            civ.tech_level = preset["tech_level"]

        events = EventBus()
        self.events = events
        self.state = SimulationState()
        self.replay = ReplayStore()
        self._ticks_per_year = scenario.time.ticks_per_year
        self._total_ticks = scenario.time.total_ticks

        self.ctx = SimContext(
            scenario=scenario,
            world=self.world,
            state=self.state,
            agents=agent_registry,
            events=events,
            chronicle=Chronicle(events),
            factions=FactionRegistry(),
            economy=EconomyState(),
            ecology=EcologyState(),
            climate=ClimateState(climate_stability=scenario.global_modifiers.get("climate_stability", 1.0)),
            disease=DiseaseState(global_modifier=scenario.global_modifiers.get("disease_rate", 1.0)),
            technology=TechnologyState(),
            exploration=ExplorationState(),
            world_director=WorldDirectorState(),
            ticks_per_year=self._ticks_per_year,
            total_ticks=self._total_ticks,
            genesis_mode=self.genesis_mode,
            last_pop=[c.total_population for c in agent_registry.civs],
            _base_seed=scenario.world.seed,
        )

        self.agent_manager = agent_registry

        for i, civ in enumerate(agent_registry.civs):
            sx, sy = spawns[i]
            if self.genesis_mode and civ.agents:
                for a in civ.agents:
                    self.ctx.chronicle.record(
                        0,
                        0,
                        "SETTLEMENT_FOUNDED",
                        {
                            "founder": a.name,
                            "settlement": f"the world",
                            "pop": civ.population,
                        },
                        subject_agent_id=a.id,
                        x=float(sx),
                        y=float(sy),
                        civ_index=i,
                    )
            else:
                self.events.emit(
                    SimEvent(
                        tick=0,
                        year=0,
                        event_type=EventType.SETTLEMENT_FOUNDED,
                        message=f"{civ.config.name} begins at ({sx}, {sy})",
                        x=float(sx),
                        y=float(sy),
                        civ_index=i,
                    )
                )

        from civilisation.leaders.neural import LeaderCouncil

        self.leader_council = LeaderCouncil(self.ctx)

    def start(self) -> None:
        self.state.running = True
        self.state.paused = False
        self.state.finished = False

    def pause(self) -> None:
        self.state.paused = True

    def resume(self) -> None:
        self.state.paused = False

    def stop(self) -> None:
        self.state.running = False

    def tick_once(self) -> None:
        if not self.state.running or self.state.paused or self.state.finished:
            return

        self.state.tick += 1
        self.state.year = self.state.tick / self._ticks_per_year

        for system_fn in SYSTEM_PIPELINE:
            system_fn(self.ctx)

        self.leader_council.tick()

        if self.state.tick >= self._total_ticks:
            self.state.finished = True
            self.state.running = False

    def capture_snapshot(self, camera_x: float, camera_y: float) -> TickSnapshot:
        agents = [
            (a.x, a.y)
            for c in self.agent_manager.civs
            for a in c.agents
            if a.alive
        ]
        pops = [c.total_population for c in self.agent_manager.civs]
        lineage = []
        for founder_id in self.agent_manager.genealogy.founders:
            agent = self.agent_manager.get_agent(founder_id)
            if agent:
                lineage.append({
                    "founder": agent.name,
                    "descendants": self.agent_manager.genealogy.descendant_count(founder_id),
                    "living": self.agent_manager.genealogy.living_descendants(founder_id),
                })
        snap = TickSnapshot(
            tick=self.state.tick,
            year=self.state.year,
            agent_positions=agents,
            civ_populations=pops,
            camera_x=camera_x,
            camera_y=camera_y,
            events=[
                {"message": self.events.latest_banner, "lineage": lineage}
            ] if self.events.latest_banner else [{"lineage": lineage}] if lineage else [],
        )
        self.replay.add(snap)
        return snap

    def save_replay(self, path: str) -> None:
        self.replay.save(path)

    @property
    def chronicle(self):
        return self.ctx.chronicle
