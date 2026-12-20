# Ticket 004: Expose bounded AlgItEx microtask status and workflow planning in PL/EN via ApiFit

- **ID**: ticket-004
- **Owner**: agent:antigravity / algitex-plf015-apifit-nl-20261220
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

Refs #19 (programme `PLF-012` stage A1 / `PLF-015`, following native prerequisite #5 PR #20 at `7f5bd94af09682d6f891c8a4d357c781486da42f`).

Expose a bounded, read-only ApiFit + native PL/EN registry and preview/execute
bridge for AlgItEx project status, ticket list/board, and microtask
classification and workflow planning (`ContextSlicer`, `classify_todo_file`,
`group_tasks_by_file`, `Project.status`, `Tickets`), keeping `microtask run` and
execution flows outside the read-only profile.

## Acceptance criteria

- [x] AC-01: Publish read-only `wellmanifest.api-registry/v1` registry and strict
  full-string PL/EN matcher (`preview` with `executed: false` and `execute` for
  read-only status/classify/plan) in `src/algitex/apifit_nl.py`, wired into
  `algitex api-registry` and `algitex nl` plus typed `--todo`/`--tier`/`--model`
  and `--path` flags on CLI read subcommands.
- [x] AC-02: Verify native fallback and real `apifit.ask` / `apifit.context.ask_context`
  parity, rejection of compound/ambiguous/execution/injection inputs, symlink
  guards, existing `tests/test_cli.py`, `./project/governance-check.sh`, and
  worktree overlap guard.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
