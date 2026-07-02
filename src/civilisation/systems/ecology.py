from __future__ import annotations

from civilisation.ecology.wildlife import WildlifeState, WildlifeType
from civilisation.engine.context import SimContext


def tick_ecology(ctx: SimContext) -> None:
    eco = ctx.ecology
    tiles = ctx.world.tiles
    rng = ctx.subsystem_rng(10)
    w, h = ctx.world.width, ctx.world.height

    if not eco.wildlife and ctx.state.tick == 1:
        eco.spawn_wildlife(min(200, w * h // 50000), w, h, ctx.world.seed)

    for key in list(eco.tile_prey.keys()):
        eco.tile_prey[key] = min(2.0, eco.tile_prey.get(key, 1.0) + 0.01)

    for animal in eco.wildlife:
        if not animal.alive:
            continue
        ty, tx = tiles.sample(animal.x, animal.y)
        eco.tile_prey.setdefault((tx, ty), 1.0)

        animal.hunger = min(1.0, animal.hunger + 0.01)
        speed = 1.5

        humans_nearby = any(
            (a.x - animal.x) ** 2 + (a.y - animal.y) ** 2 < 100
            for a in ctx.agents.all_alive()
        )

        if humans_nearby and animal.wildlife_type != WildlifeType.CARNIVORE:
            animal.state = WildlifeState.FLEE
        elif animal.hunger > 0.7 and animal.wildlife_type in (WildlifeType.CARNIVORE, WildlifeType.OMNIVORE):
            animal.state = WildlifeState.HUNT
        elif animal.hunger > 0.5:
            animal.state = WildlifeState.WANDER
        else:
            animal.state = WildlifeState.WANDER

        if animal.state == WildlifeState.FLEE:
            animal.x += rng.uniform(-speed * 2, speed * 2)
            animal.y += rng.uniform(-speed * 2, speed * 2)
        elif animal.state == WildlifeState.HUNT:
            prey = eco.deplete_prey(tx, ty, 0.05)
            animal.hunger = max(0.0, animal.hunger - prey * 0.5)
            animal.x += rng.uniform(-speed, speed)
            animal.y += rng.uniform(-speed, speed)
        else:
            animal.x += rng.uniform(-speed, speed)
            animal.y += rng.uniform(-speed, speed)

        animal.x = max(0, min(w - 1, animal.x))
        animal.y = max(0, min(h - 1, animal.y))

        if animal.hunger >= 1.0:
            animal.alive = False

    if ctx.state.tick % (ctx.ticks_per_year * 50) == 0:
        low_prey = [k for k, v in eco.tile_prey.items() if v < 0.2]
        if len(low_prey) > 10:
            ctx.chronicle.record(
                ctx.state.tick,
                ctx.state.year,
                "WILDLIFE",
                {"description": "Overhunting has depleted game in several regions"},
                interest_score=45.0,
            )

    for agent in ctx.agents.all_alive():
        key = (int(agent.x), int(agent.y))
        eco.domestication_progress[key] = eco.domestication_progress.get(key, 0.0)
        for animal in eco.wildlife:
            if not animal.alive or animal.domesticated:
                continue
            dist = (agent.x - animal.x) ** 2 + (agent.y - animal.y) ** 2
            if dist < 25 and animal.wildlife_type == WildlifeType.HERBIVORE:
                eco.domestication_progress[key] += 0.01
                if eco.domestication_progress[key] > 5.0:
                    animal.domesticated = True
                    animal.owner_civ = agent.civ_index
