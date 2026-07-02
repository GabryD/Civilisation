from __future__ import annotations

from civilisation.engine.context import SimContext


def tick_disease(ctx: SimContext) -> None:
    disease = ctx.disease
    disease.ensure_default_strains()
    disease.global_modifier = ctx.disease_rate
    rng = ctx.subsystem_rng(80)

    medicine_bits = sum(
        1 for a in ctx.agents.all_alive() if a.skills.get("medicine", 0) > 0.3
    )
    disease.medicine_level = min(1.0, medicine_bits * 0.05 + len(ctx.technology.discovered) * 0.05)

    for settlement in ctx.economy.settlements:
        members = [a for a in ctx.agents.all_alive() if a.settlement_id == settlement.id]
        if not members:
            continue

        ty, tx = ctx.world.tiles.sample(settlement.x, settlement.y)
        base_risk = float(ctx.world.tiles.disease_risk[ty, tx]) * disease.global_modifier

        infected = sum(1 for m in members if m.disease_state == "infected")
        if infected == 0 and rng.random() < base_risk * 0.01:
            strain = rng.choice(disease.strains)
            victim = rng.choice(members)
            victim.disease_state = "infected"
            victim.infection_ticks = 0
            ctx.chronicle.record(
                ctx.state.tick,
                ctx.state.year,
                "PLAGUE",
                {"strain": strain.name, "settlement": settlement.name},
                x=settlement.x,
                y=settlement.y,
                interest_score=75.0,
            )

        for agent in members:
            if agent.disease_state != "infected":
                if infected > 0 and rng.random() < 0.05 * disease.global_modifier:
                    agent.disease_state = "infected"
                    agent.infection_ticks = 0
                continue

            agent.infection_ticks += 1
            strain = disease.strains[0]
            mortality = strain.mortality * (1.0 - disease.medicine_level * 0.7)
            agent.health -= strain.infectiousness * 0.02

            if agent.infection_ticks > 10 and rng.random() < mortality * 0.1:
                agent.alive = False
                agent.disease_state = "removed"
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "AGENT_DIED",
                    {"name": agent.name, "cause": f"{strain.name}", "age": agent.age},
                    subject_agent_id=agent.id,
                    x=agent.x,
                    y=agent.y,
                )
            elif agent.infection_ticks > 20 and rng.random() < 0.3 + disease.medicine_level * 0.3:
                agent.disease_state = "recovered"
