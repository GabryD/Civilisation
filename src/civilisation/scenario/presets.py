"""Era presets mapping intelligence and default tech unlocks."""

ERA_PRESETS: dict[str, dict] = {
    "stone_age": {"intelligence": 10, "tech_level": 0},
    "tribal": {"intelligence": 25, "tech_level": 1},
    "ancient": {"intelligence": 50, "tech_level": 2},
    "medieval": {"intelligence": 60, "tech_level": 3},
    "industrial": {"intelligence": 75, "tech_level": 4},
    "ww2": {"intelligence": 85, "tech_level": 5},
    "modern": {"intelligence": 95, "tech_level": 6},
}

VALID_ERAS = frozenset(ERA_PRESETS.keys())

TICK_UNITS = frozenset({"day", "month", "year"})

OVERLAY_STYLES = frozenset({"minimal", "youtube", "documentary"})

CAMERA_MODES = frozenset({"auto", "scripted", "static"})


def era_defaults(era: str) -> dict:
    return ERA_PRESETS.get(era, ERA_PRESETS["stone_age"]).copy()
