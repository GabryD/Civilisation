from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class SettlementTier(Enum):
    CAMP = "camp"
    VILLAGE = "village"
    TOWN = "town"
    CITY = "city"
    METROPOLIS = "metropolis"


class BuildingType(Enum):
    HOUSE = "house"
    FARM = "farm"
    WELL = "well"
    GRANARY = "granary"
    WORKSHOP = "workshop"
    MARKET = "market"
    TEMPLE = "temple"
    SCHOOL = "school"
    HOSPITAL = "hospital"
    FORT = "fort"


@dataclass
class Building:
    id: int
    settlement_id: int
    building_type: BuildingType
    x: float
    y: float
    level: int = 1


@dataclass
class Settlement:
    id: int
    name: str
    x: float
    y: float
    founder_id: int
    population: int = 0
    food_stores: float = 10.0
    wealth: float = 0.0
    tier: SettlementTier = SettlementTier.CAMP
    building_ids: list[int] = field(default_factory=list)
    ticks_established: int = 0
    faction_id: int = -1


@dataclass
class EconomyState:
    settlements: list[Settlement] = field(default_factory=list)
    buildings: list[Building] = field(default_factory=list)
    _next_settlement_id: int = 0
    _next_building_id: int = 0
    market_prices: dict[str, float] = field(default_factory=lambda: {
        "food": 1.0, "wood": 1.0, "stone": 2.0, "metal": 5.0,
    })

    def create_settlement(self, name: str, x: float, y: float, founder_id: int) -> Settlement:
        s = Settlement(
            id=self._next_settlement_id,
            name=name,
            x=x,
            y=y,
            founder_id=founder_id,
        )
        self._next_settlement_id += 1
        self.settlements.append(s)
        return s

    def add_building(self, settlement_id: int, btype: BuildingType, x: float, y: float) -> Building:
        b = Building(
            id=self._next_building_id,
            settlement_id=settlement_id,
            building_type=btype,
            x=x,
            y=y,
        )
        self._next_building_id += 1
        self.buildings.append(b)
        if 0 <= settlement_id < len(self.settlements):
            self.settlements[settlement_id].building_ids.append(b.id)
        return b

    def settlement_at(self, x: float, y: float, radius: float = 15.0) -> Settlement | None:
        for s in self.settlements:
            if (s.x - x) ** 2 + (s.y - y) ** 2 <= radius ** 2:
                return s
        return None

    def tier_for_population(self, pop: int, buildings: int) -> SettlementTier:
        if pop >= 500 and buildings >= 8:
            return SettlementTier.METROPOLIS
        if pop >= 150 and buildings >= 5:
            return SettlementTier.CITY
        if pop >= 50 and buildings >= 3:
            return SettlementTier.TOWN
        if pop >= 12:
            return SettlementTier.VILLAGE
        return SettlementTier.CAMP
