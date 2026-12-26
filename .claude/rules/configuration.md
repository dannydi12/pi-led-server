# Configuration and secrets

- Anything that differs between installs (the token, LED count, pin, colour order, power
  supply, paths, host and port) comes from `PI_LED_*` environment variables, read once by
  `load_settings` into the `Settings` model. Never a literal in code.
- Required settings are required: no default for a value that differs per install, so a missing
  one stops the server at startup with a clear error. An unknown `PI_LED_` variable is also an
  error, which catches typos.
- On the Pi, settings live in `/etc/pi-led/pi-led.env` (mode 600, owned by root), read by the
  systemd unit. Never commit a real `.env`; `server/.env.example` documents every variable.
- Never print secrets: no `cat` of an env file, no token in logs, error messages, commits or PR
  text. Check a variable is set with `grep -q '^PI_LED_API_TOKEN=' file && echo set`.
- The API token can be any length the owner chooses, but never empty. It is compared in constant
  time (`hmac.compare_digest`), and the browser only ever holds an HttpOnly, SameSite=Lax session
  cookie derived from it.
