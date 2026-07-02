from __future__ import annotations

from civilisation.engine.context import SimContext


def tick_warfare(ctx: SimContext) -> None:
    rng = ctx.subsystem_rng(70)

    for i, fa in enumerate(ctx.factions.factions):
        for fb in ctx.factions.factions[i + 1 :]:
            edge = ctx.factions.diplomacy(fa.id, fb.id)
            if not edge.at_war:
                continue

            army_a = fa.military_strength
            army_b = fb.military_strength
            if army_a < 1 or army_b < 1:
                continue

            if rng.random() > 0.05:
                continue

            power_ratio = army_a / (army_a + army_b)
            winner = fa if rng.random() < power_ratio else fb
            loser = fb if winner is fa else fa

            casualties_a = int(rng.uniform(1, 5) * (1 - power_ratio))
            casualties_b = int(rng.uniform(1, 5) * power_ratio)

            for fac, n in ((fa, casualties_a), (fb, casualties_b)):
                members = list(fac.member_agent_ids)
                rng.shuffle(members)
                for aid in members[:n]:
                    agent = ctx.agents.get_agent(aid)
                    if agent and agent.alive:
                        agent.alive = False
                        ctx.chronicle.record(
                            ctx.state.tick,
                            ctx.state.year,
                            "AGENT_DIED",
                            {"name": agent.name, "cause": "battle", "age": agent.age},
                            subject_agent_id=agent.id,
                            x=agent.x,
                            y=agent.y,
                        )

            bx = (ctx.economy.settlements[0].x if ctx.economy.settlements else 0)
            by = (ctx.economy.settlements[0].y if ctx.economy.settlements else 0)
            ctx.chronicle.record(
                ctx.state.tick,
                ctx.state.year,
                "BATTLE",
                {"outcome": f"{winner.name} defeated {loser.name}"},
                faction_id=winner.id,
                x=bx,
                y=by,
                interest_score=95.0,
            )

            loser.unrest = min(1.0, loser.unrest + 0.2)
            edge.relations = max(-1.0, edge.relations - 0.1)
