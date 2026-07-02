from __future__ import annotations

from civilisation.engine.context import SimContext


def tick_world_director(ctx: SimContext) -> None:
    director = ctx.world_director
    year = int(ctx.state.year)
    if year - director.last_evaluation_year < director.evaluation_interval:
        return

    director.last_evaluation_year = year
    rng = ctx.subsystem_rng(100)
    total_pop = sum(c.total_population for c in ctx.agents.civs)

    events = [
        ("flood", 0.15, lambda: ctx.climate.drought_years > 2),
        ("drought", 0.12, lambda: ctx.climate.rainfall_modifier < 0),
        ("earthquake", 0.05, lambda: True),
        ("plague_seed", 0.1, lambda: total_pop > 30),
        ("locust_swarm", 0.08, lambda: ctx.climate.season == 1),
        ("migration_wave", 0.1, lambda: any(c.total_population < 5 for c in ctx.agents.civs)),
        ("golden_age", 0.06, lambda: all(a.happiness > 0.4 for a in ctx.agents.all_alive()[:10]) if ctx.agents.all_alive() else False),
        ("meteor", 0.005, lambda: True),
        ("supervolcano", 0.003, lambda: True),
    ]

    for name, base_prob, condition in events:
        if not condition():
            continue
        prob = base_prob / ctx.climate.climate_stability
        if total_pop > 100 and name == "plague_seed":
            prob *= 1.5
        if rng.random() < prob:
            wx = rng.uniform(0, ctx.world.width)
            wy = rng.uniform(0, ctx.world.height)
            descriptions = {
                "flood": "A great flood devastated lowlands",
                "drought": "A severe drought gripped the land",
                "earthquake": "The earth shook without warning",
                "plague_seed": "A new sickness appeared on the horizon",
                "locust_swarm": "Locusts darkened the sky",
                "migration_wave": "Families packed their belongings and migrated",
                "golden_age": "A golden age of prosperity began",
                "meteor": "A meteor struck the wilderness",
                "supervolcano": "A supervolcano erupted in the distance",
            }
            if name == "drought":
                ctx.climate.drought_years += 3
            elif name == "plague_seed":
                ctx.disease.ensure_default_strains()
            elif name == "golden_age":
                for a in ctx.agents.all_alive():
                    a.happiness = min(1.0, a.happiness + 0.2)

            ctx.chronicle.record(
                ctx.state.tick,
                ctx.state.year,
                "WORLD_EVENT",
                {"description": descriptions.get(name, name)},
                x=wx,
                y=wy,
                interest_score=85.0 if name in ("meteor", "supervolcano") else 70.0,
            )
