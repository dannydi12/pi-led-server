from pathlib import Path

import pytest


@pytest.fixture
def environment(tmp_path: Path) -> dict[str, str]:
    """A complete, valid set of `PI_LED_*` variables for a 150-LED simulated strip saving to `tmp_path`."""
    return {
        "PI_LED_API_TOKEN": "a-test-token-long-enough-to-pass",
        "PI_LED_HOST": "127.0.0.1",
        "PI_LED_PORT": "8000",
        "PI_LED_DRIVER": "simulator",
        "PI_LED_LED_COUNT": "150",
        "PI_LED_GPIO_PIN": "18",
        "PI_LED_COLOR_ORDER": "GRB",
        "PI_LED_MAX_MILLIAMPS": "2000",
        "PI_LED_STATE_DIR": str(tmp_path),
    }
