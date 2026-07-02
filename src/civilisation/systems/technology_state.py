from __future__ import annotations

from dataclasses import dataclass, field


TECH_TREE: dict[str, dict] = {
    "fire": {"era": 0, "cost": 10, "requires": [], "knowledge_bit": 1},
    "stone_tools": {"era": 0, "cost": 20, "requires": ["fire"], "knowledge_bit": 2},
    "cooking": {"era": 0, "cost": 15, "requires": ["fire"], "knowledge_bit": 8},
    "agriculture": {"era": 1, "cost": 40, "requires": ["stone_tools"], "knowledge_bit": 4},
    "pottery": {"era": 1, "cost": 30, "requires": ["fire"], "knowledge_bit": 16},
    "writing": {"era": 2, "cost": 60, "requires": ["pottery"], "knowledge_bit": 32},
    "bronze": {"era": 2, "cost": 80, "requires": ["stone_tools"], "knowledge_bit": 64},
    "iron": {"era": 3, "cost": 100, "requires": ["bronze"], "knowledge_bit": 128},
    "medicine": {"era": 3, "cost": 90, "requires": ["writing"], "knowledge_bit": 256},
    "steam": {"era": 4, "cost": 150, "requires": ["iron"], "knowledge_bit": 512},
    "electricity": {"era": 5, "cost": 200, "requires": ["steam"], "knowledge_bit": 1024},
}


@dataclass
class KnowledgeItem:
    tech_id: str
    discovered_by: int
    discovered_tick: int
    spread_count: int = 0


@dataclass
class TechnologyState:
    discovered: dict[str, KnowledgeItem] = field(default_factory=dict)
    research_points: dict[int, float] = field(default_factory=dict)  # faction_id -> points
    faction_tech_level: dict[int, int] = field(default_factory=dict)

    def is_discovered(self, tech_id: str) -> bool:
        return tech_id in self.discovered

    def can_research(self, tech_id: str) -> bool:
        if tech_id not in TECH_TREE:
            return False
        if self.is_discovered(tech_id):
            return False
        for req in TECH_TREE[tech_id]["requires"]:
            if not self.is_discovered(req):
                return False
        return True

    def era_level(self, faction_id: int) -> int:
        return self.faction_tech_level.get(faction_id, 0)
