"""The hardware the engine draws to."""

from typing import Protocol

import numpy as np

from pi_led.output import Pixels
from pi_led.settings import ColorOrder, GpioPin, Settings


class Strip(Protocol):
    def show(self, pixels: Pixels) -> None: ...


class SimulatedStrip:
    """Draws nowhere. The web remote's live preview shows what a real strip would."""

    def show(self, pixels: Pixels) -> None:
        pass


class Ws281xStrip:
    """A WS281x strip driven by the Pi's PWM, PCM or SPI hardware. Needs root for /dev/mem."""

    frequency_hz = 800_000
    dma_channel = 10

    def __init__(self, led_count: int, gpio_pin: GpioPin, color_order: ColorOrder) -> None:
        # Imported here because rpi_ws281x only installs on a Pi; the simulator runs anywhere.
        from rpi_ws281x import PixelStrip, ws

        strip_types: dict[ColorOrder, int] = {
            "RGB": ws.WS2811_STRIP_RGB,
            "RBG": ws.WS2811_STRIP_RBG,
            "GRB": ws.WS2811_STRIP_GRB,
            "GBR": ws.WS2811_STRIP_GBR,
            "BRG": ws.WS2811_STRIP_BRG,
            "BGR": ws.WS2811_STRIP_BGR,
        }
        # GPIO 13, 19, 41 and 45 are PWM channel 1; every pin this project allows is on channel 0.
        self._strip = PixelStrip(
            led_count,
            gpio_pin,
            freq_hz=self.frequency_hz,
            dma=self.dma_channel,
            channel=0,
            strip_type=strip_types[color_order],
        )
        self._strip.begin()

    def show(self, pixels: Pixels) -> None:
        channels = pixels.astype(np.uint32)
        packed = (channels[:, 0] << 16) | (channels[:, 1] << 8) | channels[:, 2]
        for index, color in enumerate(packed.tolist()):
            self._strip.setPixelColor(index, color)
        self._strip.show()


def open_strip(settings: Settings) -> Strip:
    match settings.driver:
        case "ws281x":
            return Ws281xStrip(settings.led_count, settings.gpio_pin, settings.color_order)
        case "simulator":
            return SimulatedStrip()
