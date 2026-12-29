# Ticket 007: Add read-only DockURI v1 catalog and live conformance tests for algitex

- **ID**: ticket-007
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29

## Goal and scope

Add a closed, pure DockURI v1 catalog (`src/dockuri.json`) exposing six existing
Algitex pure functions (`classify_message`, `normalise_model_name`, `strip_code_fences`,
`sanitize_constant_name`, `validate_python`, and `extract_first_int`) with zero-skip
Python 3.10+-compatible live conformance tests (`tests/test_dockuri_manifest.py`).

No existing runtime modules, CLI entrypoints, or execution authorities are changed.

## Acceptance criteria

- [x] AC-1: `src/dockuri.json` declares `wellmanifest.dockuri/manifest/v1`, `authority: "catalog_only_no_execution_grant"`, `grants_execution_authority: false`, closed `inputSchema` objects, and only `pure` effects.
- [x] AC-2: All six `runtimeRef` entries resolve under `src/algitex/` and execute live positive and negative conformance checks with zero skips.
- [ ] AC-3: `pytest`, `ruff`, `./project/governance-check.sh`, `wellman check`, and CoTutorial `fleet-check` pass, and independent Validator approves and merges the PR.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
