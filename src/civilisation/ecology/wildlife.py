from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import random


class WildlifeType(Enum):
    HERBIVORE = "herbivore"
    CARNIVORE = "carnivore"
    OMNIVORE = "omnivore"
    SCAVENGER = "scavenger"


class WildlifeState(Enum):
    WANDER = "wander"
    FLEE = "flee"
    HUNT = "hunt"
    MIGRATE = "migrate"
    SLEEP = "sleep"
    MATE = "mate"


@dataclass
class WildlifeAgent:
    id: int
    species: str
    wildlife_type: WildlifeType
    x: float
    y: float
    hunger: float = 0.3
    state: WildlifeState = WildlifeState.WANDER
    alive: bool = True
    domesticated: bool = False
    owner_civ: int = -1
    population_contribution: float = 1.0


@dataclass
class EcologyState:
    wildlife: list[WildlifeAgent] = field(default_factory=list)
    tile_prey: dict[tuple[int, int], float] = field(default_factory=dict)
    _next_id: int = 0
    domestication_progress: dict[tuple[int, int], float] = field(default_factory=dict)

    def spawn_wildlife(
        self,
        count: int,
        world_width: int,
        world_height: int,
        seed: int,
    ) -> None:
        rng = random.Random(seed)
        species_map = [
            ("deer", WildlifeType.HERBIVORE),
            ("wolf", WildlifeType.CARNIVORE),
            ("boar", WildlifeType.OMNIVORE),
            ("crow", WildlifeType.SCAVENGER),
        ]
        for i in range(count):
            species, wtype = species_map[i % len(species_map)]
            self.wildlife.append(
                WildlifeAgent(
                    id=self._next_id,
                    species=species,
                    wildlife_type=wtype,
                    x=rng.uniform(0, world_width),
                    y=rng.uniform(0, world_height),
                )
            )
            self._next_id += 1

    def prey_at(self, tx: int, ty: int) -> float:
        return self.tile_prey.get((tx, ty), 1.0)

    def deplete_prey(self, tx: int, ty: int, amount: float) -> float:
        current = self.tile_prey.get((tx, ty), 1.0)
        taken = min(current, amount)
        self.tile_prey[(tx, ty)] = max(0.0, current - amount)
        return taken
