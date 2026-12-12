#!/usr/bin/env bash
# Installs or updates the LED server on the Pi from the release files beside this script, which
# deploy.sh builds and copies over. Runs on the Pi as root: sudo bash install.sh [max-milliamps]
#
# max-milliamps is the LED power supply's rating. It is required the first time, when this script
# writes /etc/pi-led/pi-led.env, and ignored after that; to change it, edit PI_LED_MAX_MILLIAMPS
# in that file.
set -euo pipefail

max_milliamps=${1:-}
release=$(dirname "$(readlink -f "$0")")
install_dir=/opt/pi-led
env_file=/etc/pi-led/pi-led.env

if [[ $EUID -ne 0 ]]; then
  echo "Run this as root: sudo bash $0" >&2
  exit 1
fi
if [[ ! -f $env_file && ! $max_milliamps =~ ^[1-9][0-9]*$ ]]; then
  echo "Pass the LED power supply's rating in milliamps for the first install, such as: deploy/deploy.sh 4000" >&2
  exit 1
fi

# piwheels builds numpy against the system OpenBLAS rather than bundling it, so it needs libopenblas0.
echo "Installing system packages"
missing_packages=()
for package in python3-venv python3-dev build-essential curl libopenblas0; do
  if [[ $(dpkg-query --show --showformat='${db:Status-Status}' "$package" 2>/dev/null) != installed ]]; then
    missing_packages+=("$package")
  fi
done
if ((${#missing_packages[@]} > 0)); then
  apt-get update
  apt-get install --yes --no-install-recommends "${missing_packages[@]}"
fi

# The onboard analog audio uses the same PWM hardware as GPIO 18, so it has to stay off.
echo "Turning off the onboard audio"
config=/boot/firmware/config.txt
sed -i 's/^dtparam=audio=on$/dtparam=audio=off/' "$config"
if ! grep -qx 'dtparam=audio=off' "$config"; then
  printf '\n[all]\ndtparam=audio=off\n' >>"$config"
fi
echo 'blacklist snd_bcm2835' >/etc/modprobe.d/pi-led-no-onboard-audio.conf

echo "Installing the server"
if [[ ! -d $install_dir/venv ]]; then
  python3 -m venv "$install_dir/venv"
fi
# pip finds prebuilt armv7 wheels on piwheels, which /etc/pip.conf adds as an extra index.
"$install_dir/venv/bin/pip" install --requirement "$release/requirements.txt"
# The version number doesn't change between deploys, so force pip to replace the installed copy.
"$install_dir/venv/bin/pip" install --no-deps --force-reinstall "$release"/pi_led-*.whl

echo "Installing the web remote"
rm -rf "$install_dir/web"
cp -R "$release/web" "$install_dir/web"

if [[ ! -f $env_file ]]; then
  echo "Writing $env_file with a new API token"
  token=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
  install -d -m 755 "$(dirname "$env_file")"
  (
    umask 077
    cat >"$env_file" <<EOF
PI_LED_API_TOKEN=$token
PI_LED_HOST=0.0.0.0
PI_LED_PORT=80
PI_LED_DRIVER=ws281x
PI_LED_LED_COUNT=150
PI_LED_GPIO_PIN=18
PI_LED_COLOR_ORDER=GRB
PI_LED_MAX_MILLIAMPS=$max_milliamps
PI_LED_STATE_DIR=/var/lib/pi-led
PI_LED_WEB_DIR=$install_dir/web
EOF
  )
fi

echo "Starting the service"
install -m 644 "$release/pi-led.service" /etc/systemd/system/pi-led.service
systemctl daemon-reload
systemctl enable pi-led.service
systemctl restart pi-led.service

echo "Waiting for the server to answer"
port=$(sed -n 's/^PI_LED_PORT=//p' "$env_file")
for _ in {1..60}; do
  if curl --silent --fail --max-time 2 "http://127.0.0.1:$port/api/health" >/dev/null; then
    echo "The server is up. Open the remote at http://$(hostname -I | cut -d' ' -f1):$port/"
    echo "To read the API token: sudo grep PI_LED_API_TOKEN $env_file"
    if [[ -d /sys/module/snd_bcm2835 ]]; then
      echo "The onboard audio is still loaded and will garble the strip. Reboot the Pi: sudo reboot"
    fi
    exit 0
  fi
  sleep 1
done
echo "The server didn't answer within a minute. Its log:" >&2
journalctl --unit pi-led.service --lines 30 --no-pager >&2
exit 1
