#!/bin/sh
# Mount only the private study directory. The field CLI runs offline.
set -eu
if [ "$#" -lt 2 ]; then
  echo 'Usage: sh scripts/fieldwork.sh PRIVATE_DIRECTORY COMMAND [arguments]' >&2
  exit 2
fi
study_input=$1
shift
if [ "$1" = init ]; then
  (umask 077 && mkdir -p "$study_input")
fi
study_dir=$(cd "$study_input" && pwd -P)
project_dir=$(cd "$(dirname "$0")/.." && pwd -P)
case "$study_dir/" in
  "$project_dir/"*) echo 'Choose a private study directory outside the distributable project.' >&2; exit 2 ;;
esac
case "$project_dir/" in
  "$study_dir/"*) echo 'Choose a dedicated private directory. The project must be outside it.' >&2; exit 2 ;;
esac
case "$1" in
  prepare|seal|reconcile|score) module=scripts.independent_review ;;
  init|prepare-parser|score-parser|usability|report) module=scripts.fieldwork ;;
  *) echo 'Unknown study command.' >&2; exit 2 ;;
esac
cd "$project_dir"
studio_image=$(docker compose images -q studio)
if [ -z "$studio_image" ]; then
  echo 'Start Studio first with docker compose up -d --build --wait.' >&2
  exit 1
fi
exec docker run --rm --network none --read-only --tmpfs /tmp:rw,size=64m \
  --user "$(id -u):$(id -g)" --env PYTHONPATH=/srv --workdir /study \
  --volume "$study_dir:/study" "$studio_image" python -P -m "$module" "$@"
