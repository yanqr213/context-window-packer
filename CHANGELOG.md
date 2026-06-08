# Changelog

## 0.3.0 - 2026-06-09

- Added `--format bundle` to export selected files as a standard JSON context bundle.
- Bundle output includes selected file contents plus metadata for budget, warnings, and safety findings.
- Added tests and CI smoke coverage for context bundle generation.
- Expanded Chinese and English README docs with bundle workflows and `prompt-context-gate` integration.

## 0.2.0 - 2026-06-08

- Added `--format agent` to generate a compact Agent Context Pack.
- Agent packs include copy order, token budget, selected-file summaries, safety notes, over-budget file hints, and a prompt starter for coding agents.
- Added report and CLI tests for agent pack output.
- Expanded Chinese and English README docs with agent pack workflows.
- Added CI smoke coverage for agent pack generation.

## 0.1.0 - 2026-06-08

- Initial local release.
- Added offline directory and manifest scanning.
- Added allow and deny path rules, generated directory filtering, file weighting, budget selection, near-duplicate suppression, summaries, secret and PII findings, Markdown and JSON reports, and `--check` mode.
- Added unit tests, examples, CI workflow, and project documentation.
