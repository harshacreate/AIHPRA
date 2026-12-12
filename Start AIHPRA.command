#!/bin/zsh
set -eu
cd "${0:A:h}"
if ! command -v docker >/dev/null; then export PATH="$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"; fi
if ! docker info >/dev/null 2>&1; then
  open -a Docker
  for attempt in {1..60}; do docker info >/dev/null 2>&1 && break; sleep 2; done
fi
docker compose up --build -d --wait
open -a Safari "http://127.0.0.1:${AIHPRA_PORT:-8713}"

