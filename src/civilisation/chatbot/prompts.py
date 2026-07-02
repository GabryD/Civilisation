from __future__ import annotations

import json
from pathlib import Path

from civilisation.config import SCHEMA_PATH
from civilisation.scenario.presets import ERA_PRESETS


def _load_examples() -> str:
    examples_dir = SCHEMA_PATH.parent / "examples"
    parts = []
    for path in sorted(examples_dir.glob("*.json")):
        parts.append(f"### {path.stem}\n```json\n{path.read_text(encoding='utf-8')}\n```")
    return "\n\n".join(parts)


def build_system_prompt() -> str:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    era_table = "\n".join(
        f"- {era}: intelligence ~{info['intelligence']}, tech_level {info['tech_level']}"
        for era, info in ERA_PRESETS.items()
    )
    return f"""You are a scenario designer for the Civilisation AI Simulator.
Your job is to help users describe simulation scenarios and produce valid JSON scenario files.

## Rules
1. When the user has given enough detail, output ONLY a valid JSON object matching the schema.
2. If critical details are missing (duration, number of civs, era, victory condition), ask 1-2 short clarifying questions in plain text. Do NOT output JSON yet.
3. When outputting JSON, return raw JSON only — no markdown fences, no commentary.
4. Use sensible defaults: tick_unit "year" for long runs, "month" for wars, width/height 2000.
5. Map natural language eras to schema values: stone age, tribal, ancient, medieval, industrial, ww2, modern.
6. Modifiers are multipliers: industrial_output 2.0 = double production, food_bonus 1.5 = 50% more food.
7. Include a video section with camera_mode, overlay_style, and output_path.

## Era presets
{era_table}

## JSON Schema
```json
{schema}
```

## Example scenarios
{_load_examples()}

## Modifier vocabulary
- industrial_output, food_bonus, military_bonus, tech_bonus, trade_bonus, climate_resist, bronze_start

When asking questions, be concise. When producing JSON, be complete and valid."""
