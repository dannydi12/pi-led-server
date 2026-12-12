#!/usr/bin/env bash
# Builds the web remote and the server, copies them to the Pi and installs them there.
# Usage: PI_SSH_TARGET=pi@raspberrypi.local deploy/deploy.sh [max-milliamps]
#
# PI_SSH_TARGET is the Pi's SSH address. max-milliamps is the LED power supply's rating, required
# on the first install and ignored after that (see install.sh).
set -euo pipefail

host=${PI_SSH_TARGET:?Set PI_SSH_TARGET to the Pi\'s SSH address, such as pi@raspberrypi.local}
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
