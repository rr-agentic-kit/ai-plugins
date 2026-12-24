---
owner: rr-planner
slice_id: slice-001
track: "0.1"
docs: "0.1.7"
requirement_ids: [PRD-3.1, PRD-3.2]
---

# Brief: slice-001

## Goal

Buyers can pay without an account. **Done when:** a guest order reaches the warehouse. **Horizon:** B2.

## Task map

| id | title | depends_on | kind | horizon |
|----|-------|------------|------|---------|
| 1 | Flag and shell for checkout | [] | foundation | B1 |
| 2 | Guest pays for one item | [1] | ui | B1 |
| 3 | Guest orders get a receipt | [2] | other | B2 |
