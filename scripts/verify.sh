#!/bin/sh
set -eu
docker compose build studio
docker compose run --rm --no-deps -e AIHPRA_DATA_DIR=/tmp/assurance-test studio python -m unittest discover -s tests
node --test tests/editor.test.cjs tests/source.test.mjs tests/charts.test.mjs
fixture_result=$(mktemp)
trap 'rm -f "$fixture_result"' EXIT
docker compose --profile lab build fixture-lab
docker compose --profile lab run -T --rm --no-deps fixture-lab > "$fixture_result"
python3 - "$fixture_result" <<'PYVERIFY'
import json,sys
with open(sys.argv[1]) as source:
    results=json.load(source)
assert any(c["control"]=="csp" and c["state"]=="improved" for c in results["after"]["changes"])
assert len(results["lost"]["changes"])==9
assert all(c["state"]=="incomparable" for c in results["lost"]["changes"])
print("PASS isolated loopback fixture: CSP improved; nine lost-route controls incomparable.")
PYVERIFY

