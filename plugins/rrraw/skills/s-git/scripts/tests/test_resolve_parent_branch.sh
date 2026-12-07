#!/usr/bin/env bash
# Smoke tests for resolve_parent_branch.py
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="${SCRIPT_DIR}/../resolve_parent_branch.py"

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

assert_contains() {
  local haystack="$1"
  local needle="$2"
  local label="$3"
  if grep -qF "${needle}" <<< "${haystack}"; then
    PASS=$((PASS + 1))
    printf 'PASS: %s\n' "${label}"
  else
    FAIL=$((FAIL + 1))
    printf 'FAIL: %s (missing %s)\n' "${label}" "${needle}" >&2
  fi
}

kv() {
  local out="$1"
  local key="$2"
  grep -E "^${key}=" <<< "${out}" | head -n1 | cut -d= -f2-
}

test_default_base_local_main() {
  local tmp repo out
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  mkdir -p "${repo}"
  (
    cd "${repo}"
    git init -b main >/dev/null 2>&1
    git config user.email "test@example.com"
    git config user.name "Test"
    echo base > README.md
    git add . && git commit -m base >/dev/null
    git checkout -b feature >/dev/null 2>&1
    echo feat >> README.md
    git add . && git commit -m feat >/dev/null
  )
  out="$(python3 "${SCRIPT}" --repo "${repo}")"
  assert_contains "${out}" "status=ok" "default-base status"
  assert_eq "$(kv "${out}" parent)" "main" "default-base parent short name"
  assert_eq "$(kv "${out}" source)" "default-base" "default-base source tag"
  assert_eq "$(kv "${out}" target_kind)" "local" "local main when no origin"
  rm -rf "${tmp}"
}

test_explicit_target_local_only() {
  local tmp repo out
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  mkdir -p "${repo}"
  (
    cd "${repo}"
    git init -b develop >/dev/null 2>&1
    git config user.email "test@example.com"
    git config user.name "Test"
    echo dev > README.md
    git add . && git commit -m dev >/dev/null
    git checkout -b feature >/dev/null 2>&1
    echo f >> README.md
    git add . && git commit -m f >/dev/null
  )
  out="$(python3 "${SCRIPT}" --repo "${repo}" --target develop)"
  assert_contains "${out}" "status=ok" "explicit status"
  assert_eq "$(kv "${out}" source)" "explicit" "explicit source"
  assert_eq "$(kv "${out}" target_kind)" "local" "explicit local tip"
  assert_eq "$(kv "${out}" target)" "refs/heads/develop" "explicit local ref"
  rm -rf "${tmp}"
}

test_upstream_parent_name() {
  local tmp repo out
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  mkdir -p "${repo}"
  (
    cd "${repo}"
    git init -b main >/dev/null 2>&1
    git config user.email "test@example.com"
    git config user.name "Test"
    echo m > README.md
    git add . && git commit -m main >/dev/null
    git checkout -b feature >/dev/null 2>&1
    echo f >> README.md
    git add . && git commit -m feat >/dev/null
    git branch --set-upstream-to=main feature >/dev/null 2>&1
  )
  out="$(python3 "${SCRIPT}" --repo "${repo}")"
  assert_eq "$(kv "${out}" source)" "upstream" "upstream source"
  assert_eq "$(kv "${out}" parent)" "main" "upstream parent main"
  rm -rf "${tmp}"
}

test_branch_flag_upstream_vs_default_base() {
  local tmp repo out
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  mkdir -p "${repo}"
  (
    cd "${repo}"
    git init -b main >/dev/null 2>&1
    git config user.email "test@example.com"
    git config user.name "Test"
    echo m > README.md
    git add . && git commit -m main >/dev/null
    git checkout -b develop >/dev/null 2>&1
    echo d >> README.md
    git add . && git commit -m dev >/dev/null
    git checkout -b feature >/dev/null 2>&1
    echo f >> README.md
    git add . && git commit -m feat >/dev/null
    git branch --set-upstream-to=develop feature >/dev/null 2>&1
    git checkout main >/dev/null 2>&1
  )
  out="$(python3 "${SCRIPT}" --repo "${repo}" --branch feature)"
  assert_contains "${out}" "status=ok" "--branch status"
  assert_eq "$(kv "${out}" head)" "feature" "--branch head"
  assert_eq "$(kv "${out}" source)" "upstream" "--branch upstream on feature"
  assert_eq "$(kv "${out}" parent)" "develop" "--branch parent develop not HEAD main"
  out="$(python3 "${SCRIPT}" --repo "${repo}" --branch develop)"
  assert_eq "$(kv "${out}" source)" "default-base" "--branch develop default-base"
  assert_eq "$(kv "${out}" parent)" "main" "--branch develop parent main"
  rm -rf "${tmp}"
}

test_default_base_local_main
test_explicit_target_local_only
test_upstream_parent_name
test_branch_flag_upstream_vs_default_base

printf '\n%d passed, %d failed\n' "${PASS}" "${FAIL}"
[[ "${FAIL}" -eq 0 ]]