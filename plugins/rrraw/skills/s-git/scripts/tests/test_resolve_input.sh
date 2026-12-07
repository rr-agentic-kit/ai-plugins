#!/usr/bin/env bash
# Smoke tests for resolve_input.py NL commit/push poles
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="${SCRIPT_DIR}/../resolve_input.py"

PASS=0
FAIL=0

assert_eq() {
  local got="$1"
  local want="$2"
  local label="$3"
  if [[ "${got}" == "${want}" ]]; then
    PASS=$((PASS + 1))
    printf 'PASS: %s\n' "${label}"
  else
    FAIL=$((FAIL + 1))
    printf 'FAIL: %s\n  got:  %s\n  want: %s\n' "${label}" "${got}" "${want}" >&2
  fi
}

kv() {
  local out="$1"
  local key="$2"
  grep -E "^${key}=" <<< "${out}" | head -n1 | cut -d= -f2-
}

run_tokens() {
  # Use --tokens=… so values starting with '-' are not eaten as argparse flags.
  python3 "${SCRIPT}" --tokens="$1"
}

# Flag path still works
out="$(run_tokens '--push')"
assert_eq "$(kv "${out}" effective_push)" "yes" "--push sets push"
assert_eq "$(kv "${out}" effective_commit)" "yes" "--push implies commit"

# Live miss: NL "commit and push"
out="$(run_tokens 'commit and push')"
assert_eq "$(kv "${out}" effective_push)" "yes" "NL commit and push → push=yes"
assert_eq "$(kv "${out}" effective_commit)" "yes" "NL commit and push → commit=yes"
assert_eq "$(kv "${out}" task)" "other" "NL commit and push → task=other"
if grep -qE '^unknown=' <<< "${out}"; then
  FAIL=$((FAIL + 1))
  printf 'FAIL: NL commit and push left unknown=%s\n' "$(kv "${out}" unknown)" >&2
else
  PASS=$((PASS + 1))
  printf 'PASS: NL commit and push clears unknown\n'
fi

# Bare push alone
out="$(run_tokens 'push')"
assert_eq "$(kv "${out}" effective_push)" "yes" "NL push alone → push=yes"

# force-push must NOT auto-enable push
out="$(run_tokens 'force-push')"
assert_eq "$(kv "${out}" effective_push)" "no" "force-push does not set push"
assert_eq "$(kv "${out}" unknown)" "force-push" "force-push stays unknown"

printf '\n%d passed, %d failed\n' "${PASS}" "${FAIL}"
if [[ "${FAIL}" -gt 0 ]]; then
  exit 1
fi
