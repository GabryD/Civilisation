from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from civilisation.engine.events import EventBus, EventType, SimEvent


@dataclass
class ChronicleEntry:
    tick: int
    year: float
    template_key: str
    message: str
    subject_agent_id: int = -1
    faction_id: int = -1
    x: float = 0.0
    y: float = 0.0
    payload: dict[str, Any] = field(default_factory=dict)
    interest_score: float = 50.0


TEMPLATES: dict[str, Callable[[dict[str, Any]], str]] = {
    "AGENT_FORAGED": lambda p: (
        f"{p['name']} foraged in a {p.get('biome', 'area')} near ({p['x']:.0f}, {p['y']:.0f})"
    ),
    "AGENT_HUNTED": lambda p: f"{p['name']} hunted prey near ({p['x']:.0f}, {p['y']:.0f})",
    "AGENT_DIED": lambda p: (
        f"{p['name']} died of {p.get('cause', 'unknown causes')} at age {p.get('age', '?')}"
    ),
    "AGENT_BORN": lambda p: (
        f"{p['name']}, {p.get('lineage', 'a newborn')}, was born"
    ),
    "AGENT_DISCOVERED": lambda p: (
        f"{p['name']} discovered a {p.get('discovery', 'new area')}"
    ),
    "FIRST_FIRE": lambda p: f"{p['name']} discovered fire",
    "KNOWLEDGE_TAUGHT": lambda p: (
        f"{p['name']} taught {p.get('knowledge', 'a skill')} to {p.get('count', 1)} others"
    ),
    "SETTLEMENT_FOUNDED": lambda p: (
        f"{p.get('founder', 'A band')} founded {p.get('settlement', 'a settlement')} "
        f"— population {p.get('pop', 0)}"
    ),
    "SETTLEMENT_GROWS": lambda p: (
        f"{p.get('settlement', 'A settlement')} grew to a {p.get('tier', 'village')}"
    ),
    "FACTION_FORMED": lambda p: (
        f"The {p.get('faction', 'tribe')} formed under {p.get('leader', 'a leader')}"
    ),
    "WAR_DECLARED": lambda p: (
        f"{p.get('attacker', 'A faction')} declared war on {p.get('defender', 'a rival')}"
    ),
    "BATTLE": lambda p: (
        f"Battle at ({p['x']:.0f}, {p['y']:.0f}): {p.get('outcome', 'fighting continues')}"
    ),
    "PLAGUE": lambda p: (
        f"The {p.get('strain', 'plague')} spreads through {p.get('settlement', 'the land')}"
    ),
    "LINEAGE_MILESTONE": lambda p: (
        f"Descendants of {p.get('founder', 'the founder')}: {p.get('count', 0):,}"
    ),
    "WORLD_EVENT": lambda p: p.get("description", "A world-shaking event occurred"),
    "WILDLIFE": lambda p: p.get("description", "Wildlife stirs"),
    "EXPLORED": lambda p: (
        f"{p['name']} explored unknown land at ({p['x']:.0f}, {p['y']:.0f})"
    ),
}


EVENT_TYPE_MAP: dict[str, EventType] = {
    "FIRST_FIRE": EventType.TECH_DISCOVERED,
    "KNOWLEDGE_TAUGHT": EventType.TECH_DISCOVERED,
    "SETTLEMENT_FOUNDED": EventType.SETTLEMENT_FOUNDED,
    "SETTLEMENT_GROWS": EventType.POPULATION_GROWTH,
    "FACTION_FORMED": EventType.SETTLEMENT_FOUNDED,
    "WAR_DECLARED": EventType.WAR_STARTED,
    "BATTLE": EventType.BATTLE,
    "PLAGUE": EventType.FAMINE,
    "AGENT_DIED": EventType.FAMINE,
    "AGENT_BORN": EventType.POPULATION_GROWTH,
    "LINEAGE_MILESTONE": EventType.POPULATION_GROWTH,
    "WORLD_EVENT": EventType.SCRIPTED,
}


class Chronicle:
    def __init__(self, events: EventBus, max_history: int = 1000):
        self._events = events
        self._history: list[ChronicleEntry] = []
        self._max_history = max_history
        self._lineage_announced: set[int] = set()

    @property
    def history(self) -> list[ChronicleEntry]:
        return list(self._history)

    def record(
        self,
        tick: int,
        year: float,
        template_key: str,
        payload: dict[str, Any],
        *,
        subject_agent_id: int = -1,
        faction_id: int = -1,
        x: float = 0.0,
        y: float = 0.0,
        interest_score: float = 0.0,
        civ_index: int = -1,
    ) -> ChronicleEntry:
        formatter = TEMPLATES.get(template_key, lambda p: p.get("description", template_key))
        message = formatter({**payload, "x": x, "y": y})
        entry = ChronicleEntry(
            tick=tick,
            year=year,
            template_key=template_key,
            message=message,
            subject_agent_id=subject_agent_id,
            faction_id=faction_id,
            x=x,
            y=y,
            payload=payload,
            interest_score=interest_score or 50.0,
        )
        self._history.append(entry)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history :]

        event_type = EVENT_TYPE_MAP.get(template_key, EventType.SCRIPTED)
        self._events.emit(
            SimEvent(
                tick=tick,
                year=year,
                event_type=event_type,
                message=message,
                x=x,
                y=y,
                civ_index=civ_index,
                interest_score=entry.interest_score,
                data={"template": template_key, **payload},
            )
        )
        return entry

    def maybe_lineage_milestone(
        self,
        tick: int,
        year: float,
        founder_id: int,
        founder_name: str,
        count: int,
        milestones: tuple[int, ...] = (10, 25, 50, 100, 500, 1000, 5000),
    ) -> None:
        for m in milestones:
            key = founder_id * 100000 + m
            if count >= m and key not in self._lineage_announced:
                self._lineage_announced.add(key)
                self.record(
                    tick,
                    year,
                    "LINEAGE_MILESTONE",
                    {"founder": founder_name, "count": count},
                    subject_agent_id=founder_id,
                    interest_score=65.0,
                )
