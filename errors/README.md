# Error Catalog (`ALGITEX`)

This directory contains the governed `wellmanifest/logs` error catalog and diagnostic runbook index for `semcod/algitex`.

- Standard: [`wellmanifest/logs`](https://github.com/wellmanifest/logs)
- Process-Oriented Architecture plan: [`.governance/poa.json`](../.governance/poa.json)

## Registered Diagnostic Categories

| Code | Severity | Scope | Remediation |
| --- | --- | --- | --- |
| `ALGITEX-RUNTIME-001` | `ERROR` | CLI / proxy execution | Verify local configuration, dependencies, and optional backend connectivity before retrying. |
| `ALGITEX-GOV-001` | `ERROR` | Governance / standards gate | Run `./project/governance-check.sh --actor ci` and `wellman check` from a clean ticket worktree. |
