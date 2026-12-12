from collections.abc import Mapping
from enum import IntEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, DirectoryPath, Field, SecretStr, model_validator

from pi_led.output import IDLE_MILLIAMPS_PER_LED

type Driver = Literal["ws281x", "simulator"]
type ColorOrder = Literal["RGB", "RBG", "GRB", "GBR", "BRG", "BGR"]

ENV_PREFIX = "PI_LED_"


class GpioPin(IntEnum):
    """The BCM pins rpi_ws281x can drive a strip from, named for the hardware that generates the signal.

    The SPI pin, GPIO 10, is left out: it needs /dev/spidev0.0, which the systemd unit doesn't allow.
    """

    PWM_ALTERNATE = 12
    PWM = 18
    PCM = 21


class Settings(BaseModel):
    """Configuration from `PI_LED_*` environment variables, validated once at startup.

    An unknown `PI_LED_` variable is an error, so a misspelt name can't be silently ignored. Errors
    leave out the values they were given, so a startup failure never prints the API token.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    api_token: SecretStr = Field(min_length=24)
    """The API's shared secret: sent as `Authorization: Bearer <token>`, or exchanged for a session cookie."""

    host: str
    port: int = Field(gt=0, lt=65536)

    driver: Driver
    """`ws281x` drives a real strip; `simulator` only renders frames, for development without a Pi."""

    led_count: int = Field(gt=0, le=2000)

    gpio_pin: GpioPin
    """The BCM pin wired to the strip's data input (18 is physical pin 12)."""

    color_order: ColorOrder
    """The order the strip's chips expect colour bytes in. Most WS2812B strips are GRB."""

    max_milliamps: int
    """The power supply's rating. The output is dimmed so the strip's estimated draw never exceeds it."""

    state_dir: DirectoryPath
    """Where the current scene, brightness and schedules are saved so they survive a restart."""

    web_dir: DirectoryPath | None = None
    """The built web remote to serve at `/`. Unset during development, when Vite serves it instead."""

    @model_validator(mode="after")
    def _require_supply_above_idle_draw(self) -> Self:
        idle_milliamps = self.led_count * IDLE_MILLIAMPS_PER_LED
        if self.max_milliamps <= idle_milliamps:
            raise ValueError(
                f"PI_LED_MAX_MILLIAMPS must be more than the {idle_milliamps:g} mA that "
                f"{self.led_count} LEDs draw while dark, or the strip can't light at all"
            )
        return self


def load_settings(environ: Mapping[str, str]) -> Settings:
    return Settings.model_validate_strings(
        {
            name.removeprefix(ENV_PREFIX).lower(): value
            for name, value in environ.items()
            if name.startswith(ENV_PREFIX)
        }
    )
