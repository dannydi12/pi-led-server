# CLAUDE.md

Guidance for Claude Code (claude.ai/code) when working in this repository.

## What this is

A Raspberry Pi drives a WS281x LED strip and serves a web remote to control it.

- **server/**: one Python 3.13 process (FastAPI) that owns the strip. A render thread draws
  effects at 50 frames a second; the API changes what's showing, saves it, and runs schedules.
- **web/**: the remote, React + TypeScript + Vite + Tailwind. Built to static files the server
  serves at `/`. Talks to the server through a client generated from its OpenAPI document.
- **deploy/**: the systemd unit and the scripts that install and update the Pi.

## How it works

- An **effect** (`server/src/pi_led/effects/`) is a class with a pydantic `Params` model and
  `render(t) -> frame`. See `.claude/rules/effects.md`.
- A **scene** is an effect id plus its settings. A **preset** is a named scene shown as a button.
  Every light show from the original project is a preset under its old name.
- **Paint** is either one colour or a palette, so one motion (scanner, chase, twinkle) covers
  both single-colour and colourful versions.
- The **engine** (`engine.py`) crossfades between scenes and fades the power; the **output
  stage** (`output.py`) applies brightness, gamma and the power-supply limit to every frame.
- **Lights** (`lights.py`) is the only thing that changes what's showing, and it saves every
  change to `state.json`, so a restart resumes where it left off.
- The **audio effects** react to sound levels that a browser streams over a WebSocket from its
  own microphone, so any phone with the remote open can be the listener.

## Commands

```bash
# Server (from server/)
uv sync                                 # install dependencies
uv run ruff format && uv run ruff check # format and lint
uv run pyright                          # strict type check: must be 0 errors, 0 warnings
uv run pytest                           # tests
set -a; . ./.env; set +a; uv run pi-led # run with the simulator (copy .env.example to .env first)

# Web remote (from web/)
npm install
npm run dev        # Vite on :5173, proxying /api to the server on :8000
npm run api        # regenerate src/api/schema.ts from the running server's OpenAPI document
npm run check      # tsc --strict and eslint
npm run build      # build to web/dist

# Pi (from the repo root)
PI_SSH_TARGET=pi@raspberrypi.local deploy/deploy.sh  # build, copy to the Pi and restart the service
```

## Rules

Read `.claude/rules/` before changing code: simplicity, type safety, layering, configuration,
effects, testing, comments, naming, writing and frontend style. The short version: the simplest
code that works, strict types with no suppressions or casts, no compatibility shims, and no
secrets in output.
