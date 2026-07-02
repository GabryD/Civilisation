from __future__ import annotations

import json
from pathlib import Path

import pytest

from civilisation.chatbot.validator import validate_scenario, validate_scenario_strict
from civilisation.config import PROJECT_ROOT
from civilisation.scenario.loader import load_scenario, load_schema, parse_scenario


EXAMPLES_DIR = PROJECT_ROOT / "scenarios" / "examples"


@pytest.fixture
def schema():
    return load_schema()


def test_schema_is_valid_json_schema(schema):
    assert schema["title"] == "CivilisationScenario"
    assert "civilizations" in schema["properties"]


@pytest.mark.parametrize("name", ["adam_and_eve.json", "ww2_germany.json", "ten_civs_comparison.json"])
def test_example_scenarios_validate(name):
    path = EXAMPLES_DIR / name
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_scenario(data)
    assert errors == [], errors


def test_load_scenario_roundtrip():
    path = EXAMPLES_DIR / "adam_and_eve.json"
    config = load_scenario(path)
    assert config.name == "Adam and Eve"
    assert config.world.seed == 1001
    assert len(config.civilizations) == 1
    assert config.time.duration_years == 1000


def test_invalid_scenario_rejected(schema):
    bad = {"name": "Bad", "world": {"seed": 1, "width": 100, "height": 100}}
    errors = validate_scenario(bad)
    assert len(errors) > 0

    with pytest.raises(Exception):
        validate_scenario_strict(bad)


def test_parse_scenario():
    data = json.loads((EXAMPLES_DIR / "ww2_germany.json").read_text(encoding="utf-8"))
    config = parse_scenario(data)
    assert len(config.civilizations) == 2
    assert config.civilizations[0].era == "ww2"
