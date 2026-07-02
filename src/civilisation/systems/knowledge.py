from __future__ import annotations

from civilisation.agents.citizen import Action, KNOWLEDGE_NAMES
from civilisation.engine.context import SimContext
from civilisation.systems.technology_state import TECH_TREE, KnowledgeItem


def tick_knowledge(ctx: SimContext) -> None:
    rng = ctx.subsystem_rng(30)
    tech = ctx.technology

    for agent in ctx.agents.all_alive():
        for other in ctx.agents.all_alive():
            if other.id == agent.id:
                continue
            dist = (agent.x - other.x) ** 2 + (agent.y - other.y) ** 2
            if dist > 25:
                continue
            if other.knowledge and not (agent.knowledge & other.knowledge):
                shared = other.knowledge & ~agent.knowledge
                if shared and rng.random() < 0.02 * agent.cooperation:
                    agent.knowledge |= shared
                    if agent.knowledge & shared:
                        bit = shared & -shared
                        ctx.chronicle.record(
                            ctx.state.tick,
                            ctx.state.year,
                            "KNOWLEDGE_TAUGHT",
                            {
                                "name": other.name,
                                "knowledge": KNOWLEDGE_NAMES.get(bit, "a skill"),
                                "count": 1,
                            },
                            subject_agent_id=other.id,
                            x=other.x,
                            y=other.y,
                            civ_index=other.civ_index,
                            interest_score=60.0,
                        )

        if agent.curiosity > 0.6 and rng.random() < 0.0005:
            for tech_id, info in TECH_TREE.items():
                if tech.is_discovered(tech_id):
                    continue
                if not tech.can_research(tech_id):
                    continue
                tech.discovered[tech_id] = KnowledgeItem(tech_id, agent.id, ctx.state.tick)
                agent.knowledge |= info["knowledge_bit"]
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "FIRST_FIRE" if tech_id == "fire" else "AGENT_DISCOVERED",
                    {
                        "name": agent.name,
                        "discovery": tech_id.replace("_", " "),
                    },
                    subject_agent_id=agent.id,
                    x=agent.x,
                    y=agent.y,
                    civ_index=agent.civ_index,
                    interest_score=75.0,
                )
                break

    for civ in ctx.agents.civs:
        if civ.agents:
            avg_intel = sum(a.intelligence for a in civ.agents if a.alive) / max(
                1, len([a for a in civ.agents if a.alive])
            )
            civ.tech_level = min(6, int(avg_intel / 15) + len(tech.discovered) // 3)
