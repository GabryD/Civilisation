from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventType(str, Enum):
    WAR_STARTED = "war_started"
    TECH_DISCOVERED = "tech_discovered"
    FAMINE = "famine"
    SETTLEMENT_FOUNDED = "settlement_founded"
    POPULATION_GROWTH = "population_growth"
    BATTLE = "battle"
    SCRIPTED = "scripted"


INTEREST_SCORES: dict[EventType, float] = {
    EventType.BATTLE: 100.0,
    EventType.WAR_STARTED: 90.0,
    EventType.TECH_DISCOVERED: 70.0,
    EventType.SETTLEMENT_FOUNDED: 60.0,
    EventType.FAMINE: 50.0,
    EventType.POPULATION_GROWTH: 30.0,
    EventType.SCRIPTED: 80.0,
}


@dataclass
class SimEvent:
    tick: int
    year: float
    event_type: EventType
    message: str
    x: float
    y: float
    civ_index: int = -1
    interest_score: float = 0.0
    data: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.interest_score == 0.0:
            self.interest_score = INTEREST_SCORES.get(self.event_type, 10.0)


class EventBus:
    def __init__(self, max_history: int = 500):
        self._history: list[SimEvent] = []
        self._max_history = max_history
        self.latest_banner: str | None = None

    def emit(self, event: SimEvent) -> None:
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history :]
        self.latest_banner = event.message

    @property
    def history(self) -> list[SimEvent]:
        return list(self._history)

    def events_since(self, tick: int) -> list[SimEvent]:
        return [e for e in self._history if e.tick > tick]

    def most_interesting(self, since_tick: int = 0) -> SimEvent | None:
        recent = self.events_since(since_tick)
        if not recent:
            return self._history[-1] if self._history else None
        return max(recent, key=lambda e: e.interest_score)
