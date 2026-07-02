from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

import numpy as np

from civilisation.agents.identity import blend_trait, generate_name, generate_personality

if TYPE_CHECKING:
    from civilisation.world.world import World

from civilisation.world.tiles import Biome


class Action(Enum):
    WANDER = "wander"
    FORAGE = "forage"
    HUNT = "hunt"
    BUILD = "build"
    SOCIALIZE = "socialize"
    REPRODUCE = "reproduce"
    MIGRATE = "migrate"
    EXPLORE = "explore"
    TRADE = "trade"
    TEACH = "teach"
    IDLE = "idle"


class AgeBand(Enum):
    INFANT = "infant"
    CHILD = "child"
    ADULT = "adult"
    ELDER = "elder"


class Skill(Enum):
    HUNTING = "hunting"
    FISHING = "fishing"
    FARMING = "farming"
    MINING = "mining"
    TOOLMAKING = "toolmaking"
    CONSTRUCTION = "construction"
    MEDICINE = "medicine"
    COMBAT = "combat"
    NAVIGATION = "navigation"
    LEADERSHIP = "leadership"


SKILL_DEFAULTS: dict[Skill, float] = {s: 0.0 for s in Skill}

KNOWLEDGE_FIRE = 1
KNOWLEDGE_STONE_TOOLS = 2
KNOWLEDGE_AGRICULTURE = 4
KNOWLEDGE_COOKING = 8
KNOWLEDGE_POTTERY = 16
KNOWLEDGE_WRITING = 32
KNOWLEDGE_BRONZE = 64
KNOWLEDGE_IRON = 128
KNOWLEDGE_MEDICINE = 256

KNOWLEDGE_NAMES: dict[int, str] = {
    KNOWLEDGE_FIRE: "fire",
    KNOWLEDGE_STONE_TOOLS: "stone tools",
    KNOWLEDGE_AGRICULTURE: "agriculture",
    KNOWLEDGE_COOKING: "cooking",
    KNOWLEDGE_POTTERY: "pottery",
    KNOWLEDGE_WRITING: "writing",
    KNOWLEDGE_BRONZE: "bronze working",
    KNOWLEDGE_IRON: "iron working",
    KNOWLEDGE_MEDICINE: "medicine",
}


def knowledge_for_intelligence(intelligence: float) -> int:
    """Legacy spawn helper for injected-history scenarios."""
    mask = 0
    if intelligence >= 8:
        mask |= KNOWLEDGE_FIRE
    if intelligence >= 12:
        mask |= KNOWLEDGE_STONE_TOOLS
    if intelligence >= 20:
        mask |= KNOWLEDGE_COOKING
    if intelligence >= 25:
        mask |= KNOWLEDGE_AGRICULTURE
    if intelligence >= 40:
        mask |= KNOWLEDGE_POTTERY
    if intelligence >= 50:
        mask |= KNOWLEDGE_WRITING
    if intelligence >= 60:
        mask |= KNOWLEDGE_BRONZE
    if intelligence >= 70:
        mask |= KNOWLEDGE_IRON
    if intelligence >= 80:
        mask |= KNOWLEDGE_MEDICINE
    return mask


@dataclass
class Agent:
    id: int
    civ_index: int
    x: float
    y: float
    intelligence: float
    knowledge: int
    name: str = "Unknown"
    sex: str = "male"
    health: float = 1.0
    hunger: float = 0.5
    thirst: float = 0.3
    energy: float = 0.8
    safety: float = 0.8
    shelter: float = 0.3
    belonging: float = 0.5
    status: float = 0.3
    strength: float = 0.5
    dexterity: float = 0.5
    immune_strength: float = 0.5
    fertility: float = 0.6
    happiness: float = 0.5
    stress: float = 0.2
    fear: float = 0.2
    curiosity: float = 0.5
    aggression: float = 0.3
    cooperation: float = 0.5
    greed: float = 0.3
    bravery: float = 0.5
    alive: bool = True
    age: int = 0
    parent_ids: list[int] = field(default_factory=list)
    children_ids: list[int] = field(default_factory=list)
    founder_id: int | None = None
    skills: dict[str, float] = field(default_factory=dict)
    wealth: float = 0.0
    faction_id: int = -1
    settlement_id: int = -1
    pregnant_ticks: int = 0
    partner_id: int | None = None
    gestation_total: int = 3
    explored_tiles: set[tuple[int, int]] = field(default_factory=set)
    disease_state: str = "susceptible"  # S, I, R
    infection_ticks: int = 0
    _rng: random.Random = field(default_factory=random.Random, repr=False)

    def __post_init__(self) -> None:
        if not self.skills:
            self.skills = {s.value: 0.0 for s in Skill}

    @property
    def age_band(self) -> AgeBand:
        if self.age < 3:
            return AgeBand.INFANT
        if self.age < 12:
            return AgeBand.CHILD
        if self.age < 50:
            return AgeBand.ADULT
        return AgeBand.ELDER

    def needs_vector(self) -> np.ndarray:
        return np.array([self.hunger, self.safety, self.shelter, self.belonging, self.status])

    def has_knowledge(self, bit: int) -> bool:
        return bool(self.knowledge & bit)

    def skill_level(self, skill: Skill) -> float:
        return self.skills.get(skill.value, 0.0)

    def max_age(self, tech_medicine_level: float = 0.0) -> int:
        base = 22 + int(self.intelligence * 0.5) + int(tech_medicine_level * 40)
        nutrition = 1.0 - self.hunger
        shelter_bonus = int(self.shelter * 10)
        return max(25, int(base + nutrition * 5 + shelter_bonus))

    def annual_death_risk(self, tech_medicine_level: float = 0.0) -> float:
        if self.age < 40:
            return 0.0
        if self.age_band == AgeBand.ELDER:
            return 0.08 + max(0, self.age - 55) * 0.02
        if self.age < 50:
            return 0.02
        return 0.05 + (self.age - 50) * 0.015

    def can_act(self, action: Action) -> bool:
        if not self.alive or self.age_band == AgeBand.INFANT:
            return False
        if self.energy < 0.1:
            return False
        if self.pregnant_ticks > 0 and action in (Action.HUNT, Action.MIGRATE):
            return False
        gates = {
            Action.FORAGE: self.age_band != AgeBand.INFANT,
            Action.HUNT: self.has_knowledge(KNOWLEDGE_STONE_TOOLS) and self.age_band == AgeBand.ADULT,
            Action.BUILD: self.has_knowledge(KNOWLEDGE_STONE_TOOLS),
            Action.REPRODUCE: (
                self.hunger < 0.7
                and self.safety > 0.4
                and self.age_band == AgeBand.ADULT
                and self.pregnant_ticks == 0
                and self.partner_id is None
                and self.health > 0.4
            ),
            Action.MIGRATE: self.hunger > 0.6 or self.thirst > 0.7,
            Action.EXPLORE: self.curiosity > 0.3,
            Action.TEACH: self.knowledge > 0 and self.cooperation > 0.3,
            Action.TRADE: self.age_band == AgeBand.ADULT,
        }
        return gates.get(action, True)

    def select_action(self) -> Action:
        if self.age_band == AgeBand.INFANT:
            return Action.IDLE
        if self.thirst > 0.75:
            return Action.WANDER
        if self.hunger > 0.6 and self.can_act(Action.FORAGE):
            return Action.FORAGE
        if self.hunger > 0.85 and self.can_act(Action.HUNT):
            return Action.HUNT
        if self.shelter < 0.3 and self.can_act(Action.BUILD):
            return Action.BUILD
        if self.hunger < 0.72 and self.safety > 0.35 and self.can_act(Action.REPRODUCE):
            return Action.REPRODUCE
        if (self.hunger > 0.7 or self.thirst > 0.7) and self.can_act(Action.MIGRATE):
            return Action.MIGRATE
        if self.curiosity > 0.6 and self.can_act(Action.EXPLORE):
            return Action.EXPLORE
        if self.belonging < 0.4:
            return Action.SOCIALIZE
        if self.cooperation > 0.5 and self.knowledge and self.can_act(Action.TEACH):
            return Action.TEACH
        return Action.WANDER

    def apply_passive_needs(self, tiles: TileData, ticks_per_year: int, *, age_this_tick: bool = False) -> None:
        if age_this_tick:
            self.age += 1
        rate = 1.0 / max(1, ticks_per_year)
        hunger_rate = 0.004 if self.age_band == AgeBand.INFANT else 0.012
        self.hunger = min(1.0, self.hunger + hunger_rate * rate)
        self.thirst = min(1.0, self.thirst + 0.01 * rate)
        self.energy = max(0.0, self.energy - 0.01 * rate)
        ty, tx = tiles.sample(self.x, self.y)
        water = tiles.water_access[ty, tx]
        if water > 0.5:
            self.thirst = max(0.0, self.thirst - 0.1 * rate)
        shelter_tile = tiles.shelter_quality[ty, tx]
        self.shelter = min(1.0, self.shelter * 0.99 + shelter_tile * 0.01)
        disease = tiles.disease_risk[ty, tx]
        self.health = max(0.0, self.health - disease * 0.002 * rate)
        if self.age_band in (AgeBand.INFANT, AgeBand.CHILD):
            self.hunger = max(0.0, self.hunger - 0.03 * rate)
        if self.pregnant_ticks > 0:
            self.pregnant_ticks -= 1
            self.hunger = min(1.0, self.hunger + 0.02 * rate)

    def tile_coords(self) -> tuple[int, int]:
        return int(self.x), int(self.y)


def spawn_agent(
    agent_id: int,
    civ_index: int,
    x: float,
    y: float,
    intelligence: float,
    seed: int,
    *,
    name: str | None = None,
    sex: str | None = None,
    knowledge: int = 0,
    parent_ids: list[int] | None = None,
    founder_id: int | None = None,
    age: int = 0,
    personality: dict[str, float] | None = None,
    inherit_knowledge: int = 0,
) -> Agent:
    rng = random.Random(seed + agent_id)
    if sex is None:
        sex = rng.choice(["male", "female"])
    if name is None:
        name = generate_name(sex, rng)
    pers = personality or generate_personality(rng)
    know = knowledge | inherit_knowledge
    agent = Agent(
        id=agent_id,
        civ_index=civ_index,
        x=x,
        y=y,
        intelligence=intelligence,
        knowledge=know,
        name=name,
        sex=sex,
        age=age,
        parent_ids=list(parent_ids or []),
        founder_id=founder_id,
        curiosity=pers["curiosity"],
        aggression=pers["aggression"],
        cooperation=pers["cooperation"],
        greed=pers["greed"],
        bravery=pers["bravery"],
        fertility=pers["fertility"],
        _rng=rng,
    )
    return agent


def spawn_agents(
    civ_index: int,
    count: int,
    spawn_x: float,
    spawn_y: float,
    intelligence: float,
    seed: int,
    start_id: int = 0,
    *,
    genesis_names: list[str] | None = None,
    genesis_mode: bool = False,
) -> list[Agent]:
    agents = []
    for i in range(count):
        name = genesis_names[i] if genesis_names and i < len(genesis_names) else None
        sex = "male" if name in ("Adam", "Karo") else ("female" if name in ("Eve", "Mira") else None)
        know = 0 if genesis_mode else knowledge_for_intelligence(intelligence)
        agents.append(
            spawn_agent(
                start_id + i,
                civ_index,
                spawn_x + random.Random(seed + i).uniform(-5, 5),
                spawn_y + random.Random(seed + i + 1).uniform(-5, 5),
                intelligence,
                seed + civ_index * 1000 + i,
                name=name,
                sex=sex,
                knowledge=know,
                founder_id=start_id + i if genesis_mode and i < 2 else None,
            )
        )
    return agents


def create_child(
    child_id: int,
    civ_index: int,
    x: float,
    y: float,
    parent_a: Agent,
    parent_b: Agent,
    seed: int,
) -> Agent:
    rng = random.Random(seed)
    sex = rng.choice(["male", "female"])
    founder = parent_a.founder_id or parent_a.id
    inherited = parent_a.knowledge & parent_b.knowledge
    if rng.random() < 0.3:
        inherited |= parent_a.knowledge ^ parent_b.knowledge
    return spawn_agent(
        child_id,
        civ_index,
        x,
        y,
        blend_trait(parent_a.intelligence, parent_b.intelligence, rng, 5.0),
        seed,
        sex=sex,
        parent_ids=[parent_a.id, parent_b.id],
        founder_id=founder,
        age=0,
        inherit_knowledge=inherited,
        personality={
            "curiosity": blend_trait(parent_a.curiosity, parent_b.curiosity, rng),
            "aggression": blend_trait(parent_a.aggression, parent_b.aggression, rng),
            "cooperation": blend_trait(parent_a.cooperation, parent_b.cooperation, rng),
            "greed": blend_trait(parent_a.greed, parent_b.greed, rng),
            "bravery": blend_trait(parent_a.bravery, parent_b.bravery, rng),
            "fertility": blend_trait(parent_a.fertility, parent_b.fertility, rng),
        },
    )
