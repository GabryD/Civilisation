from __future__ import annotations

from civilisation.engine.context import SimContext
from civilisation.systems.economy_state import BuildingType, SettlementTier


def tick_economy(ctx: SimContext) -> None:
    economy = ctx.economy
    rng = ctx.subsystem_rng(40)
    tiles = ctx.world.tiles

    clusters: dict[tuple[int, int], list] = {}
    for agent in ctx.agents.all_alive():
        key = (int(agent.x // 20), int(agent.y // 20))
        clusters.setdefault(key, []).append(agent)

    for (_cx, _cy), members in clusters.items():
        if len(members) < 5:
            continue
        cx = sum(a.x for a in members) / len(members)
        cy = sum(a.y for a in members) / len(members)
        existing = economy.settlement_at(cx, cy, radius=25)
        if existing:
            existing.population = len(members)
            existing.ticks_established += 1
            bcount = len(existing.building_ids)
            existing.tier = economy.tier_for_population(existing.population, bcount)
            for a in members:
                a.settlement_id = existing.id
        else:
            founder = members[0]
            name = f"{founder.name}'s Camp"
            settlement = economy.create_settlement(name, cx, cy, founder.id)
            for a in members:
                a.settlement_id = settlement.id
            ctx.chronicle.record(
                ctx.state.tick,
                ctx.state.year,
                "SETTLEMENT_FOUNDED",
                {
                    "founder": founder.name,
                    "settlement": name,
                    "pop": len(members),
                },
                subject_agent_id=founder.id,
                x=cx,
                y=cy,
                civ_index=founder.civ_index,
                interest_score=70.0,
            )

    for settlement in economy.settlements:
        members = [a for a in ctx.agents.all_alive() if a.settlement_id == settlement.id]
        settlement.population = len(members)
        food_gain = 0.0
        for a in members:
            ty, tx = tiles.sample(a.x, a.y)
            food_gain += float(tiles.food_yield[ty, tx]) * 0.01
        settlement.food_stores += food_gain
        settlement.food_stores = max(0, settlement.food_stores - settlement.population * 0.05)

        if settlement.food_stores < settlement.population * 0.5:
            for a in members:
                a.hunger = min(1.0, a.hunger + 0.02)

        for civ in ctx.agents.civs:
            civ.food_stores = sum(s.food_stores for s in economy.settlements)

        old_tier = settlement.tier
        bcount = len(settlement.building_ids)
        settlement.tier = economy.tier_for_population(settlement.population, bcount)
        if settlement.tier != old_tier and settlement.tier != SettlementTier.CAMP:
            ctx.chronicle.record(
                ctx.state.tick,
                ctx.state.year,
                "SETTLEMENT_GROWS",
                {
                    "settlement": settlement.name,
                    "tier": settlement.tier.value,
                },
                x=settlement.x,
                y=settlement.y,
                interest_score=55.0,
            )

    for agent in ctx.agents.all_alive():
        if agent.select_action().value == "build" and agent.settlement_id >= 0:
            settlement = economy.settlements[agent.settlement_id]
            if len(settlement.building_ids) < settlement.population // 3:
                ty, tx = tiles.sample(agent.x, agent.y)
                if tiles.ore_deposit[ty, tx] > 0 and rng.random() < 0.1:
                    btype = BuildingType.WORKSHOP
                elif settlement.food_stores < settlement.population:
                    btype = BuildingType.FARM
                else:
                    btype = BuildingType.HOUSE
                economy.add_building(settlement.id, btype, agent.x, agent.y)

    tiles.food_yield += tiles.fertility * 0.001
    ore_mask = tiles.ore_deposit > 0
    tiles.ore_deposit[ore_mask] = (tiles.ore_deposit[ore_mask] - 0.001).clip(0)

    if len(economy.settlements) >= 2 and ctx.state.tick % (ctx.ticks_per_year * 5) == 0:
        s1, s2 = economy.settlements[0], economy.settlements[1]
        trade_amt = min(s1.food_stores, s2.food_stores) * 0.1
        s1.food_stores -= trade_amt * 0.5
        s2.food_stores -= trade_amt * 0.5
        s1.wealth += trade_amt
        s2.wealth += trade_amt
        economy.market_prices["food"] = max(
            0.5, economy.market_prices["food"] + rng.uniform(-0.05, 0.05)
        )
