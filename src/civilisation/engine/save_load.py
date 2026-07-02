from __future__ import annotations

import json
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np


@dataclass
class TickSnapshot:
    tick: int
    year: float
    agent_positions: list[tuple[float, float]]
    civ_populations: list[int]
    camera_x: float
    camera_y: float
    events: list[dict[str, Any]] = field(default_factory=list)


class ReplayStore:
    """Compressed per-tick snapshots for replay rendering."""

    def __init__(self):
        self.snapshots: list[TickSnapshot] = []

    def add(self, snapshot: TickSnapshot) -> None:
        self.snapshots.append(snapshot)

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = [
            {
                "tick": s.tick,
                "year": s.year,
                "agents": s.agent_positions,
                "pops": s.civ_populations,
                "cam": [s.camera_x, s.camera_y],
                "events": s.events,
            }
            for s in self.snapshots
        ]
        raw = json.dumps(data).encode("utf-8")
        path.write_bytes(zlib.compress(raw, level=6))

    @classmethod
    def load(cls, path: str | Path) -> ReplayStore:
        raw = zlib.decompress(Path(path).read_bytes())
        data = json.loads(raw.decode("utf-8"))
        store = cls()
        for item in data:
            store.snapshots.append(
                TickSnapshot(
                    tick=item["tick"],
                    year=item["year"],
                    agent_positions=[tuple(p) for p in item["agents"]],
                    civ_populations=item["pops"],
                    camera_x=item["cam"][0],
                    camera_y=item["cam"][1],
                    events=item.get("events", []),
                )
            )
        return store

    def __len__(self) -> int:
        return len(self.snapshots)
