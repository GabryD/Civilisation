from __future__ import annotations

from civilisation.engine.context import SimContext


def tick_climate(ctx: SimContext) -> None:
    climate = ctx.climate
    climate.climate_stability = ctx.climate_stability
    climate.season_tick += 1
    if climate.season_tick >= max(1, ctx.ticks_per_year // 4):
        climate.season_tick = 0
        climate.season = (climate.season + 1) % 4

    season_mods = {
        0: (0.05, 0.1),
        1: (0.15, -0.05),
        2: (0.0, 0.05),
        3: (-0.15, 0.0),
    }
    temp, rain = season_mods[climate.season]
    climate.temperature_modifier = temp + climate.long_term_drift
    climate.rainfall_modifier = rain

    if ctx.state.tick % (ctx.ticks_per_year * 100) == 0:
        rng = ctx.subsystem_rng(1)
        climate.long_term_drift += rng.uniform(-0.02, 0.02)
        climate.long_term_drift = max(-0.3, min(0.3, climate.long_term_drift))

    rng = ctx.subsystem_rng(2)
    if rng.random() < 0.002 / climate.climate_stability:
        weather_type = rng.choice(["rain", "storm", "heatwave", "snow", "wildfire", "flood"])
        wx = rng.uniform(0, ctx.world.width)
        wy = rng.uniform(0, ctx.world.height)
        ctx.climate.active_weather.append({
            "type": weather_type,
            "x": wx,
            "y": wy,
            "duration": rng.randint(3, 20),
        })
        if weather_type in ("flood", "storm", "wildfire"):
            ctx.chronicle.record(
                ctx.state.tick,
                ctx.state.year,
                "WORLD_EVENT",
                {"description": f"A {weather_type} struck the land near ({wx:.0f}, {wy:.0f})"},
                x=wx,
                y=wy,
                interest_score=70.0,
            )

    still_active = []
    for w in ctx.climate.active_weather:
        w["duration"] -= 1
        if w["duration"] > 0:
            still_active.append(w)
        else:
            wx, wy = int(w["x"]), int(w["y"])
            ty, tx = ctx.world.tiles.sample(wx, wy)
            if w["type"] == "flood":
                ctx.world.tiles.food_yield[ty, tx] *= 0.8
            elif w["type"] == "wildfire":
                ctx.world.tiles.wood_stock[ty, tx] *= 0.5
    ctx.climate.active_weather = still_active

    if climate.rainfall_modifier < -0.1 and ctx.state.tick % ctx.ticks_per_year == 0:
        climate.drought_years += 1
    elif climate.rainfall_modifier > 0:
        climate.drought_years = max(0, climate.drought_years - 1)
