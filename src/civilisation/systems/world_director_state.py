from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class WorldDirectorState:
    last_evaluation_year: int = 0
    evaluation_interval: int = 25
    pending_events: list[dict] = field(default_factory=list)
