from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema

from civilisation.scenario.loader import load_schema
from civilisation.scenario.presets import VALID_ERAS, TICK_UNITS


class ScenarioValidationError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_scenario(data: dict[str, Any]) -> list[str]:
    """Return list of validation errors (empty if valid)."""
    errors: list[str] = []
    schema = load_schema()

    validator = jsonschema.Draft7Validator(schema)
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
        path = ".".join(str(p) for p in err.path) or "root"
        errors.append(f"{path}: {err.message}")

    errors.extend(_semantic_checks(data))
    return errors


def _semantic_checks(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    world = data.get("world", {})
    w, h = world.get("width", 0), world.get("height", 0)

    for i, civ in enumerate(data.get("civilizations", [])):
        sx, sy = civ.get("start_x"), civ.get("start_y")
        if sx is not None and (sx < 0 or sx >= w):
            errors.append(f"civilizations[{i}].start_x out of bounds")
        if sy is not None and (sy < 0 or sy >= h):
            errors.append(f"civilizations[{i}].start_y out of bounds")
        if civ.get("era") not in VALID_ERAS:
            errors.append(f"civilizations[{i}].era invalid")

    if data.get("time", {}).get("tick_unit") not in TICK_UNITS:
        errors.append("time.tick_unit invalid")

    duration = data.get("time", {}).get("duration_years", 0)
    for i, ev in enumerate(data.get("scripted_events", [])):
        if ev.get("year", 0) > duration:
            errors.append(f"scripted_events[{i}].year exceeds duration_years")

    return errors


def validate_scenario_strict(data: dict[str, Any]) -> None:
    errors = validate_scenario(data)
    if errors:
        raise ScenarioValidationError(errors)


def parse_json_response(text: str) -> dict[str, Any]:
    """Extract JSON from LLM response, handling markdown fences."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)
    return json.loads(text)
