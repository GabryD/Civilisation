from __future__ import annotations

from civilisation.engine.context import SimContext
from civilisation.systems.technology_state import TECH_TREE, KnowledgeItem


def tick_technology(ctx: SimContext) -> None:
    tech = ctx.technology
    rng = ctx.subsystem_rng(90)

    for faction in ctx.factions.factions:
        members = [
            ctx.agents.get_agent(aid)
            for aid in faction.member_agent_ids
        ]
        members = [m for m in members if m and m.alive]
        if not members:
            continue

        edu = sum(m.intelligence + m.skills.get("toolmaking", 0) * 10 for m in members)
        tech.research_points[faction.id] = tech.research_points.get(faction.id, 0) + edu * 0.001

        for tech_id, info in TECH_TREE.items():
            if tech.is_discovered(tech_id):
                continue
            if not tech.can_research(tech_id):
                continue
            if tech.research_points.get(faction.id, 0) >= info["cost"]:
                discoverer = max(members, key=lambda m: m.intelligence)
                tech.discovered[tech_id] = KnowledgeItem(
                    tech_id, discoverer.id, ctx.state.tick
                )
                tech.research_points[faction.id] -= info["cost"]
                for m in members:
                    m.knowledge |= info["knowledge_bit"]
                tech.faction_tech_level[faction.id] = info["era"]
                if tech_id == "medicine":
                    ctx.disease.medicine_level = min(1.0, ctx.disease.medicine_level + 0.3)
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "AGENT_DISCOVERED",
                    {
                        "name": discoverer.name,
                        "discovery": tech_id.replace("_", " "),
                    },
                    subject_agent_id=discoverer.id,
                    x=discoverer.x,
                    y=discoverer.y,
                    interest_score=70.0,
                )

    if ctx.state.tick % (ctx.ticks_per_year * 50) == 0:
        for civ in ctx.agents.civs:
            if civ.tech_level < 6 and civ.total_population > 20 * (civ.tech_level + 1):
                civ.tech_level += 1
