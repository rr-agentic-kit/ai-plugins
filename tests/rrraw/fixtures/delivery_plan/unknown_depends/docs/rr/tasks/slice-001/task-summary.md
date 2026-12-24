---
slice_id: slice-001
track: "0.1"
kernel_path: docs/rr/slices/slice-001/slice.yaml
posture: brownfield
prepare_status: complete
pending_tech: []
---

# Tasks: slice-001

| id | title | depends_on | requirement_ids | status | pr_group | outcome | kind | horizon |
|----|-------|------------|-----------------|--------|----------|---------|------|---------|
| 1 | Flag and shell for checkout | [] | [] | detailed | g1 | unlocks PRD-3.1 | foundation | B1 |
| 2 | Guest pays for one item | [1] | [PRD-3.1] | detailed | g1 | a guest order is stored | ui | B1 |
| 3 | Guest orders get a receipt | [2, 99] | [PRD-3.2] | detailed | g2 | mail \| print | other | B2 |

## PR map (L3)

| pr_group | task_ids | rationale |
|----------|----------|-----------|
| g1 | [1, 2] | nothing to see without the first screen |
| g2 | [3] | |
