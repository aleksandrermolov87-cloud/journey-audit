# Changelog

## 1.2.1 — 2026-12-24

- Descriptions of four skills and four agents are quoted: `Russian: …` made their front matter invalid YAML, so strict parsers (Codex) could skip them.
- CI parses the front matter of every skill and agent.

## 1.2.0 — 2026-12-24

- Screens in the input (Figma, images, prototype): `screens.json` with links to Figma sections, frames and layers, and a report page `report/index.html` ready to publish as an artifact, set in Styrene (if installed, or embedded with `--font-dir`; Manrope otherwise), screens in phone and browser frames. Problems are outlined on screenshots, missing screens stand as placeholders, mismatches are marked separately.
- New skill `journey-ds` and agent `journey-ds-auditor`: components against the design system the user gives. A component mismatch is P2 at most unless it blocks a step.
- Findings contract: `kind`, `screens`, `gap`, `component`, `blocks_journey`. Audits without screens work as before.
- Script commands `screens` and `page` (`--inline` for one local file without network requests).
- Example `examples/card-reissue-screens`.

## 1.1.0 — 2026-10-28

- Codex plugin: `.codex-plugin/plugin.json` with a store card, repo marketplace `.agents/plugins/marketplace.json`, `agents/openai.yaml` for every skill, icon and logo.
- Codex custom agents: `codex/agents/*.toml` for the three auditors and the verdict agent.
- Claude Code plugin and marketplace pass `claude plugin validate --strict`.
- Script and briefs are found through symlinked and cached plugin installs (`find -L`).

## 1.0.0 — 2026-10-28

- Orchestrator skill `journey-audit` with four agent briefs and a shared findings contract.
- Family skills: `journey-cjm` (CJM logic), `journey-edge` (edge-case scenarios), `journey-load` (simulated cognitive load), `journey-verdict` (priorities, goals, specs).
- Helper script `journey_check.py`: check, load, vision, curve, findings, merge, render; English and Russian output.
- Plugin manifest and marketplace entry with four agent types.
- English and Russian instructions, visual guide, worked example `examples/card-reissue`.
