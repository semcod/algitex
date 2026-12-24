# Ticket 005: chore(governance): add errors/README.md and .governance/poa.json (#22)

- **ID**: ticket-005
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-23

## Goal and scope

Resolve `semcod/algitex#22` (`PLF-016`): add `errors/README.md` (`GOV-LOGS-MISSING`) and `.governance/poa.json` (`GOV-POA-MISSING`) so `wellman check` passes with 0 errors.

## Acceptance criteria

- [x] AC-01: `errors/README.md` documents the governed `wellmanifest/logs` error catalog index for `semcod/algitex`.
- [x] AC-02: `.governance/poa.json` declares the `wellmanifest.poa/v1` verification plan of action.
- [x] AC-03: `wellman check` reports `0 error(s)` and `governance_check.py --actor ci` exits 0 (`GOV-PASS`).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
