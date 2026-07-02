from __future__ import annotations

from civilisation.agents.citizen import (
    Action,
    KNOWLEDGE_FIRE,
    KNOWLEDGE_NAMES,
    Skill,
)
from civilisation.engine.context import SimContext


def tick_agents(ctx: SimContext) -> None:
    tiles = ctx.world.tiles
    w, h = ctx.world.width, ctx.world.height
    rng = ctx.subsystem_rng(20)
    medicine = ctx.disease.medicine_level

    for civ in ctx.agents.civs:
        for agent in civ.agents:
            if not agent.alive:
                continue

            agent.apply_passive_needs(
                tiles, ctx.ticks_per_year,
                age_this_tick=(ctx.state.tick % ctx.ticks_per_year == 0),
            )

            if agent.pregnant_ticks == 0 and agent.partner_id is not None:
                partner = ctx.agents.get_agent(agent.partner_id)
                if partner and partner.alive:
                    ctx.agents.queue_birth(agent, partner)
                agent.partner_id = None

            action = agent.select_action()

            if not agent.can_act(action):
                action = Action.WANDER if agent.age_band.value != "infant" else Action.IDLE

            ty, tx = tiles.sample(agent.x, agent.y)
            biome_name = ctx.world.biome_name_at(agent.x, agent.y)
            speed = 2.0 / max(0.5, float(tiles.traversal_cost[ty, tx]))

            if action == Action.WANDER:
                agent.x += agent._rng.uniform(-speed, speed)
                agent.y += agent._rng.uniform(-speed, speed)
                agent.energy = max(0.0, agent.energy - 0.02)

            elif action == Action.FORAGE:
                yield_amt = float(tiles.food_yield[ty, tx])
                if yield_amt > 0.05:
                    taken = min(yield_amt, 0.2)
                    tiles.food_yield[ty, tx] = max(0.0, yield_amt - taken)
                    agent.hunger = max(0.0, agent.hunger - taken * 1.2)
                    agent.energy = max(0.0, agent.energy - 0.05)
                    agent.skills[Skill.FARMING.value] = min(
                        1.0, agent.skills.get(Skill.FARMING.value, 0) + 0.01
                    )
                    if rng.random() < 0.05:
                        ctx.chronicle.record(
                            ctx.state.tick,
                            ctx.state.year,
                            "AGENT_FORAGED",
                            {"name": agent.name, "biome": biome_name},
                            subject_agent_id=agent.id,
                            x=agent.x,
                            y=agent.y,
                            civ_index=agent.civ_index,
                        )
                agent.x += agent._rng.uniform(-1, 1)
                agent.y += agent._rng.uniform(-1, 1)

            elif action == Action.HUNT:
                prey = ctx.ecology.deplete_prey(tx, ty, 0.15 + agent.skill_level(Skill.HUNTING) * 0.1)
                if prey > 0:
                    agent.hunger = max(0.0, agent.hunger - 0.25 * prey)
                    agent.skills[Skill.HUNTING.value] = min(
                        1.0, agent.skills.get(Skill.HUNTING.value, 0) + 0.02
                    )
                    ctx.chronicle.record(
                        ctx.state.tick,
                        ctx.state.year,
                        "AGENT_HUNTED",
                        {"name": agent.name},
                        subject_agent_id=agent.id,
                        x=agent.x,
                        y=agent.y,
                        civ_index=agent.civ_index,
                        interest_score=40.0,
                    )
                agent.energy = max(0.0, agent.energy - 0.08)

            elif action == Action.BUILD:
                agent.shelter = min(1.0, agent.shelter + 0.1)
                agent.skills[Skill.CONSTRUCTION.value] = min(
                    1.0, agent.skills.get(Skill.CONSTRUCTION.value, 0) + 0.02
                )
                agent.energy = max(0.0, agent.energy - 0.06)

            elif action == Action.SOCIALIZE:
                agent.belonging = min(1.0, agent.belonging + 0.08)
                agent.happiness = min(1.0, agent.happiness + 0.05)
                agent.energy = max(0.0, agent.energy - 0.02)

            elif action == Action.MIGRATE:
                agent.x += agent._rng.uniform(-speed * 3, speed * 3)
                agent.y += agent._rng.uniform(-speed * 3, speed * 3)
                agent.energy = max(0.0, agent.energy - 0.1)

            elif action == Action.REPRODUCE:
                partner = ctx.agents.find_partner(agent, rng)
                if partner:
                    mother = agent if agent.sex == "female" else partner
                    father = partner if mother is agent else agent
                    if mother.pregnant_ticks == 0:
                        mother.pregnant_ticks = mother.gestation_total
                        mother.partner_id = father.id
                        mother.hunger = min(1.0, mother.hunger + 0.1)

            elif action == Action.EXPLORE:
                agent.x += agent._rng.uniform(-speed * 2, speed * 2)
                agent.y += agent._rng.uniform(-speed * 2, speed * 2)
                if ctx.exploration.explore_tile(tx, ty):
                    ctx.chronicle.record(
                        ctx.state.tick,
                        ctx.state.year,
                        "EXPLORED",
                        {"name": agent.name},
                        subject_agent_id=agent.id,
                        x=agent.x,
                        y=agent.y,
                        civ_index=agent.civ_index,
                    )
                agent.energy = max(0.0, agent.energy - 0.05)

            elif action == Action.TEACH:
                agent.energy = max(0.0, agent.energy - 0.03)

            agent.x = max(0, min(w - 1, agent.x))
            agent.y = max(0, min(h - 1, agent.y))

            water = tiles.water_access[ty, tx]
            nutrition = 1.0 - agent.hunger
            agent.health = min(
                1.0,
                agent.health
                + (nutrition * 0.01 + water * 0.005 + agent.shelter * 0.005) * medicine
                - tiles.disease_risk[ty, tx] * 0.002,
            )

            death_risk = agent.annual_death_risk(medicine)
            if agent.age >= 40 and ctx.state.tick % ctx.ticks_per_year == 0 and rng.random() < death_risk:
                agent.alive = False
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "AGENT_DIED",
                    {"name": agent.name, "cause": "old age", "age": agent.age},
                    subject_agent_id=agent.id,
                    x=agent.x,
                    y=agent.y,
                    civ_index=agent.civ_index,
                )

            if agent.hunger >= 1.0:
                agent.alive = False
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "AGENT_DIED",
                    {"name": agent.name, "cause": "starvation", "age": agent.age},
                    subject_agent_id=agent.id,
                    x=agent.x,
                    y=agent.y,
                    civ_index=agent.civ_index,
                )

            if agent.thirst >= 1.0:
                agent.alive = False
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "AGENT_DIED",
                    {"name": agent.name, "cause": "thirst", "age": agent.age},
                    subject_agent_id=agent.id,
                    x=agent.x,
                    y=agent.y,
                    civ_index=agent.civ_index,
                )

            if agent.health <= 0:
                agent.alive = False
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "AGENT_DIED",
                    {"name": agent.name, "cause": "disease", "age": agent.age},
                    subject_agent_id=agent.id,
                    x=agent.x,
                    y=agent.y,
                    civ_index=agent.civ_index,
                )

            if agent.energy < 0.3:
                agent.energy = min(1.0, agent.energy + 0.05)

    ctx.agents.process_pending_births(ctx)

    for dead in ctx.agents.remove_dead():
        pass

    ctx.agents.update_settlement_centroids()

    if ctx.genesis_mode and ctx.state.tick % ctx.ticks_per_year == 0:
        tiles.wood_stock[:] = np_minimum_grow(tiles.wood_stock, tiles.biome)

    for agent in ctx.agents.all_alive():
        if not agent.has_knowledge(KNOWLEDGE_FIRE) and agent.curiosity > 0.7:
            if rng.random() < 0.001:
                agent.knowledge |= KNOWLEDGE_FIRE
                ctx.chronicle.record(
                    ctx.state.tick,
                    ctx.state.year,
                    "FIRST_FIRE",
                    {"name": agent.name},
                    subject_agent_id=agent.id,
                    x=agent.x,
                    y=agent.y,
                    civ_index=agent.civ_index,
                    interest_score=85.0,
                )


def np_minimum_grow(wood_stock, biomes):
    import numpy as np
    from civilisation.world.tiles import Biome

    forest = biomes == Biome.FOREST
    result = wood_stock.copy()
    result[forest] = np.minimum(2.0, result[forest] + 0.01)
    return result
