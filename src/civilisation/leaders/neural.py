from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from civilisation.engine.context import SimContext

try:
    import torch
    import torch.nn as nn

    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


class LeaderPolicy(nn.Module if TORCH_AVAILABLE else object):  # type: ignore[misc]
    """Small policy network for faction leaders (~100k params)."""

    def __init__(self, input_dim: int = 12, hidden: int = 64, output_dim: int = 6):
        if TORCH_AVAILABLE:
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(input_dim, hidden),
                nn.ReLU(),
                nn.Linear(hidden, hidden),
                nn.ReLU(),
                nn.Linear(hidden, output_dim),
            )
        self._rng = random.Random(42)

    def forward(self, x):  # type: ignore[no-untyped-def]
        if TORCH_AVAILABLE:
            return self.net(x)
        return None

    def decide(self, state_vector: list[float]) -> str:
        actions = ["expand", "trade", "research", "war", "diplomacy", "consolidate"]
        if TORCH_AVAILABLE:
            with torch.no_grad():
                t = torch.tensor([state_vector], dtype=torch.float32)
                logits = self.forward(t)[0]
                idx = int(torch.argmax(logits).item())
                return actions[min(idx, len(actions) - 1)]
        weights = state_vector[:6] if len(state_vector) >= 6 else state_vector + [0.0] * 6
        return actions[max(range(6), key=lambda i: weights[i])]


class LeaderCouncil:
    """Neural/rule-based leaders for faction high-level decisions."""

    def __init__(self, ctx: SimContext):
        self.ctx = ctx
        self.policies: dict[int, LeaderPolicy] = {}

    def _state_vector(self, faction_id: int) -> list[float]:
        fac = self.ctx.factions.get(faction_id)
        if not fac:
            return [0.0] * 12
        members = len(fac.member_agent_ids)
        return [
            members / 100.0,
            fac.wealth / 100.0,
            fac.military_strength / 50.0,
            fac.unrest,
            fac.culture_values.get("martial", 0),
            fac.culture_values.get("trade", 0),
            self.ctx.technology.era_level(faction_id) / 6.0,
            len(self.ctx.economy.settlements) / 10.0,
            self.ctx.disease.medicine_level,
            self.ctx.climate.drought_years / 10.0,
            self.ctx.exploration.exploration_ratio(
                self.ctx.world.width * self.ctx.world.height
            ),
            sum(1 for _ in self.ctx.factions.factions) / 10.0,
        ]

    def tick(self) -> None:
        rng = self.ctx.subsystem_rng(110)
        for fac in self.ctx.factions.factions:
            if fac.id not in self.policies:
                self.policies[fac.id] = LeaderPolicy()
            policy = self.policies[fac.id]
            action = policy.decide(self._state_vector(fac.id))

            if action == "war":
                for other in self.ctx.factions.factions:
                    if other.id != fac.id:
                        edge = self.ctx.factions.diplomacy(fac.id, other.id)
                        if edge.relations < 0 and rng.random() < 0.1:
                            edge.at_war = True
            elif action == "trade":
                for other in self.ctx.factions.factions:
                    if other.id != fac.id:
                        edge = self.ctx.factions.diplomacy(fac.id, other.id)
                        edge.trade_pact = True
                        edge.relations = min(1.0, edge.relations + 0.05)
            elif action == "research":
                self.ctx.technology.research_points[fac.id] = (
                    self.ctx.technology.research_points.get(fac.id, 0) + 5.0
                )
            elif action == "diplomacy":
                for other in self.ctx.factions.factions:
                    if other.id != fac.id:
                        edge = self.ctx.factions.diplomacy(fac.id, other.id)
                        edge.relations = min(1.0, edge.relations + 0.1)
            elif action == "consolidate":
                fac.unrest = max(0.0, fac.unrest - 0.05)
