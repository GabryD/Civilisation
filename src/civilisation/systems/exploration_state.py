from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ExplorationState:
    explored: set[tuple[int, int]] = field(default_factory=set)
    routes: list[tuple[tuple[float, float], tuple[float, float]]] = field(default_factory=list)

    def explore_tile(self, tx: int, ty: int) -> bool:
        key = (tx, ty)
        if key in self.explored:
            return False
        self.explored.add(key)
        return True

    def is_explored(self, tx: int, ty: int) -> bool:
        return (tx, ty) in self.explored

    def exploration_ratio(self, world_area: int) -> float:
        if world_area <= 0:
            return 0.0
        return len(self.explored) / world_area
