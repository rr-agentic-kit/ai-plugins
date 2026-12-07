#!/usr/bin/env bash
# Smoke tests for update-unmerged-local-branches.sh (temp repos).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="${SCRIPT_DIR}/../update-unmerged-local-branches.sh"

PASS=0
FAIL=0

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
    printf 'output:\n%s\n' "${haystack}" >&2
  fi
}

assert_exit() {
  local got="$1"
  local want="$2"
  local label="$3"
  if [[ "${got}" -eq "${want}" ]]; then
    PASS=$((PASS + 1))
    printf 'PASS: %s\n' "${label}"
  else
    FAIL=$((FAIL + 1))
    printf 'FAIL: %s (exit %s want %s)\n' "${label}" "${got}" "${want}" >&2
  fi
}

init_repo_master() {
  local dir="$1"
  mkdir -p "${dir}"
  (
    cd "${dir}"
    git init -b master >/dev/null 2>&1
    git config user.email "test@example.com"
    git config user.name "Test"
    echo base > README.md
    git add . && git commit -m base >/dev/null
  )
}

setup_origin() {
  local repo="$1"
  local bare="$2"
  git init --bare "${bare}" >/dev/null 2>&1
  (
    cd "${repo}"
    git remote add origin "${bare}"
    git push -u origin master >/dev/null 2>&1
  )
}

test_plan_no_mutate() {
  local tmp repo bare out
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  bare="${tmp}/origin.git"
  init_repo_master "${repo}"
  setup_origin "${repo}" "${bare}"
  (
    cd "${repo}"
    git checkout -b feature >/dev/null 2>&1
    echo f >> README.md
    git add . && git commit -m feat >/dev/null
    git checkout master >/dev/null 2>&1
  )
  out="$(cd "${repo}" && "${SCRIPT}" --plan --skip-validation 2>/dev/null)"
  assert_contains "${out}" "status=ok" "plan: status ok"
  assert_contains "${out}" "branch=feature" "plan: lists feature"
  assert_contains "${out}" "mode=plan" "plan: mode"
  rm -rf "${tmp}"
}

test_merge_parent_when_ahead() {
  local tmp repo bare out rc
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  bare="${tmp}/origin.git"
  init_repo_master "${repo}"
  setup_origin "${repo}" "${bare}"
  (
    cd "${repo}"
    git checkout -b feature >/dev/null 2>&1
    echo feat-only > feature.txt
    git add feature.txt && git commit -m feat >/dev/null
    git branch --unset-upstream feature >/dev/null 2>&1 || true
    git checkout master >/dev/null 2>&1
    echo master-only > master.txt
    git add master.txt && git commit -m master-advance >/dev/null
    git push origin master >/dev/null 2>&1
    git checkout master >/dev/null 2>&1
  )
  set +e
  out="$(cd "${repo}" && "${SCRIPT}" --apply --skip-validation 2>/dev/null)"
  rc=$?
  set -e
  assert_exit "${rc}" 0 "merge-parent: exit 0"
  assert_contains "${out}" "merge-parent" "merge-parent: action"
  assert_contains "${out}" "status=ok" "merge-parent: branch ok"
  if git -C "${repo}" cat-file -e feature:master.txt 2>/dev/null; then
    PASS=$((PASS + 1))
    printf 'PASS: merge-parent: feature contains master.txt\n'
  else
    FAIL=$((FAIL + 1))
    printf 'FAIL: merge-parent: feature missing master.txt\n' >&2
  fi
  rm -rf "${tmp}"
}

test_pull_when_tracking_ahead() {
  local tmp repo bare out rc
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  bare="${tmp}/origin.git"
  init_repo_master "${repo}"
  setup_origin "${repo}" "${bare}"
  (
    cd "${repo}"
    git checkout -b feature >/dev/null 2>&1
    echo feat-only > feature.txt
    git add feature.txt && git commit -m feat >/dev/null
    git push -u origin feature >/dev/null 2>&1
    echo remote-only > remote.txt
    git add remote.txt && git commit -m remote-advance >/dev/null
    git push origin feature >/dev/null 2>&1
    git reset --hard HEAD~1 >/dev/null 2>&1
    git checkout master >/dev/null 2>&1
  )
  set +e
  out="$(cd "${repo}" && "${SCRIPT}" --apply --skip-validation 2>/dev/null)"
  rc=$?
  set -e
  assert_exit "${rc}" 0 "pull-ahead: exit 0"
  assert_contains "${out}" "pull" "pull-ahead: pull action"
  if git -C "${repo}" merge-base --is-ancestor origin/feature "feature" 2>/dev/null; then
    PASS=$((PASS + 1))
    printf 'PASS: pull-ahead: feature caught up to origin/feature\n'
  else
    FAIL=$((FAIL + 1))
    printf 'FAIL: pull-ahead: feature still behind origin/feature\n' >&2
  fi
  rm -rf "${tmp}"
}

test_skip_dirty_linked_worktree() {
  local tmp repo bare out
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  bare="${tmp}/origin.git"
  wt="${tmp}/wt-feature"
  init_repo_master "${repo}"
  setup_origin "${repo}" "${bare}"
  (
    cd "${repo}"
    git checkout -b feature >/dev/null 2>&1
    echo f >> README.md
    git add . && git commit -m feat >/dev/null
    git push -u origin feature >/dev/null 2>&1
    git checkout master >/dev/null 2>&1
    git worktree add "${wt}" feature >/dev/null 2>&1
    echo dirty > "${wt}/dirty-file.txt"
  )
  out="$(cd "${repo}" && "${SCRIPT}" --apply --skip-validation 2>/dev/null)"
  assert_contains "${out}" "status=skipped" "dirty-wt: skipped"
  assert_contains "${out}" "dirty-worktree" "dirty-wt: reason"
  rm -rf "${tmp}"
}

test_conflict_exit_2() {
  local tmp repo bare out rc
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  bare="${tmp}/origin.git"
  init_repo_master "${repo}"
  setup_origin "${repo}" "${bare}"
  (
    cd "${repo}"
    git checkout -b feature >/dev/null 2>&1
    echo feature-line >> README.md
    git add . && git commit -m feat >/dev/null
    git branch --set-upstream-to=master feature >/dev/null 2>&1
    git checkout master >/dev/null 2>&1
    echo master-line >> README.md
    git add . && git commit -m master-line >/dev/null
    git checkout feature >/dev/null 2>&1
  )
  set +e
  out="$(cd "${repo}" && "${SCRIPT}" --apply --skip-validation 2>/dev/null)"
  rc=$?
  set -e
  assert_exit "${rc}" 2 "conflict: exit 2"
  assert_contains "${out}" "status=conflict" "conflict: status"
  assert_contains "${out}" "branch=feature" "conflict: branch row"
  if grep -q '^<<<<<<<' "${repo}/README.md" 2>/dev/null; then
    PASS=$((PASS + 1))
    printf 'PASS: conflict: markers left in tree\n'
  else
    FAIL=$((FAIL + 1))
    printf 'FAIL: conflict: expected conflict markers\n' >&2
  fi
  rm -rf "${tmp}"
}

test_already_up_to_date() {
  local tmp repo bare out
  tmp="$(mktemp -d)"
  repo="${tmp}/repo"
  bare="${tmp}/origin.git"
  init_repo_master "${repo}"
  setup_origin "${repo}" "${bare}"
  (
    cd "${repo}"
    git checkout -b feature >/dev/null 2>&1
    echo f >> README.md
    git add . && git commit -m feat >/dev/null
    git branch --set-upstream-to=master feature >/dev/null 2>&1
    git merge master --no-edit >/dev/null 2>&1 || true
    git checkout master >/dev/null 2>&1
  )
  out="$(cd "${repo}" && "${SCRIPT}" --apply --skip-validation 2>/dev/null)"
  assert_contains "${out}" "already-up-to-date" "uptodate: reason"
  rm -rf "${tmp}"
}

test_plan_no_mutate
test_merge_parent_when_ahead
test_pull_when_tracking_ahead
test_skip_dirty_linked_worktree
test_conflict_exit_2
test_already_up_to_date

printf '\n%d passed, %d failed\n' "${PASS}" "${FAIL}"
[[ "${FAIL}" -eq 0 ]]