from __future__ import annotations

from civilisation.engine.context import SimContext
from civilisation.engine.events import EventType, SimEvent


def tick_scripted_events(ctx: SimContext) -> None:
    year = int(ctx.state.year)
    for i, ev in enumerate(ctx.scenario.scripted_events):
        if i in ctx.scripted_fired:
            continue
        if ev.get("year", -1) <= year:
            ctx.scripted_fired.add(i)
            msg = ev.get("description", ev.get("type", "Event"))
            civ0 = ctx.agents.civs[0] if ctx.agents.civs else None
            sx = civ0.settlement_x if civ0 else 0
            sy = civ0.settlement_y if civ0 else 0
            ctx.events.emit(
                SimEvent(
                    tick=ctx.state.tick,
                    year=ctx.state.year,
                    event_type=EventType.SCRIPTED,
                    message=f"Year {year} — {msg}",
                    x=sx,
                    y=sy,
                )
            )
            if ev.get("type") == "war_declare":
                ctx.events.emit(
                    SimEvent(
                        tick=ctx.state.tick,
                        year=ctx.state.year,
                        event_type=EventType.WAR_STARTED,
                        message=f"Year {year} — War declared!",
                        x=sx,
                        y=sy,
                        interest_score=95.0,
                    )
                )
