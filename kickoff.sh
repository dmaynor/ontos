#!/usr/bin/env bash
# kickoff.sh — one-command build + verify for ontos, from a clean checkout.
#
# Mirrors .github/workflows/ci.yml exactly (install -e .[dev], pytest,
# demo smoke, demo-apex smoke) plus the venv creation the README
# quickstart does by hand. Idempotent: an existing .venv is reused.
#
# Stage ledger: every stage is recorded PASS / FAIL / NOT-EXECUTED at
# the end. A stage that does not execute is a failure, never a pass.
# Exit code is non-zero unless every stage PASSes.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

STAGE_NAMES=(); STAGE_RESULTS=(); FAILED=0
run_stage() {
  local name="$1"; shift
  if [ "$FAILED" -ne 0 ]; then
    STAGE_NAMES+=("$name"); STAGE_RESULTS+=("NOT-EXECUTED"); return
  fi
  local start=$SECONDS
  if "$@"; then
    STAGE_NAMES+=("$name"); STAGE_RESULTS+=("PASS ($((SECONDS-start))s)")
  else
    local rc=$?
    STAGE_NAMES+=("$name"); STAGE_RESULTS+=("FAIL rc=$rc ($((SECONDS-start))s)")
    FAILED=1
  fi
}

venv_create() { [ -x .venv/bin/python ] || python3 -m venv .venv; }
install()     { .venv/bin/pip install -e '.[dev]'; }
run_tests()   { .venv/bin/python -m pytest -q; }
demo()        { .venv/bin/python -m ontos demo; }
demo_apex()   { .venv/bin/python -m ontos demo-apex; }

run_stage venv      venv_create
run_stage install   install
run_stage test      run_tests
run_stage demo      demo
run_stage demo-apex demo_apex

echo "=== stage ledger (ontos kickoff) ==="
overall=0
for i in "${!STAGE_NAMES[@]}"; do
  printf '%-12s %s\n' "${STAGE_NAMES[$i]}" "${STAGE_RESULTS[$i]}"
  [ "${STAGE_RESULTS[$i]:0:4}" = "PASS" ] || overall=1
done
exit $overall
