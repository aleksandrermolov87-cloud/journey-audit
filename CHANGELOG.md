# Changelog

## 1.3.0 — 2026-12-29

- New skill `journey-flow` and agent `journey-flow-auditor` for audits with screens. It follows the user's actions from screen to screen and finds extra steps, duplicate screens, data asked twice, stacked layers, loops, dead ends and buttons that lead elsewhere than they promise.
- The same agent runs again after the verdict as a guard: fixes that lengthen the path without a reason go back to the verdict with a shorter option.
- The verdict decides how every gap is closed (`goals[].resolve`): merge, a state of an existing screen, or, with a reason, a new screen.
- Script command `flow`: screens, taps and fields on the main path, duplicates, repeats, layers, dead ends; now against after the fixes.
- Report page: "Path length" block with the action on every arrow; gap cards name the decision.
- **Changed contract:** with `screens.json` the `findings` command now expects `flow/findings.json` and `flow/flow.json`. Audits without screens work as before.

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
