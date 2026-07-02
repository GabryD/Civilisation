from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class GovernmentType(Enum):
    TRIBAL = "tribal"
    CHIEFDOM = "chiefdom"
    MONARCHY = "monarchy"
    REPUBLIC = "republic"
    DICTATORSHIP = "dictatorship"


@dataclass
class Faction:
    id: int
    name: str
    founder_agent_id: int
    leader_id: int
    government: GovernmentType = GovernmentType.TRIBAL
    culture_values: dict[str, float] = field(default_factory=lambda: {
        "martial": 0.3, "trade": 0.3, "exploration": 0.3, "spiritual": 0.3,
    })
    member_agent_ids: set[int] = field(default_factory=set)
    settlement_ids: set[int] = field(default_factory=set)
    color: tuple[int, int, int] = (200, 80, 80)
    unrest: float = 0.0
    wealth: float = 0.0
    military_strength: float = 0.0
    tech_level: int = 0


@dataclass
class DiplomacyEdge:
    faction_a: int
    faction_b: int
    relations: float = 0.0  # -1 war to +1 alliance
    at_war: bool = False
    trade_pact: bool = False
    alliance: bool = False


class FactionRegistry:
    def __init__(self) -> None:
        self.factions: list[Faction] = []
        self._diplomacy: dict[tuple[int, int], DiplomacyEdge] = {}
        self._next_id = 0

    def create(
        self,
        name: str,
        founder_id: int,
        leader_id: int,
        color: tuple[int, int, int],
    ) -> Faction:
        f = Faction(
            id=self._next_id,
            name=name,
            founder_agent_id=founder_id,
            leader_id=leader_id,
            color=color,
        )
        self._next_id += 1
        self.factions.append(f)
        return f

    def get(self, faction_id: int) -> Faction | None:
        if 0 <= faction_id < len(self.factions):
            return self.factions[faction_id]
        return None

    def diplomacy(self, a: int, b: int) -> DiplomacyEdge:
        key = (min(a, b), max(a, b))
        if key not in self._diplomacy:
            self._diplomacy[key] = DiplomacyEdge(faction_a=key[0], faction_b=key[1])
        return self._diplomacy[key]
