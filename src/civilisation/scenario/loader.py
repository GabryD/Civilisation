from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from civilisation.config import SCHEMA_PATH
from civilisation.scenario.models import (
    CivilizationConfig,
    ScenarioConfig,
    TimeConfig,
    VideoConfig,
    WorldConfig,
)


def load_scenario(path: str | Path) -> ScenarioConfig:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return parse_scenario(data)


def parse_scenario(data: dict[str, Any]) -> ScenarioConfig:
    world = WorldConfig(
        seed=data["world"]["seed"],
        width=data["world"]["width"],
        height=data["world"]["height"],
    )
    time = TimeConfig(
        tick_unit=data["time"]["tick_unit"],
        duration_years=data["time"]["duration_years"],
    )
    civs = [
        CivilizationConfig(
            name=c["name"],
            population=c["population"],
            intelligence=c["intelligence"],
            era=c["era"],
            modifiers=c.get("modifiers", {}),
            start_x=c.get("start_x"),
            start_y=c.get("start_y"),
        )
        for c in data["civilizations"]
    ]
    video_raw = data.get("video", {})
    video = VideoConfig(
        camera_mode=video_raw.get("camera_mode", "auto"),
        keyframes=video_raw.get("keyframes", []),
        overlay_style=video_raw.get("overlay_style", "youtube"),
        output_path=video_raw.get("output_path", "output/videos/run.mp4"),
        width=video_raw.get("width", 1280),
        height=video_raw.get("height", 720),
        fps=video_raw.get("fps", 30),
    )
    return ScenarioConfig(
        name=data["name"],
        world=world,
        time=time,
        civilizations=civs,
        mode=data.get("mode", "auto"),
        global_modifiers=data.get("global_modifiers", {}),
        scripted_events=data.get("scripted_events", []),
        victory_conditions=data.get("victory_conditions", []),
        video=video,
        raw=data,
    )


def scenario_to_dict(config: ScenarioConfig) -> dict[str, Any]:
    if config.raw:
        return config.raw
    return {
        "name": config.name,
        "world": {
            "seed": config.world.seed,
            "width": config.world.width,
            "height": config.world.height,
        },
        "time": {
            "tick_unit": config.time.tick_unit,
            "duration_years": config.time.duration_years,
        },
        "civilizations": [
            {
                "name": c.name,
                "population": c.population,
                "intelligence": c.intelligence,
                "era": c.era,
                "modifiers": c.modifiers,
                **({"start_x": c.start_x} if c.start_x is not None else {}),
                **({"start_y": c.start_y} if c.start_y is not None else {}),
            }
            for c in config.civilizations
        ],
        "global_modifiers": config.global_modifiers,
        "scripted_events": config.scripted_events,
        "victory_conditions": config.victory_conditions,
        "video": {
            "camera_mode": config.video.camera_mode,
            "keyframes": config.video.keyframes,
            "overlay_style": config.video.overlay_style,
            "output_path": config.video.output_path,
            "width": config.video.width,
            "height": config.video.height,
            "fps": config.video.fps,
        },
    }


def save_scenario(config: ScenarioConfig, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(scenario_to_dict(config), indent=2),
        encoding="utf-8",
    )


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
