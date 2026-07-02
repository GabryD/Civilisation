import json

import pytest

from civilisation.chatbot.validator import (
    ScenarioValidationError,
    parse_json_response,
    validate_scenario,
    validate_scenario_strict,
)
from civilisation.config import PROJECT_ROOT


def test_parse_json_with_fences():
    raw = '```json\n{"name": "Test", "world": {"seed": 1, "width": 512, "height": 512}, "time": {"tick_unit": "year", "duration_years": 10}, "civilizations": [{"name": "A", "population": 2, "intelligence": 5, "era": "stone_age"}]}\n```'
    data = parse_json_response(raw)
    assert data["name"] == "Test"


def test_semantic_start_position_bounds():
    data = {
        "name": "Bounds",
        "world": {"seed": 1, "width": 512, "height": 512},
        "time": {"tick_unit": "year", "duration_years": 10},
        "civilizations": [
            {
                "name": "A",
                "population": 2,
                "intelligence": 5,
                "era": "stone_age",
                "start_x": 9999,
            }
        ],
    }
    errors = validate_scenario(data)
    assert any("start_x" in e for e in errors)


def test_scripted_event_year_bounds():
    data = json.loads(
        (PROJECT_ROOT / "scenarios" / "examples" / "adam_and_eve.json").read_text()
    )
    data["scripted_events"] = [{"year": 5000, "type": "plague"}]
    errors = validate_scenario(data)
    assert any("scripted_events" in e for e in errors)


def test_valid_example_passes_strict():
    data = json.loads(
        (PROJECT_ROOT / "scenarios" / "examples" / "adam_and_eve.json").read_text()
    )
    validate_scenario_strict(data)
