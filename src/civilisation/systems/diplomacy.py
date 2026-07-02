from __future__ import annotations

from civilisation.engine.context import SimContext


def tick_diplomacy(ctx: SimContext) -> None:
    factions = ctx.factions.factions
    rng = ctx.subsystem_rng(60)

    for i, fa in enumerate(factions):
        for fb in factions[i + 1 :]:
            edge = ctx.factions.diplomacy(fa.id, fb.id)
            dist_settlements = 999.0
            for sa in ctx.economy.settlements:
                for sb in ctx.economy.settlements:
                    if sa.faction_id == fa.id and sb.faction_id == fb.id:
                        d = ((sa.x - sb.x) ** 2 + (sa.y - sb.y) ** 2) ** 0.5
                        dist_settlements = min(dist_settlements, d)

            if dist_settlements < 100:
                edge.relations = min(1.0, edge.relations + 0.01)
            elif dist_settlements > 500:
                edge.relations = max(-1.0, edge.relations - 0.005)

            culture_sim = sum(
                abs(fa.culture_values.get(k, 0) - fb.culture_values.get(k, 0))
                for k in fa.culture_values
            )
            edge.relations -= culture_sim * 0.01

            if edge.relations > 0.6 and not edge.trade_pact and rng.random() < 0.02:
                edge.trade_pact = True
                edge.relations = min(1.0, edge.relations + 0.1)

            if edge.relations > 0.8 and not edge.alliance and rng.random() < 0.01:
                edge.alliance = True

            if edge.relations < -0.5 and not edge.at_war and rng.random() < 0.03:
                edge.at_war = True
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "WAR_DECLARED",
                    {"attacker": fa.name, "defender": fb.name},
                    faction_id=fa.id,
                    interest_score=90.0,
                )

            if edge.at_war and edge.relations > 0.2:
                edge.at_war = False
                edge.relations = 0.0
