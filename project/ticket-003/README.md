# Ticket 003: Adopt wellmanifest/new-project v0.20.180 native governance

- **ID**: ticket-003
- **Owner**: agent:antigravity / algitex-adopt-v020179-20261220
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

Refs #5 (PLF-001 / programme PLF-012 PLF-029).

Adopt the published immutable `wellmanifest/new-project` `v0.20.180` native
governance baseline (`efcef82f2e32d8347ab738f8706d1364265af3c1`) on `semcod/algitex`,
preserving existing project configuration, historical `ticket-001` / `ticket-002`
records, and the verified terminal noncanonical checkout. Includes amended
prerequisite bindings for `pyproject.toml` (`[tool.wellmanifest]` and pytest plugin),
`Dockerfile` base digest pin, and `docker-compose.yml` immutable external digests /
local build omission.

## Acceptance criteria

- [x] AC-01: Install published `wellmanifest/new-project` `0.20.180` baseline and
  exact ignore/prerequisite projections without mutating unrelated files.
- [ ] AC-02: Pass `./project/governance-check.sh` and publish via
  independent protected PR review.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 72/100 |
| Complexity | L |
| Estimated effort | 220 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
