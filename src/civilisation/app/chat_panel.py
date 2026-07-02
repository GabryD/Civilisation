from __future__ import annotations

import json
import queue
import threading
from typing import Callable

import pygame
import pygame_gui
from pygame_gui.elements import UIButton, UITextBox, UITextEntryLine

from civilisation.chatbot.conversation import Conversation, ConversationResult, ConversationState
from civilisation.chatbot.ollama_client import OllamaClient
from civilisation.scenario.loader import scenario_to_dict, save_scenario
from civilisation.scenario.models import ScenarioConfig


class ChatPanel:
    CHAT_WIDTH = 380

    def __init__(
        self,
        manager: pygame_gui.UIManager,
        screen_height: int,
        on_scenario_ready: Callable[[ScenarioConfig], None],
    ):
        self.manager = manager
        self.on_scenario_ready = on_scenario_ready
        self.conversation = Conversation()
        self.pending_scenario: ScenarioConfig | None = None
        self.pending_json: dict | None = None
        self._response_queue: queue.Queue = queue.Queue()
        self._busy = False

        x = pygame.display.get_surface().get_width() - self.CHAT_WIDTH
        self._chat_log = UITextBox(
            html_text="<p>Describe a scenario to simulate.</p>",
            relative_rect=pygame.Rect(x + 8, 48, self.CHAT_WIDTH - 16, screen_height - 160),
            manager=manager,
        )
        self._input = UITextEntryLine(
            relative_rect=pygame.Rect(x + 8, screen_height - 100, self.CHAT_WIDTH - 16, 32),
            manager=manager,
        )
        self._send_btn = UIButton(
            relative_rect=pygame.Rect(x + 8, screen_height - 60, 90, 32),
            text="Send",
            manager=manager,
        )
        self._confirm_btn = UIButton(
            relative_rect=pygame.Rect(x + 108, screen_height - 60, 120, 32),
            text="Confirm & Run",
            manager=manager,
        )
        self._export_btn = UIButton(
            relative_rect=pygame.Rect(x + 238, screen_height - 60, 130, 32),
            text="Export JSON",
            manager=manager,
        )

    @property
    def chat_x(self) -> int:
        return pygame.display.get_surface().get_width() - self.CHAT_WIDTH

    def append_message(self, role: str, text: str) -> None:
        escaped = (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
        )
        self._chat_log.append_html_text(f"<p><b>{role}:</b> {escaped}</p>")

    def show_json_preview(self, data: dict) -> None:
        preview = json.dumps(data, indent=2)[:2000]
        escaped = preview.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self._chat_log.append_html_text(f"<p><b>JSON preview:</b></p><p><font size=-1>{escaped}</font></p>")

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self._send_btn:
                self._send_message()
                return True
            if event.ui_element == self._confirm_btn:
                self._confirm_scenario()
                return True
            if event.ui_element == self._export_btn:
                self._export_scenario()
                return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            if self._input.is_focused:
                self._send_message()
                return True
        return False

    def poll_responses(self) -> None:
        try:
            while True:
                result: ConversationResult = self._response_queue.get_nowait()
                self._busy = False
                self.append_message("Assistant", result.assistant_message)
                if result.scenario_json:
                    self.show_json_preview(result.scenario_json)
                if result.state == ConversationState.READY and result.scenario:
                    self.pending_scenario = result.scenario
                    self.pending_json = result.scenario_json
        except queue.Empty:
            pass

    def _send_message(self) -> None:
        text = self._input.get_text().strip()
        if not text or self._busy:
            return
        self._input.set_text("")
        self.append_message("You", text)
        self._busy = True

        if not OllamaClient().is_available():
            self._busy = False
            self.append_message(
                "System",
                "Ollama not available. Start Ollama and pull a model (e.g. ollama pull qwen2.5:7b). "
                "You can still load example scenarios via Confirm after pasting JSON in chat.",
            )
            return

        def worker():
            try:
                result = self.conversation.send_user_message(text)
                self._response_queue.put(result)
            except Exception as e:
                self._response_queue.put(
                    ConversationResult(
                        state=ConversationState.ERROR,
                        assistant_message=f"Error: {e}",
                    )
                )

        threading.Thread(target=worker, daemon=True).start()

    def _confirm_scenario(self) -> None:
        if self.pending_scenario:
            self.on_scenario_ready(self.pending_scenario)
            return
        self.append_message("System", "No scenario ready. Describe one in chat first.")

    def load_scenario(self, config: ScenarioConfig) -> None:
        self.pending_scenario = config
        self.pending_json = scenario_to_dict(config)

    def _export_scenario(self) -> None:
        if not self.pending_scenario:
            self.append_message("System", "Nothing to export.")
            return
        path = f"output/scenarios/{self.pending_scenario.name.replace(' ', '_').lower()}.json"
        save_scenario(self.pending_scenario, path)
        self.append_message("System", f"Saved to {path}")

    def set_dimensions(self, screen_width: int, screen_height: int) -> None:
        x = screen_width - self.CHAT_WIDTH
        self._chat_log.set_relative_position((x + 8, 48))
        self._chat_log.set_dimensions((self.CHAT_WIDTH - 16, screen_height - 160))
        self._input.set_relative_position((x + 8, screen_height - 100))
        self._send_btn.set_relative_position((x + 8, screen_height - 60))
        self._confirm_btn.set_relative_position((x + 108, screen_height - 60))
        self._export_btn.set_relative_position((x + 238, screen_height - 60))
