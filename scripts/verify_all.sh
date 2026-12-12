#!/bin/sh
# Use dedicated loopback ports so verification never starts against a personal database.
set -eu
cd "$(dirname "$0")/.."
export COMPOSE_PROJECT_NAME=${AIHPRA_VERIFY_PROJECT:-aihpra-review3}
export AIHPRA_PORT=${AIHPRA_VERIFY_PORT:-18713} AIHPRA_INBOX_PORT=${AIHPRA_VERIFY_INBOX:-18714}
export AIHPRA_PUBLIC_ORIGIN=http://127.0.0.1:$AIHPRA_PORT AIHPRA_MAIL_MODE=preview
sh scripts/verify.sh
sh scripts/evaluate.sh
python3 scripts/case_parity.py benchmarks/reviewer benchmark-runs/latest responses.csv judgments.csv errors.csv application-groups.csv comparison-cases.csv
case "${1:-local}" in
  hosted-arm) language=benchmarks/reviewer/github-arm64 ;;
  local) language=benchmarks/reviewer ;;
  *) echo 'Use local or hosted-arm' >&2; exit 2 ;;
esac
python3 scripts/case_parity.py "$language" benchmark-runs/latest language.csv
sh scripts/evaluate_distinction.sh
python3 scripts/case_parity.py benchmarks/distinction/docker benchmark-runs/distinction transitions.csv paired.csv family-holdout.csv
sh scripts/evaluate_submission.sh
python3 scripts/case_parity.py benchmarks/submission-v2 benchmark-runs/submission-v2 fresh-cases.csv
docker compose up -d --build --wait
python3 scripts/rehearse_fieldwork.py
out="$PWD/benchmark-runs/review-v3"
mkdir -p "$out"
for module in review_study profile_local; do
  docker compose run --rm --no-deps -T --user "$(id -u):$(id -g)" --volume "$out:/output" studio python -m "scripts.$module" "/output/$module.json"
done
if [ "$(uname)" = Darwin ] && command -v swiftc >/dev/null; then
  AIHPRA_ORIGIN="$AIHPRA_PUBLIC_ORIGIN" sh scripts/check-webkit.sh
fi
printf 'Review results in %s\n' "$out"
