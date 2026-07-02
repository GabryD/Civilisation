from __future__ import annotations

import random
from typing import TYPE_CHECKING

from civilisation.agents.citizen import Agent, create_child, spawn_agents
from civilisation.agents.genealogy import GenealogyGraph
from civilisation.agents.manager import CivilizationState
from civilisation.scenario.models import CivilizationConfig

if TYPE_CHECKING:
    from civilisation.engine.context import SimContext

CIV_COLORS = [
    (200, 60, 60),
    (60, 120, 200),
    (60, 180, 80),
    (200, 160, 40),
    (160, 60, 200),
    (60, 200, 200),
    (200, 100, 160),
    (120, 120, 120),
    (200, 120, 60),
    (80, 200, 120),
]

GENESIS_FOUNDER_NAMES = ["Adam", "Eve", "Karo", "Mira"]


class AgentRegistry:
    MAX_ACTIVE_PER_CIV = 5000
    VIRTUAL_THRESHOLD = 2000

    def __init__(self, seed: int):
        self.seed = seed
        self.civs: list[CivilizationState] = []
        self.genealogy = GenealogyGraph()
        self._next_id = 0
        self._pending_births: list[tuple[Agent, Agent]] = []
        self._agent_index: dict[int, Agent] = {}

    def initialize(
        self,
        civ_configs: list[CivilizationConfig],
        spawns: list[tuple[int, int]],
        *,
        genesis_mode: bool = False,
    ) -> None:
        self.civs = []
        for i, (cfg, (sx, sy)) in enumerate(zip(civ_configs, spawns)):
            if genesis_mode:
                active = cfg.population
                virtual = 0
                names = GENESIS_FOUNDER_NAMES[: cfg.population]
            else:
                active = min(cfg.population, self.MAX_ACTIVE_PER_CIV)
                virtual = max(0, cfg.population - active)
                names = None

            agents = spawn_agents(
                i,
                active,
                float(sx),
                float(sy),
                cfg.intelligence,
                self.seed,
                self._next_id,
                genesis_names=names,
                genesis_mode=genesis_mode,
            )
            self._next_id += len(agents)
            for a in agents:
                self._agent_index[a.id] = a
                if genesis_mode and a.founder_id == a.id:
                    self.genealogy.register_founder(a.id)

            self.civs.append(
                CivilizationState(
                    config=cfg,
                    population=active,
                    virtual_population=virtual,
                    settlement_x=float(sx),
                    settlement_y=float(sy),
                    agents=agents,
                    color=CIV_COLORS[i % len(CIV_COLORS)],
                )
            )

    def get_agent(self, agent_id: int) -> Agent | None:
        return self._agent_index.get(agent_id)

    def all_alive(self) -> list[Agent]:
        return [a for c in self.civs for a in c.agents if a.alive]

    def register_agent(self, agent: Agent, civ_index: int) -> None:
        self._agent_index[agent.id] = agent
        self.civs[civ_index].agents.append(agent)
        self.civs[civ_index].population = len(self.civs[civ_index].agents)

    def queue_birth(self, parent_a: Agent, parent_b: Agent) -> None:
        self._pending_births.append((parent_a, parent_b))

    def agent_names(self) -> dict[int, str]:
        return {a.id: a.name for a in self.all_alive()}

    def find_partner(self, agent: Agent, rng: random.Random) -> Agent | None:
        candidates = [
            a
            for a in self.all_alive()
            if a.id != agent.id
            and a.civ_index == agent.civ_index
            and a.sex != agent.sex
            and a.age_band.value == "adult"
            and a.pregnant_ticks == 0
        ]
        if not candidates:
            return None
        nearby = [
            c for c in candidates if (agent.x - c.x) ** 2 + (agent.y - c.y) ** 2 < 400
        ]
        pool = nearby or candidates[:5]
        return rng.choice(pool)

    def update_settlement_centroids(self) -> None:
        for civ in self.civs:
            alive = [a for a in civ.agents if a.alive]
            if alive:
                civ.settlement_x = sum(a.x for a in alive) / len(alive)
                civ.settlement_y = sum(a.y for a in alive) / len(alive)
            civ.population = len(alive)

    def remove_dead(self) -> list[Agent]:
        dead = []
        for civ in self.civs:
            still_alive = []
            for a in civ.agents:
                if a.alive:
                    still_alive.append(a)
                else:
                    dead.append(a)
                    self.genealogy.register_death(a.id)
            civ.agents = still_alive
            civ.population = len(still_alive)
        return dead

    def process_pending_births(self, ctx: SimContext) -> list[Agent]:
        born = []
        remaining = []
        rng = ctx.subsystem_rng(21)
        for parent_a, parent_b in self._pending_births:
            civ = self.civs[parent_a.civ_index]
            if civ.population >= self.MAX_ACTIVE_PER_CIV:
                remaining.append((parent_a, parent_b))
                continue
            if rng.random() < 0.12:
                mother = parent_a if parent_a.sex == "female" else parent_b
                if mother.alive:
                    mother.health = max(0.0, mother.health - 0.3)
                continue
            cx = (parent_a.x + parent_b.x) / 2
            cy = (parent_a.y + parent_b.y) / 2
            child = create_child(
                self._next_id,
                parent_a.civ_index,
                cx,
                cy,
                parent_a,
                parent_b,
                self.seed + self._next_id + ctx.state.tick,
            )
            self._next_id += 1
            if rng.random() < 0.08:
                continue
            self.register_agent(child, parent_a.civ_index)
            parent_a.children_ids.append(child.id)
            parent_b.children_ids.append(child.id)
            self.genealogy.register_birth(child.id, [parent_a.id, parent_b.id], child.founder_id)
            born.append(child)
            founder = child.founder_id
            if founder is not None:
                count = self.genealogy.descendant_count(founder)
                founder_agent = self._agent_index.get(founder)
                fname = founder_agent.name if founder_agent else "founder"
                ctx.chronicle.maybe_lineage_milestone(
                    ctx.state.tick, ctx.state.year, founder, fname, count
                )
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "AGENT_BORN",
                    {
                        "name": child.name,
                        "lineage": self.genealogy.parent_label(child.id, self.agent_names()),
                    },
                    subject_agent_id=child.id,
                    x=child.x,
                    y=child.y,
                    civ_index=child.civ_index,
                    interest_score=55.0,
                )
        self._pending_births = remaining
        return born

    def materialize_virtual(self, civ_index: int, count: int) -> None:
        civ = self.civs[civ_index]
        if civ.virtual_population <= 0:
            return
        transfer = min(count, civ.virtual_population, self.MAX_ACTIVE_PER_CIV - civ.population)
        if transfer <= 0:
            return
        new_agents = spawn_agents(
            civ_index,
            transfer,
            civ.settlement_x,
            civ.settlement_y,
            civ.config.intelligence,
            self.seed + self._next_id,
            self._next_id,
        )
        for a in new_agents:
            self._agent_index[a.id] = a
        self._next_id += len(new_agents)
        civ.agents.extend(new_agents)
        civ.virtual_population -= transfer
        civ.population = len(civ.agents)


AgentManager = AgentRegistry
