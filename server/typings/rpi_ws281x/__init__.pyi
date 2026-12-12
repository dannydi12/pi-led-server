# Type stubs for the parts of rpi_ws281x 5.x this project uses. The package ships without types.
from rpi_ws281x import ws as ws

class PixelStrip:
    def __init__(
        self,
        num: int,
        pin: int,
        freq_hz: int = 800000,
        dma: int = 10,
        invert: bool = False,
        brightness: int = 255,
        channel: int = 0,
        strip_type: int | None = None,
        gamma: list[int] | None = None,
    ) -> None: ...
    def begin(self) -> None: ...
    def show(self) -> None: ...
    def setPixelColor(self, n: int, color: int) -> None: ...
    def numPixels(self) -> int: ...
