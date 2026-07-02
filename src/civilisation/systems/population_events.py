from __future__ import annotations

from civilisation.engine.context import SimContext
from civilisation.engine.events import EventType, SimEvent


def tick_population_events(ctx: SimContext) -> None:
    for i, civ in enumerate(ctx.agents.civs):
        pop = civ.total_population
        last = ctx.last_pop[i] if i < len(ctx.last_pop) else pop
        if pop > last * 1.1 and pop - last >= 2:
            ctx.events.emit(
                SimEvent(
                    tick=ctx.state.tick,
                    year=ctx.state.year,
                    event_type=EventType.POPULATION_GROWTH,
                    message=f"{civ.config.name} grows to {pop}",
                    x=civ.settlement_x,
                    y=civ.settlement_y,
                    civ_index=i,
                )
            )
        if pop < last * 0.7 and last - pop >= 2:
            ctx.events.emit(
                SimEvent(
                    tick=ctx.state.tick,
                    year=ctx.state.year,
                    event_type=EventType.FAMINE,
                    message=f"{civ.config.name} faces hardship ({pop} remaining)",
                    x=civ.settlement_x,
                    y=civ.settlement_y,
                    civ_index=i,
                )
            )
        if i < len(ctx.last_pop):
            ctx.last_pop[i] = pop
        else:
            ctx.last_pop.append(pop)
