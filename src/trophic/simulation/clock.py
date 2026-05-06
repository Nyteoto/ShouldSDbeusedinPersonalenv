from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Clock:
    """Discrete logical clock. `tick` is the simulation's only time unit; the
    UI decides how many real-time milliseconds map to one tick."""

    tick: int = 0

    def advance(self, n: int = 1) -> int:
        self.tick += n
        return self.tick

    def reset(self) -> None:
        self.tick = 0
