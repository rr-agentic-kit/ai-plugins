# Adhoc mode (urgent or unplanned)

**Audience:** `rr-builder` when `payload.mode: adhoc`. Thin wrap over [feature.md](feature.md): same procedure, same gates, same hard stop at task-validate. This file has only what differs.

| [feature.md](feature.md) | Adhoc |
|--------------------------|-------|
| Purpose for **rr-planner**: `--feature` | `--adhoc` |
| `payload.feature` | `payload.adhoc` |
| `feature_id` | `adhoc_id` |
| Resume with `--feature --task {id}` | `--adhoc --task {id}` |
| Pace: normal | Finish in this session when nothing blocks |

Urgent does not mean fewer gates: a planner that comes back `blocked` stops this mode as well.
