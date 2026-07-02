from __future__ import annotations

from civilisation.engine.context import SimContext
from civilisation.factions.registry import GovernmentType


def tick_factions(ctx: SimContext) -> None:
    factions = ctx.factions
    rng = ctx.subsystem_rng(50)

    settlement_factions: dict[int, int] = {}
    for settlement in ctx.economy.settlements:
        members = [a for a in ctx.agents.all_alive() if a.settlement_id == settlement.id]
        if len(members) < 8:
            continue

        existing_fid = settlement.faction_id
        if existing_fid >= 0 and factions.get(existing_fid):
            fac = factions.get(existing_fid)
            if fac:
                for a in members:
                    fac.member_agent_ids.add(a.id)
                    a.faction_id = fac.id
                settlement_factions[settlement.id] = fac.id
            continue

        leader = max(members, key=lambda a: a.skills.get("leadership", 0) + a.status)
        founder = members[0]
        name = f"People of {settlement.name.split()[0]}"
        color = ctx.agents.civs[leader.civ_index].color if ctx.agents.civs else (200, 80, 80)
        fac = factions.create(name, founder.id, leader.id, color)
        for a in members:
            fac.member_agent_ids.add(a.id)
            a.faction_id = fac.id
        settlement.faction_id = fac.id
        settlement_factions[settlement.id] = fac.id

        if fac.id > 0:
            gov = GovernmentType.CHIEFDOM
        else:
            gov = GovernmentType.TRIBAL
        fac.government = gov

        ctx.chronicle.record(
            ctx.state.tick,
            ctx.state.year,
            "FACTION_FORMED",
            {"faction": fac.name, "leader": leader.name},
            subject_agent_id=leader.id,
            faction_id=fac.id,
            x=settlement.x,
            y=settlement.y,
            interest_score=75.0,
        )

    for fac in factions.factions:
        members = [ctx.agents.get_agent(aid) for aid in fac.member_agent_ids]
        members = [m for m in members if m and m.alive]
        if not members:
            continue
        hunt_ratio = sum(1 for m in members if m.skills.get("hunting", 0) > 0.3) / len(members)
        farm_ratio = sum(1 for m in members if m.skills.get("farming", 0) > 0.3) / len(members)
        fac.culture_values["martial"] = min(1.0, hunt_ratio + fac.culture_values["martial"] * 0.99)
        fac.culture_values["trade"] = min(1.0, farm_ratio * 0.5 + fac.culture_values["trade"] * 0.99)
        fac.military_strength = sum(m.strength + m.skills.get("combat", 0) for m in members)
        fac.wealth = sum(m.wealth for m in members)
        fac.unrest = max(0, fac.unrest + (0.01 if any(m.hunger > 0.8 for m in members) else -0.005))

        if len(members) > 50 and fac.government == GovernmentType.CHIEFDOM:
            fac.government = GovernmentType.MONARCHY
        if len(members) > 200 and fac.unrest > 0.7 and rng.random() < 0.01:
            fac.government = GovernmentType.REPUBLIC
            ctx.chronicle.record(
                ctx.state.tick,
                ctx.state.year,
                "WORLD_EVENT",
                {"description": f"The {fac.name} overthrew their leader and formed a republic"},
                faction_id=fac.id,
                interest_score=80.0,
            )

        new_leader = max(members, key=lambda a: a.skills.get("leadership", 0) + a.status)
        if new_leader.id != fac.leader_id and rng.random() < 0.02:
            fac.leader_id = new_leader.id

        ctx.technology.faction_tech_level[fac.id] = ctx.agents.civs[0].tech_level if ctx.agents.civs else 0
