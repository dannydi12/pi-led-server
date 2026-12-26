from pathlib import Path

import pytest
from pydantic import ValidationError

from pi_led.settings import GpioPin, load_settings


def test_valid_environment_is_parsed_and_other_variables_are_ignored(
    environment: dict[str, str], tmp_path: Path
) -> None:
    settings = load_settings({**environment, "PATH": "/usr/bin", "HOME": "/home/pi"})

    assert settings.api_token.get_secret_value() == environment["PI_LED_API_TOKEN"]
    assert settings.port == 8000
    assert settings.driver == "simulator"
    assert settings.led_count == 150
    assert settings.gpio_pin is GpioPin.PWM
    assert settings.color_order == "GRB"
    assert settings.max_milliamps == 2000
    assert settings.state_dir == tmp_path
    assert settings.web_dir is None


def test_short_token_is_accepted_and_empty_token_is_rejected(environment: dict[str, str]) -> None:
    short = load_settings({**environment, "PI_LED_API_TOKEN": "short"})
    assert short.api_token.get_secret_value() == "short"

    with pytest.raises(ValidationError, match="api_token"):
        load_settings({**environment, "PI_LED_API_TOKEN": ""})


def test_unknown_variable_is_rejected(environment: dict[str, str]) -> None:
    with pytest.raises(ValidationError, match="led_cuont"):
        load_settings({**environment, "PI_LED_LED_CUONT": "150"})


@pytest.mark.parametrize(
    "missing",
    [
        "PI_LED_API_TOKEN",
        "PI_LED_HOST",
        "PI_LED_PORT",
        "PI_LED_DRIVER",
        "PI_LED_LED_COUNT",
        "PI_LED_GPIO_PIN",
        "PI_LED_COLOR_ORDER",
        "PI_LED_MAX_MILLIAMPS",
        "PI_LED_STATE_DIR",
    ],
)
def test_missing_variable_is_rejected_without_printing_the_token(
    environment: dict[str, str], missing: str
) -> None:
    token = environment["PI_LED_API_TOKEN"]
    del environment[missing]

    with pytest.raises(ValidationError) as error:
        load_settings(environment)

    assert missing.removeprefix("PI_LED_").lower() in str(error.value)
    assert token not in str(error.value)


@pytest.mark.parametrize("max_milliamps", ["100", "150"])
def test_supply_that_does_not_exceed_the_idle_draw_is_rejected(
    environment: dict[str, str], max_milliamps: str
) -> None:
    environment["PI_LED_MAX_MILLIAMPS"] = max_milliamps

    with pytest.raises(ValidationError, match="150 LEDs draw while dark"):
        load_settings(environment)


def test_supply_just_above_the_idle_draw_is_accepted(environment: dict[str, str]) -> None:
    environment["PI_LED_MAX_MILLIAMPS"] = "151"

    assert load_settings(environment).max_milliamps == 151
