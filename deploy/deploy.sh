#!/usr/bin/env bash
# Builds the web remote and the server, copies them to the Pi and installs them there.
# Usage: deploy/deploy.sh [max-milliamps]
#
# max-milliamps is the LED power supply's rating, used only on the first install (see install.sh).
# Set PI_LED_HOST_SSH to deploy to a different Pi.
set -euo pipefail

host=${PI_LED_HOST_SSH:-daniel@192.168.0.185}
pi_address=${host#*@}
repo=$(cd "$(dirname "$0")/.." && pwd)
build_dir=$(mktemp -d)
trap 'rm -rf "$build_dir"' EXIT
release=$build_dir/pi-led

echo "Building the web remote"
(cd "$repo/web" && npm ci && npm run build)

echo "Building the server"
mkdir "$release"
cp -R "$repo/web/dist" "$release/web"
cp "$repo/deploy/install.sh" "$repo/deploy/pi-led.service" "$release"
(
  cd "$repo/server"
  uv build --wheel --out-dir "$release"
  # Pinned versions without hashes, so pip on the Pi can take its armv7 wheels from piwheels.
  uv export --frozen --no-dev --extra pi --no-hashes --no-emit-project --output-file "$release/requirements.txt"
)

echo "Copying the release to $host"
remote_dir=$(ssh "$host" mktemp -d)
scp -rq "$release" "$host:$remote_dir"

echo "Installing on $host"
# -t gives sudo a terminal to ask for the password on.
ssh -t "$host" "sudo bash $remote_dir/pi-led/install.sh ${1:-} && rm -rf $remote_dir"

curl --silent --show-error --fail --max-time 5 "http://$pi_address/api/health" >/dev/null
echo "Deployed. Open the remote at http://$pi_address/"
