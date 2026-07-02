from __future__ import annotations

from civilisation.engine.context import SimContext


def tick_exploration(ctx: SimContext) -> None:
    tiles = ctx.world.tiles
    w, h = ctx.world.width, ctx.world.height

    for agent in ctx.agents.all_alive():
        ty, tx = tiles.sample(agent.x, agent.y)
        ctx.exploration.explore_tile(tx, ty)
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                nx, ny = tx + dx, ty + dy
                if 0 <= nx < w and 0 <= ny < h:
                    ctx.exploration.explore_tile(nx, ny)

    if ctx.state.tick % (ctx.ticks_per_year * 20) == 0 and len(ctx.economy.settlements) >= 2:
        settlements = ctx.economy.settlements
        for i, sa in enumerate(settlements):
            for sb in settlements[i + 1 :]:
                if sa.faction_id == sb.faction_id or sa.faction_id < 0:
                    route = ((sa.x, sa.y), (sb.x, sb.y))
                    if route not in ctx.exploration.routes:
                        ctx.exploration.routes.append(route)
