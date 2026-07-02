from __future__ import annotations

"""Fixed-timestep simulation clock decoupled from display frame rate."""


class SimulationClock:
    """Accumulates real elapsed time and emits discrete simulation ticks."""

    def __init__(self, ticks_per_second: float = 240.0):
        self.ticks_per_second = ticks_per_second
        self.speed_multiplier = 1.0
        self._accumulator = 0.0
        self._tick_interval = 1.0 / ticks_per_second

    def set_speed(self, multiplier: float) -> None:
        self.speed_multiplier = max(0.0, multiplier)

    def advance(self, dt: float) -> int:
        """Return how many simulation ticks to run this frame."""
        if self.speed_multiplier <= 0:
            return 0
        self._accumulator += dt * self.speed_multiplier
        ticks = int(self._accumulator / self._tick_interval)
        if ticks > 0:
            self._accumulator -= ticks * self._tick_interval
        return ticks

    def reset(self) -> None:
        self._accumulator = 0.0
