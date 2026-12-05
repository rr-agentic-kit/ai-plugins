#!/usr/bin/env bash
# Pull tracking remote (when ahead) then merge parent tip into local branches not merged into origin/$BASE.
# Conflict: leave worktree conflicted, emit status=conflict, exit 2 for agent auto-resolve.
#
# Usage:
#   update-unmerged-local-branches.sh --plan
#   update-unmerged-local-branches.sh --apply
#   update-unmerged-local-branches.sh --apply --push
#
# Flags:
#   --plan                  Classify + planned pull/merge; no mutations
#   --apply                 Perform pull/merge/(optional) push
#   --base <name>           Override base for unmerged classification
#   --target <ref>          Force explicit parent for all branches (resolve_parent --target)
#   --push                  Non-force push after successful per-branch update
#   --skip-hooks            Pass --no-verify on merge finish commits only
#   --skip-validation       Skip fetch and primary-worktree clean check (manual testing)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RESOLVE_PARENT="${SCRIPT_DIR}/resolve_parent_branch.py"

MODE=""
BASE_BRANCH="${BASE_BRANCH:-}"
FORCE_TARGET=""
DO_PUSH=0
SKIP_HOOKS=0
SKIP_VALIDATION=0
REPO_ROOT=""

usage() {
  cat <<'EOF'
Usage:
  update-unmerged-local-branches.sh --plan
  update-unmerged-local-branches.sh --apply

Flags:
  --plan                  Classify candidates and planned actions only
  --apply                 Pull/merge/(optional) push per branch
  --base <name>           Base branch for unmerged filter (default: master, then main)
  --target <ref>          Explicit parent for every branch
  --push                  git push after successful branch update
  --skip-hooks            --no-verify on merge commits when committing
  --skip-validation       Skip fetch + primary clean check (testing only)

Requires a clean primary worktree for --apply unless --skip-validation.
On merge conflict: stops with exit 2; resolve then re-run --apply.
EOF
}

log() {
  printf '==> %s\n' "$*" >&2
}

fail_with() {
  local error="$1"
  local message="$2"
  local remediation="${3:-}"
  printf 'status=error\n'
  printf 'error=%s\n' "${error}"
  [[ -n "${message}" ]] && printf 'message=%s\n' "${message}"
  [[ -n "${remediation}" ]] && printf 'remediation=%s\n' "${remediation}"
  printf 'error: %s\n' "${message}" >&2
  [[ -n "${remediation}" ]] && printf '%s\n' "${remediation}" >&2
  exit 1
}

auto_detect_base() {
  if [[ -n "${BASE_BRANCH}" ]]; then
    return 0
  fi
  if git show-ref --verify --quiet "refs/remotes/origin/master" 2>/dev/null; then
    BASE_BRANCH="master"
    return 0
  fi
  if git show-ref --verify --quiet "refs/remotes/origin/main" 2>/dev/null; then
    BASE_BRANCH="main"
    return 0
  fi
  return 1
}

is_protected_branch() {
  local branch="$1"
  [[ "${branch}" == "${BASE_BRANCH}" || "${branch}" == "master" || "${branch}" == "main" ]]
}

worktree_path_for_branch() {
  local branch="$1"
  git worktree list --porcelain 2>/dev/null | awk -v target="${branch}" '
    /^worktree / { wt = substr($0, 10) }
    /^branch / {
      ref = $2
      sub(/^refs\/heads\//, "", ref)
      if (ref == target) { print wt; exit }
    }
  '
}

worktree_dirty() {
  local wt="$1"
  [[ -n "$(git -C "${wt}" status --porcelain 2>/dev/null)" ]]
}

merge_in_progress_in() {
  local wt="$1"
  if git -C "${wt}" rev-parse -q --verify MERGE_HEAD >/dev/null 2>&1; then
    return 0
  fi
  if git -C "${wt}" rev-parse -q --verify REBASE_HEAD >/dev/null 2>&1; then
    return 0
  fi
  local rb
  rb="$(git -C "${wt}" rev-parse --git-path rebase-merge 2>/dev/null || true)"
  [[ -n "${rb}" && -d "${rb}" ]] && return 0
  rb="$(git -C "${wt}" rev-parse --git-path rebase-apply 2>/dev/null || true)"
  [[ -n "${rb}" && -d "${rb}" ]] && return 0
  return 1
}

commit_count_ahead() {
  local base_ref="$1"
  local tip_ref="$2"
  git rev-list --count "${base_ref}..${tip_ref}" 2>/dev/null || echo 0
}

branch_upstream_ref() {
  local branch="$1"
  git rev-parse --verify -q "${branch}@{upstream}" 2>/dev/null || true
}

resolve_parent_for_branch() {
  local branch="$1"
  local args=(python3 "${RESOLVE_PARENT}" --repo "${REPO_ROOT}" --branch "${branch}")
  if [[ -n "${FORCE_TARGET}" ]]; then
    args+=(--target "${FORCE_TARGET}")
  fi
  "${args[@]}" 2>/dev/null
}

kv_from() {
  local out="$1"
  local key="$2"
  grep -E "^${key}=" <<< "${out}" | head -n1 | cut -d= -f2-
}

operate_worktree_for_branch() {
  local branch="$1"
  local head_branch wt_path primary_dirty

  head_branch="$(git branch --show-current 2>/dev/null || true)"
  wt_path="$(worktree_path_for_branch "${branch}" || true)"

  if [[ -n "${wt_path}" ]]; then
    if worktree_dirty "${wt_path}"; then
      printf 'skip:dirty-worktree:%s\n' "${wt_path}"
      return 0
    fi
    if merge_in_progress_in "${wt_path}"; then
      printf 'skip:merge-in-progress:%s\n' "${wt_path}"
      return 0
    fi
    printf 'ok:%s\n' "${wt_path}"
    return 0
  fi

  if [[ -n "$(git status --porcelain 2>/dev/null)" ]]; then
    printf 'skip:dirty-primary:%s\n' "${REPO_ROOT}"
    return 0
  fi
  if merge_in_progress_in "${REPO_ROOT}"; then
    printf 'skip:merge-in-progress:%s\n' "${REPO_ROOT}"
    return 0
  fi

  if [[ "${head_branch}" != "${branch}" ]]; then
    if [[ "${MODE}" == "apply" ]]; then
      log "checkout ${branch} in primary worktree"
      git checkout -q "${branch}"
    fi
  fi
  printf 'ok:%s\n' "${REPO_ROOT}"
}

emit_branch_row() {
  local branch="$1"
  local action="$2"
  local status="$3"
  local reason="${4:-}"
  local worktree="${5:-}"
  printf 'branch=%s\n' "${branch}"
  printf 'action=%s\n' "${action}"
  printf 'status=%s\n' "${status}"
  [[ -n "${reason}" ]] && printf 'reason=%s\n' "${reason}"
  [[ -n "${worktree}" ]] && printf 'worktree=%s\n' "${worktree}"
  printf '%s\n' '--'
}

do_pull_if_ahead() {
  local branch="$1"
  local wt="$2"
  local upstream count
  upstream="$(branch_upstream_ref "${branch}")"
  if [[ -z "${upstream}" ]]; then
    printf 'noop\n'
    return 0
  fi
  count="$(commit_count_ahead "${branch}" "${upstream}")"
  if [[ "${count}" -eq 0 ]]; then
    printf 'noop\n'
    return 0
  fi
  if [[ "${MODE}" == "plan" ]]; then
    printf 'planned:pull:%s\n' "${upstream}"
    return 0
  fi
  local merge_args=(merge --no-edit)
  if [[ "${SKIP_HOOKS}" -eq 1 ]]; then
    merge_args+=(--no-verify)
  fi
  if ! git -C "${wt}" "${merge_args[@]}" "${upstream}" >&2; then
    printf 'conflict:pull\n'
    return 1
  fi
  if [[ -n "$(git -C "${wt}" diff --name-only --diff-filter=U 2>/dev/null)" ]]; then
    printf 'conflict:pull\n'
    return 1
  fi
  printf 'ok:pull\n'
  return 0
}

do_merge_parent_if_ahead() {
  local branch="$1"
  local wt="$2"
  local parent_ref count
  local resolve_out
  resolve_out="$(resolve_parent_for_branch "${branch}")" || true
  if ! grep -q '^status=ok' <<< "${resolve_out}"; then
    printf 'skip:parent-resolve-failed\n'
    return 0
  fi
  parent_ref="$(kv_from "${resolve_out}" target)"
  count="$(commit_count_ahead "${branch}" "${parent_ref}")"
  if [[ "${count}" -eq 0 ]]; then
    printf 'noop\n'
    return 0
  fi
  if [[ "${MODE}" == "plan" ]]; then
    printf 'planned:merge:%s\n' "${parent_ref}"
    return 0
  fi
  local merge_args=(merge --no-edit)
  if [[ "${SKIP_HOOKS}" -eq 1 ]]; then
    merge_args+=(--no-verify)
  fi
  if ! git -C "${wt}" "${merge_args[@]}" "${parent_ref}" >&2; then
    printf 'conflict:merge\n'
    return 1
  fi
  if [[ -n "$(git -C "${wt}" diff --name-only --diff-filter=U 2>/dev/null)" ]]; then
    printf 'conflict:merge\n'
    return 1
  fi
  printf 'ok:merge\n'
  return 0
}

do_push_branch() {
  local branch="$1"
  local wt="$2"
  if [[ "${DO_PUSH}" -eq 0 || "${MODE}" != "apply" ]]; then
    return 0
  fi
  local upstream
  upstream="$(branch_upstream_ref "${branch}")"
  if [[ -z "${upstream}" ]]; then
    return 0
  fi
  if ! git -C "${wt}" push; then
    printf 'error:push-failed\n'
    return 1
  fi
  return 0
}

is_unmerged_candidate() {
  local branch="$1"
  local origin_base="origin/${BASE_BRANCH}"
  is_protected_branch "${branch}" && return 1
  if git merge-base --is-ancestor "${branch}" "${origin_base}" 2>/dev/null; then
    return 1
  fi
  return 0
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --plan)
      MODE="plan"
      shift
      ;;
    --apply)
      MODE="apply"
      shift
      ;;
    --base)
      [[ $# -ge 2 ]] || fail_with "usage" "missing value for --base" "$(usage)"
      BASE_BRANCH="$2"
      shift 2
      ;;
    --target)
      [[ $# -ge 2 ]] || fail_with "usage" "missing value for --target" "$(usage)"
      FORCE_TARGET="$2"
      shift 2
      ;;
    --push)
      DO_PUSH=1
      shift
      ;;
    --skip-hooks)
      SKIP_HOOKS=1
      shift
      ;;
    --skip-validation)
      SKIP_VALIDATION=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      fail_with "usage" "unknown argument: $1" "$(usage)"
      ;;
  esac
done

[[ -n "${MODE}" ]] || fail_with "usage" "require --plan or --apply" "$(usage)"

if ! REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"; then
  fail_with "not_repo" "not inside a git work tree" "cd to a repository root."
fi
cd "${REPO_ROOT}"

if ! auto_detect_base; then
  fail_with "no_base" "could not detect base (no origin/master or origin/main)" "Pass --base <name>."
fi

if [[ "${SKIP_VALIDATION}" -eq 0 && "${MODE}" == "apply" ]]; then
  if [[ -n "$(git status --porcelain 2>/dev/null)" ]]; then
    fail_with "dirty_tree" "primary worktree is dirty" \
      "Commit, stash, or discard before --apply (or operate per-branch in linked worktrees)."
  fi
fi

if [[ "${SKIP_VALIDATION}" -eq 0 ]]; then
  log "fetch origin --prune"
  git fetch origin --prune
fi

origin_base="origin/${BASE_BRANCH}"
if ! git show-ref --verify --quiet "refs/remotes/${origin_base}" 2>/dev/null; then
  fail_with "no_origin_base" "missing ${origin_base}" "Fetch origin or pass --base."
fi

ok_count=0
skip_count=0
noop_count=0
conflict_branch=""
conflict_wt=""
conflict_action=""

while IFS= read -r branch; do
  [[ -z "${branch}" ]] && continue
  is_unmerged_candidate "${branch}" || continue

  wt_result="$(operate_worktree_for_branch "${branch}")"
  case "${wt_result}" in
    skip:*)
      IFS=':' read -r _tag reason wt_path <<< "${wt_result}"
      emit_branch_row "${branch}" "none" "skipped" "${reason}" "${wt_path:-}"
      skip_count=$((skip_count + 1))
      continue
      ;;
    ok:*)
      wt_path="${wt_result#ok:}"
      ;;
    *)
      emit_branch_row "${branch}" "none" "error" "internal:bad-wt-result"
      continue
      ;;
  esac

  actions_taken=""
  branch_status="ok"

  pull_result="$(do_pull_if_ahead "${branch}" "${wt_path}" || true)"
  case "${pull_result}" in
    conflict:pull)
      emit_branch_row "${branch}" "pull" "conflict" "merge-conflict-on-pull" "${wt_path}"
      conflict_branch="${branch}"
      conflict_wt="${wt_path}"
      conflict_action="pull"
      printf 'status=conflict\n'
      printf 'base=%s\n' "${BASE_BRANCH}"
      printf 'conflict_branch=%s\n' "${conflict_branch}"
      printf 'worktree=%s\n' "${conflict_wt}"
      exit 2
      ;;
    planned:pull:*)
      actions_taken="pull"
      ;;
    ok:pull)
      actions_taken="pull"
      ;;
    noop)
      ;;
    *)
      ;;
  esac

  merge_result="$(do_merge_parent_if_ahead "${branch}" "${wt_path}" || true)"
  case "${merge_result}" in
    conflict:merge)
      emit_branch_row "${branch}" "merge-parent" "conflict" "merge-conflict-on-parent" "${wt_path}"
      conflict_branch="${branch}"
      conflict_wt="${wt_path}"
      conflict_action="merge"
      printf 'status=conflict\n'
      printf 'base=%s\n' "${BASE_BRANCH}"
      printf 'conflict_branch=%s\n' "${conflict_branch}"
      printf 'worktree=%s\n' "${conflict_wt}"
      exit 2
      ;;
    skip:parent-resolve-failed)
      emit_branch_row "${branch}" "${actions_taken:-none}" "skipped" "parent-resolve-failed" "${wt_path}"
      skip_count=$((skip_count + 1))
      continue
      ;;
    planned:merge:*)
      if [[ -n "${actions_taken}" ]]; then
        actions_taken="${actions_taken},merge-parent"
      else
        actions_taken="merge-parent"
      fi
      ;;
    ok:merge)
      if [[ -n "${actions_taken}" ]]; then
        actions_taken="${actions_taken},merge-parent"
      else
        actions_taken="merge-parent"
      fi
      ;;
    noop)
      ;;
    *)
      ;;
  esac

  if [[ -z "${actions_taken}" ]]; then
    emit_branch_row "${branch}" "none" "ok" "already-up-to-date" "${wt_path}"
    noop_count=$((noop_count + 1))
    continue
  fi

  if [[ "${MODE}" == "apply" && "${DO_PUSH}" -eq 1 ]]; then
    push_result="$(do_push_branch "${branch}" "${wt_path}" || true)"
    if [[ "${push_result}" == "error:push-failed" ]]; then
      emit_branch_row "${branch}" "${actions_taken}" "error" "push-failed" "${wt_path}"
      skip_count=$((skip_count + 1))
      continue
    fi
    actions_taken="${actions_taken},push"
  fi

  emit_branch_row "${branch}" "${actions_taken}" "ok" "" "${wt_path}"
  ok_count=$((ok_count + 1))
done < <(git for-each-ref --format='%(refname:short)' refs/heads/)

printf 'status=ok\n'
printf 'base=%s\n' "${BASE_BRANCH}"
printf 'mode=%s\n' "${MODE}"
printf 'updated_count=%s\n' "${ok_count}"
printf 'skipped_count=%s\n' "${skip_count}"
printf 'noop_count=%s\n' "${noop_count}"
exit 0