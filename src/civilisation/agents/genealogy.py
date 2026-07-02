from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class GenealogyGraph:
    founders: list[int] = field(default_factory=list)
    _children: dict[int, list[int]] = field(default_factory=dict)
    _parents: dict[int, list[int]] = field(default_factory=dict)
    _generations: dict[int, int] = field(default_factory=dict)
    _founder_of: dict[int, int] = field(default_factory=dict)
    _alive_count_by_founder: dict[int, int] = field(default_factory=dict)
    _total_descendants: dict[int, int] = field(default_factory=dict)

    def register_founder(self, agent_id: int) -> None:
        if agent_id not in self.founders:
            self.founders.append(agent_id)
        self._generations[agent_id] = 0
        self._founder_of[agent_id] = agent_id
        self._alive_count_by_founder.setdefault(agent_id, 0)
        self._total_descendants.setdefault(agent_id, 0)

    def register_birth(
        self,
        child_id: int,
        parent_ids: list[int],
        founder_id: int | None = None,
    ) -> None:
        self._parents[child_id] = list(parent_ids)
        for pid in parent_ids:
            self._children.setdefault(pid, []).append(child_id)
        if parent_ids:
            gen = max(self._generations.get(p, 0) for p in parent_ids) + 1
        else:
            gen = 0
        self._generations[child_id] = gen
        fid = founder_id
        if fid is None and parent_ids:
            fid = self._founder_of.get(parent_ids[0], parent_ids[0])
        if fid is not None:
            self._founder_of[child_id] = fid
            self._total_descendants[fid] = self._total_descendants.get(fid, 0) + 1
            self._alive_count_by_founder[fid] = self._alive_count_by_founder.get(fid, 0) + 1

    def register_death(self, agent_id: int) -> None:
        fid = self._founder_of.get(agent_id)
        if fid is not None and self._alive_count_by_founder.get(fid, 0) > 0:
            self._alive_count_by_founder[fid] -= 1

    def generation(self, agent_id: int) -> int:
        return self._generations.get(agent_id, 0)

    def founder_id(self, agent_id: int) -> int | None:
        return self._founder_of.get(agent_id)

    def descendant_count(self, founder_id: int) -> int:
        return self._total_descendants.get(founder_id, 0)

    def living_descendants(self, founder_id: int) -> int:
        return self._alive_count_by_founder.get(founder_id, 0)

    def parent_label(self, agent_id: int, names: dict[int, str]) -> str:
        parents = self._parents.get(agent_id, [])
        if not parents:
            return ""
        if len(parents) == 1:
            return f"child of {names.get(parents[0], 'unknown')}"
        return f"child of {names.get(parents[0], '?')} and {names.get(parents[1], '?')}"
