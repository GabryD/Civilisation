from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from civilisation.chatbot.ollama_client import OllamaClient, OllamaConfig
from civilisation.chatbot.prompts import build_system_prompt
from civilisation.chatbot.validator import (
    ScenarioValidationError,
    parse_json_response,
    validate_scenario,
    validate_scenario_strict,
)
from civilisation.scenario.loader import parse_scenario
from civilisation.scenario.models import ScenarioConfig


class ConversationState(Enum):
    CHATTING = "chatting"
    READY = "ready"
    ERROR = "error"


@dataclass
class ConversationResult:
    state: ConversationState
    assistant_message: str
    scenario: ScenarioConfig | None = None
    scenario_json: dict[str, Any] | None = None
    errors: list[str] = field(default_factory=list)


@dataclass
class Conversation:
    client: OllamaClient = field(default_factory=OllamaClient)
    messages: list[dict[str, str]] = field(default_factory=list)
    pending_scenario: dict[str, Any] | None = None
    max_retries: int = 3

    def __post_init__(self) -> None:
        if not self.messages:
            self.messages.append({"role": "system", "content": build_system_prompt()})

    def reset(self) -> None:
        self.messages = [{"role": "system", "content": build_system_prompt()}]
        self.pending_scenario = None

    def send_user_message(self, text: str) -> ConversationResult:
        self.messages.append({"role": "user", "content": text})
        response = self.client.chat(self.messages)
        return self._process_response(response)

    def _process_response(self, response: str) -> ConversationResult:
        json_candidate = _try_extract_json(response)
        if json_candidate is None:
            self.messages.append({"role": "assistant", "content": response})
            return ConversationResult(
                state=ConversationState.CHATTING,
                assistant_message=response,
            )

        errors = validate_scenario(json_candidate)
        if not errors:
            self.pending_scenario = json_candidate
            self.messages.append({"role": "assistant", "content": response})
            config = parse_scenario(json_candidate)
            msg = f"Scenario '{config.name}' is ready. Review the JSON and click Confirm & Run."
            return ConversationResult(
                state=ConversationState.READY,
                assistant_message=msg,
                scenario=config,
                scenario_json=json_candidate,
            )

        corrected = self._retry_with_errors(json_candidate, errors)
        if corrected is not None:
            return corrected

        self.messages.append({"role": "assistant", "content": response})
        return ConversationResult(
            state=ConversationState.ERROR,
            assistant_message=f"Generated scenario has errors:\n" + "\n".join(errors),
            scenario_json=json_candidate,
            errors=errors,
        )

    def _retry_with_errors(
        self,
        original: dict[str, Any],
        errors: list[str],
    ) -> ConversationResult | None:
        fix_prompt = (
            "The scenario JSON you produced has validation errors. "
            f"Errors: {'; '.join(errors)}\n"
            f"Original JSON:\n{json.dumps(original, indent=2)}\n"
            "Return corrected JSON only."
        )
        for _ in range(self.max_retries):
            self.messages.append({"role": "user", "content": fix_prompt})
            response = self.client.chat(self.messages, json_mode=True)
            try:
                data = parse_json_response(response)
                validate_scenario_strict(data)
                self.pending_scenario = data
                self.messages.append({"role": "assistant", "content": response})
                config = parse_scenario(data)
                return ConversationResult(
                    state=ConversationState.READY,
                    assistant_message=f"Scenario '{config.name}' corrected and ready.",
                    scenario=config,
                    scenario_json=data,
                )
            except (ScenarioValidationError, json.JSONDecodeError) as e:
                if isinstance(e, ScenarioValidationError):
                    fix_prompt = f"Still invalid: {'; '.join(e.errors)}. Return corrected JSON only."
                else:
                    fix_prompt = "Invalid JSON syntax. Return valid JSON only."
        return None

    def load_scenario_directly(self, data: dict[str, Any]) -> ConversationResult:
        errors = validate_scenario(data)
        if errors:
            return ConversationResult(
                state=ConversationState.ERROR,
                assistant_message="Invalid scenario",
                errors=errors,
            )
        self.pending_scenario = data
        config = parse_scenario(data)
        return ConversationResult(
            state=ConversationState.READY,
            assistant_message=f"Loaded '{config.name}'",
            scenario=config,
            scenario_json=data,
        )


def _try_extract_json(text: str) -> dict | None:
    text = text.strip()
    try:
        return parse_json_response(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            return None
    return None
