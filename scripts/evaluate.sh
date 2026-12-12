#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
destination=${1:-benchmark-runs/latest}
mkdir -p "$destination"
destination=$(cd "$destination" && pwd)
docker compose run --rm --no-deps -T --build --user "$(id -u):$(id -g)" --volume "$destination:/output" studio python -m scripts.frozen_eval capstone_eval /output

