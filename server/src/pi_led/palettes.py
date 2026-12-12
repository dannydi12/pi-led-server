"""Named colour gradients that effects paint with.

A palette is a loop of colour stops: sampling past 1 wraps back to the start, so a palette can
scroll along the strip forever. Stops are blended in OKLab when the lookup table is built, so
sampling at runtime is a table lookup.
"""

from dataclasses import dataclass
from functools import cached_property
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from pi_led.color import Frame, mix, parse_hex

type PaletteId = Literal[
    "rainbow",
    "sunset",
    "ocean",
    "forest",
    "lava",
    "aurora",
    "fire",
    "ice",
    "pastel",
    "vaporwave",
    "candy_cane",
    "police",
]

_TABLE_SIZE = 256


@dataclass(frozen=True)
class Palette:
    name: str
    stops: tuple[str, ...]
    """Colours spaced evenly around the loop, as `#rrggbb`."""

    @cached_property
    def table(self) -> Frame:
        """`_TABLE_SIZE` colours blended evenly round the loop of stops."""
        colors = [parse_hex(stop) for stop in self.stops]
        positions = np.linspace(0, len(colors), _TABLE_SIZE, endpoint=False)
        segments = positions.astype(np.int32)
        starts = np.array([colors[segment] for segment in segments])
        ends = np.array([colors[(segment + 1) % len(colors)] for segment in segments])
        return mix(starts, ends, positions - segments)

    def sample(self, positions: NDArray[np.float64]) -> Frame:
        """The palette's colour at each position, where 0 to 1 is one trip round the loop."""
        indexes = (np.mod(positions, 1) * _TABLE_SIZE).astype(np.int32) % _TABLE_SIZE
        return self.table[indexes]


PALETTES: dict[PaletteId, Palette] = {
    "rainbow": Palette("Rainbow", ("#ff0000", "#ffff00", "#00ff00", "#00ffff", "#0000ff", "#ff00ff")),
    "sunset": Palette("Sunset", ("#ff4e00", "#ff2a68", "#8f1d8a", "#2b1b67", "#ff8a00")),
    "ocean": Palette("Ocean", ("#001a4d", "#0050a0", "#00a6c8", "#5ce1e6", "#0050a0")),
    "forest": Palette("Forest", ("#0b3d0b", "#2e7d32", "#9ccc65", "#5d4037", "#1b5e20")),
    "lava": Palette("Lava", ("#1a0000", "#8b0000", "#ff3300", "#ffaa00", "#8b0000")),
    "aurora": Palette("Aurora", ("#00ff87", "#00c2a8", "#3a5bff", "#9b30ff", "#00ff87")),
    "fire": Palette("Fire", ("#000000", "#8b0000", "#ff4500", "#ffa500", "#fff3b0")),
    "ice": Palette("Ice", ("#e0f7ff", "#7fd3ff", "#1e90ff", "#0a2a66", "#7fd3ff")),
    "pastel": Palette("Pastel", ("#ffb3ba", "#ffdfba", "#ffffba", "#baffc9", "#bae1ff", "#e0bbff")),
    "vaporwave": Palette("Vaporwave", ("#ff71ce", "#01cdfe", "#05ffa1", "#b967ff", "#fffb96")),
    "candy_cane": Palette("Candy cane", ("#ff0000", "#ff0000", "#ffffff", "#ffffff")),
    "police": Palette("Police", ("#ff0000", "#0000ff")),
}
