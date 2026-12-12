import logging
import os

import uvicorn

from pi_led.app import create_app
from pi_led.settings import load_settings


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    settings = load_settings(os.environ)
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port)
