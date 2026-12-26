# Pi LED Server

A Raspberry Pi drives a WS2812B LED strip and serves a web remote for it. Open the remote on your
phone, tap a light show, and change its colours, speed and brightness while you watch a live
preview. The strip can also react to music through your phone's microphone, start a scene by
itself at a set time (a sunrise at 7:00 on weekdays, say), and take commands from scripts and
home automation over a small HTTP API.

The strip comes back to whatever it was showing after a restart or a power cut.

## What you need

- A Raspberry Pi 2 or newer, running Raspberry Pi OS. The commands below assume Trixie.
- A WS2812B strip. Everything here is set up for 150 LEDs, but any length works.
- A separate 5 V power supply for the strip. Each LED draws up to 60 mA at full white, so 150
  LEDs can draw 9 A. The server dims the strip to stay within whatever rating you give it (see
  [Install](#install)), so a smaller supply is safe as long as you tell the server its rating.
- A few jumper wires. A 330 ohm resistor and a 3.3 V to 5 V level shifter (such as a 74AHCT125)
  are optional but help.

## Wiring

The strip has three wires: 5 V, ground (GND) and data in (DIN). Pin numbers below are the
physical pin numbers on the Pi's 40-pin header.

| Strip | Connect to                                                         |
| ----- | ------------------------------------------------------------------ |
| 5 V   | The power supply's +5 V. **Never** the Pi's 5 V pins.              |
| GND   | The power supply's ground **and** the Pi's pin 6 (GND).            |
| DIN   | The Pi's pin 12, which is GPIO 18.                                 |

- The Pi and the strip must share a ground, or the data signal has nothing to be measured against
  and the colours come out garbled.
- Power the Pi from its own USB supply. A strip at full brightness pulls far more current than
  the Pi can pass through.
- A 330 ohm resistor in the data wire, close to the strip, protects the first LED from spikes.
- The Pi's data signal is 3.3 V and the strip expects 5 V. Many strips work with 3.3 V anyway,
  though it's below what the chips are rated for; if yours flickers or shows wrong colours, put a
  level shifter between pin 12 and DIN.
- The Pi's onboard analog audio uses the same hardware as GPIO 18, so the installer turns it off.

## Install

You install and update from a Mac (or any computer with bash) that has this repository, `uv`,
Node.js and SSH access to the Pi.

1. Flash Raspberry Pi OS onto the Pi, turn on SSH, and make sure you can sign in with
   `ssh pi@raspberrypi.local` (use your own user and address).
2. From anywhere in this repository, set the Pi's SSH address and run the deploy script with
   your LED power supply's rating in milliamps, for example 4000 for a 4 A supply:

   ```bash
   export PI_SSH_TARGET=pi@raspberrypi.local
   deploy/deploy.sh 4000
   ```

The script builds the web remote and the server, copies them to the Pi, and runs
`deploy/install.sh` there. That asks for your password once (for `sudo`), then:

- installs the system packages it needs and turns off the onboard audio,
- installs the server into `/opt/pi-led` and the remote into `/opt/pi-led/web`,
- writes the settings to `/etc/pi-led/pi-led.env` with a new random API token, the first time
  only,
- installs and starts the `pi-led` systemd service, and waits until it answers.

If the installer says the onboard audio is still loaded, reboot the Pi once with `sudo reboot`.

**The power supply's rating** is required the first time you deploy: the output is dimmed so the
strip never draws more than it, which keeps the supply from being overloaded. Later deploys keep
the settings file as it is, so to change it afterwards, edit `PI_LED_MAX_MILLIAMPS` in
`/etc/pi-led/pi-led.env` on the Pi and restart the service.

**Updating** is the same command without the rating: run `deploy/deploy.sh` again. Your settings,
token, current scene and schedules stay as they are.

### Looking after the Pi

```bash
sudo systemctl status pi-led          # is it running?
journalctl -u pi-led -f               # follow its log
sudo nano /etc/pi-led/pi-led.env      # change a setting (LED count, pin, power supply, port)
sudo systemctl restart pi-led         # apply the change
```

Every setting is described in [`server/.env.example`](server/.env.example).

## Using the remote

Open `http://<pi>/` (for example `http://raspberrypi.local/`) in a browser on the same network and
sign in with the API token. To read the token, run this on the Pi:

```bash
sudo grep PI_LED_API_TOKEN /etc/pi-led/pi-led.env
```

The browser remembers you for a year from the last time you opened the remote. To change the
token, edit `PI_LED_API_TOKEN` in that file and run `sudo systemctl restart pi-led`. That signs
every browser out. The token can be as short as you like, but anyone who guesses it controls your
lights, so keep it long if the remote is reachable from the internet.

The remote shows every preset as a button: tap one to crossfade to it, then fine-tune its
settings. Every light show from the original version of this project is there under its old
name.

### Listening to music with your phone

The audio effects react to sound that a phone or computer hears through its microphone and
streams to the Pi. Browsers only allow the microphone on secure (HTTPS) pages, so the plain
`http://` address won't work for this. If you have a domain on
[Cloudflare](https://www.cloudflare.com), a Cloudflare Tunnel gives the remote an HTTPS address
that works from anywhere, without opening any ports on your router:

1. In Cloudflare's Zero Trust dashboard, go to Networks, then Tunnels, and create a tunnel of
   type Cloudflared.
2. Run the install command it shows on the Pi. It installs `cloudflared` and runs it as a service
   that starts on boot.
3. In the tunnel's settings, add a public hostname such as `lights.example.com`, with service type
   HTTP and URL `localhost:80`.

Then open `https://lights.example.com` on your phone and sign in with the token again, since this
is a different address to the browser. The `http://` address keeps working on your home network,
including when the internet is down.

Anyone on the internet can reach that address, and only the API token stands between them and
your lights. To make Cloudflare ask for a login before a request reaches the Pi, add a Cloudflare
Access application for the hostname.

Then choose an audio effect and start listening. If the phone stops sending sound for more than
a second, the audio effects treat it as silence.

## The HTTP API

Scripts send the token as a bearer token. Read it on the Pi as shown above, then keep it in a
shell variable:

```bash
TOKEN='paste-the-token-here'
PI=http://raspberrypi.local
```

See what's showing:

```bash
curl -H "Authorization: Bearer $TOKEN" $PI/api/state
```

List the presets, effects and palettes. Each effect comes with a JSON schema for its settings,
which tells you every setting's name, range and default.

```bash
curl -H "Authorization: Bearer $TOKEN" $PI/api/presets
curl -H "Authorization: Bearer $TOKEN" $PI/api/effects
curl -H "Authorization: Bearer $TOKEN" $PI/api/palettes
```

Show a scene: an effect and any of its settings. Settings you leave out take their defaults. This
sweeps a wide green eye along the strip, a little faster than normal:

```bash
curl -X PUT -H "Authorization: Bearer $TOKEN" $PI/api/scene \
  --json '{"effect": "scanner", "params": {"paint": {"kind": "color", "color": "#00ff00"}, "speed": 1.5, "width": 20}}'
```

Show a preset by sending its scene (this uses [jq](https://jqlang.org)):

```bash
curl -H "Authorization: Bearer $TOKEN" $PI/api/presets \
  | jq '.[] | select(.id == "rainbow") | .scene' \
  | curl -X PUT -H "Authorization: Bearer $TOKEN" $PI/api/scene --json @-
```

Turn the strip off or on, and set its brightness from 0 to 1:

```bash
curl -X PUT -H "Authorization: Bearer $TOKEN" $PI/api/power --json '{"power": false}'
curl -X PUT -H "Authorization: Bearer $TOKEN" $PI/api/brightness --json '{"brightness": 0.3}'
```

Schedules live under `/api/schedules`. The full API, with every request and response, is
documented at `http://<pi>/docs`.

## Developing on a Mac

You don't need a Pi to work on this. The simulator driver renders frames without a strip, and the
remote's live preview shows what the strip would.

Start the server, from `server/`:

```bash
uv sync
cp .env.example .env      # then put a long random token in it
mkdir -p .state
set -a; . ./.env; set +a; uv run pi-led
```

Start the remote, from `web/`, in a second terminal:

```bash
npm install
npm run dev
```

Open http://localhost:5173 and sign in with the token from `server/.env`. Vite reloads the remote
as you edit it and passes API calls through to the server on port 8000.

Before committing, run the checks:

```bash
# from server/
uv run ruff format && uv run ruff check && uv run pyright && uv run pytest
# from web/
npm run check
```

## How it works

The server is one Python process (FastAPI) that owns the strip.

- An **effect** draws the whole strip for a moment in time: given the seconds since it started, it
  returns every LED's colour. Effects never sleep or loop, so they stop the moment another scene
  is chosen and any frame can be tested on its own.
- **Paint** is either one colour or a palette, so one motion (a scanner, a chase, twinkles) works
  both in a single colour and in many.
- A **palette** is a loop of colours that effects sample along the strip. Its colours are
  blended in OKLab, a colour space that matches how eyes see, so gradients look even.
- A **scene** is an effect and its settings. A **preset** is a named scene that the remote shows
  as a button.
- The **engine** draws 50 frames a second on its own thread and crossfades from one scene to the
  next, and when the power goes off or on.
- The **output stage** turns each frame into the bytes the strip receives. It applies the
  brightness, corrects for how eyes see brightness (gamma), and dims the whole frame whenever the
  strip would draw more current than the power supply's rating. That **power limit** applies to
  every effect, so no light show can overload the supply.

If you want to change the code or add an effect, start with [CLAUDE.md](CLAUDE.md) and the rules
in [`.claude/rules/`](.claude/rules/).

## License

MIT. See [LICENSE.md](LICENSE.md).
