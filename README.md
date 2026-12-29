# journey-audit — customer journey map (CJM) audit skills for AI agents

**Find what an AI-generated customer journey gets wrong — logic gaps, missed edge cases, hidden cognitive load — and get prioritized fixes with specs.**

[![test](https://github.com/aleksandrermolov87-cloud/journey-audit/actions/workflows/test.yml/badge.svg)](https://github.com/aleksandrermolov87-cloud/journey-audit/actions/workflows/test.yml)
![license](https://img.shields.io/badge/license-MIT-blue)
![skills](https://img.shields.io/badge/agent%20skills-7-5b4bd6)
![agents](https://img.shields.io/badge/subagents-6-1f9d55)
![languages](https://img.shields.io/badge/lang-EN%20%7C%20RU-orange)

> Русская версия: [README.ru.md](README.ru.md)

AI drafts journeys that look finished: every step succeeds, the user understands everything on the first try, external systems always answer. A person who knows the product sees three kinds of gaps. `journey-audit` checks each of them with its own auditor agent, in parallel, and a verdict agent turns the findings into **priorities, measurable goals and implementation-ready specs**.

![Architecture](docs/assets/architecture.svg)

## Contents

- [What you get](#what-you-get)
- [Install](#install)
- [Use](#use)
- [Screens and Figma](#screens-and-figma)
- [Skills and agents](#skills-and-agents)
- [Example](#example)
- [How it stays honest](#how-it-stays-honest)
- [Docs](#docs)
- [FAQ](#faq)

## What you get

| Auditor | Looks for | Methods |
|---|---|---|
| **CJM logic** | Steps that contradict the brief, failures without a way out, emotions without causes, a map that drifts from the live product, owner-vision coverage | 20 structural checks, emotion curve, service-blueprint layers, mature-map review |
| **Edge cases** | Interruption and return, wrong data, other roles, external failures, service boundaries, value not delivered, accessibility | 14 edge-case axes, flow checklists, synthetic personas (two-stage, unprimed), alternative and adjacent journeys |
| **Cognitive load** | Steps that demand more decisions, memory and attention than the job needs; likely exit points | Load index with open weights, Keystroke-Level Model, fatigue, 3 persona profiles, Nielsen and Krug heuristics |
| **Path across screens** — only when there are screens | Extra steps, duplicate screens, data asked twice, sheets over sheets, loops, buttons that lead elsewhere than they promise | Flow map of every action, inheritance table, checks F1–F8; path length counted by a script |
| **Components** — only when you give a design system | Wrong component or variant, missing states, detached layers, components the system does not have | Five checks D1–D5; every finding names the rule and the replacement |
| **Verdict** | What to fix first and what "fixed" means | Merge and conflict rules, P0–P2, goals with metrics, specs with Given/When/Then, TO BE journey, usability test plan |

Outputs, all in one work folder:

- `verdict/verdict.md` — Ready / Ready with conditions / Rework / Redesign, with P0–P2 goals;
- `verdict/specs/G-NN.md` — one spec per P0/P1 goal: problem, metric, TO BE fragment, states, UI copy, acceptance criteria, analytics events, test cases;
- `verdict/backlog.json` — the same for trackers and scripts;
- `report/index.html` — when the input has screens, see [Screens and Figma](#screens-and-figma);
- family reports with the emotion curve, load tables, branches and persona results.

## Install

### Claude Code plugin

Seven skills + six agent types:

```text
/plugin marketplace add aleksandrermolov87-cloud/journey-audit
/plugin install journey-audit@journey-audit
```

### Codex plugin

Seven skills:

```bash
codex plugin marketplace add aleksandrermolov87-cloud/journey-audit
codex plugin add journey-audit@journey-audit
```

Optional — the six agent types as Codex custom agents (without them the orchestrator spawns `default` subagents with the same briefs):

```bash
mkdir -p ~/.codex/agents
cp ~/.codex/plugins/cache/journey-audit/journey-audit/*/codex/agents/*.toml ~/.codex/agents/
```

Restart Codex after installing. In Codex the skills appear as `journey-audit:journey-audit`, `journey-audit:journey-cjm` and so on.

### Other agents

Skills only, with the open skills CLI:

```bash
npx skills add aleksandrermolov87-cloud/journey-audit
```

Or manually — clone and copy the seven skill folders into your agent's skills directory:

```bash
git clone https://github.com/aleksandrermolov87-cloud/journey-audit.git
cp -r journey-audit/skills/* ~/.claude/skills/
```

The skills follow the open Agent Skills format (`SKILL.md` with YAML frontmatter), so any agent that loads skills from a folder can use them. Agents without skill support can follow [AGENTS.md](AGENTS.md). Requirements: Python 3.8+ for the helper script, nothing else.

## Use

Ask in plain words, in English or Russian:

```text
Audit the customer journey in docs/onboarding-cjm.md.
My vision: setup takes one sitting; we never ask for data we already have.
```

```text
What edge cases did we miss in this checkout flow? Run 4 personas through the prototype at https://staging.example.com
```

```text
Проверь CJM в docs/onboarding-cjm.md: логика, краевые сценарии, нагрузка. Дай приоритеты и спеки.
```

Modes: full audit (default), quick (no personas, no expanded branches), one family only, or verdict only when findings already exist.

## Screens and Figma

```text
Look at the screens: https://www.figma.com/design/…?node-id=10-1
Our design system: https://www.figma.com/design/… (or a docs URL, Storybook, code)
```

Give a Figma link, images or a prototype, and the result is a page, published as a private artifact where the agent can do it:

- screens in journey order, each with a link to its Figma section, frame and layer;
- **problems** outlined on the screenshots;
- **gaps** — placeholders where the journey needs a screen or state nobody drew;
- **mismatches** — the screen contradicts the journey, a neighbouring screen or the design system;
- **path length** — the main path as a chain of screens and actions, now and after the fixes;
- a component table "in the mock-up → in the system" when you give a design system.

**The audit must not make the path longer.** A list of gaps easily turns into a list of new screens. So after the verdict the flow auditor walks the path with all fixes and returns those that add screens, taps or layers without a reason. The order is fixed: remove, merge, a state of an existing screen, and only then a new screen. Confirmations of irreversible actions and consents stay.

The design system is the teacher for components only: it does not judge the logic of the journey, and a component mismatch is P2 at most unless it blocks a step.

Figma screenshots need a Figma connector or MCP server in your agent. Without it, export the frames as PNG. For confidential mock-ups ask for a local file: the page is built as one HTML file that makes no network requests.

## Skills and agents

| Skill | Role | Call it directly when you want |
|---|---|---|
| [`journey-audit`](skills/journey-audit/SKILL.md) | Orchestrator: frame, normalize, launch, assemble | A full audit |
| [`journey-cjm`](skills/journey-cjm/SKILL.md) | CJM logic family | Only the logic of the map |
| [`journey-edge`](skills/journey-edge/SKILL.md) | Edge-case scenarios family | Only missed scenarios, personas |
| [`journey-load`](skills/journey-load/SKILL.md) | Cognitive load family | Only load, AS IS vs TO BE |
| [`journey-flow`](skills/journey-flow/SKILL.md) | Path across screens, guard on fixes | Only extra steps, duplicates and transitions |
| [`journey-ds`](skills/journey-ds/SKILL.md) | Components against the design system | Only a component check |
| [`journey-verdict`](skills/journey-verdict/SKILL.md) | Verdict, priorities, specs | Priorities and specs from existing findings |

Agents: `journey-cjm-auditor`, `journey-edge-auditor`, `journey-load-auditor`, `journey-flow-auditor`, `journey-ds-auditor`, `journey-verdict` — Markdown definitions for Claude Code in [`agents/`](agents), TOML definitions for Codex in [`codex/agents/`](codex/agents). Both are thin wrappers over the shared briefs in [`skills/journey-audit/agents/`](skills/journey-audit/agents).

Every skill ships in English (`SKILL.md`, `references/`) and Russian (`SKILL.ru.md`, `references/ru/`). The agent answers in the user's language.

## Example

[`examples/card-reissue`](examples/card-reissue) — an AI-drafted journey "reissue a lost debit card" in a mobile bank, audited end to end: input map, normalized JSON, three family reports, verdict, specs.

Result: **Rework** — 37 findings merged into 3 P0 and 5 P1 goals. The headline: the job says "keep paying today", and no step of the AI-drafted journey lets the user pay for the 5–7 days until the new card arrives. Read the [one-page summary](examples/card-reissue/audit/journey-audit-card-reissue.md) or the [verdict](examples/card-reissue/audit/verdict/verdict.md).

[`examples/card-reissue-screens`](examples/card-reissue-screens) — the same story with seven mock-ups and a small design system (in Russian): outlined problems, gaps, component table.

```bash
python3 skills/journey-audit/scripts/journey_check.py check examples/card-reissue/journey.json
python3 skills/journey-audit/scripts/journey_check.py load  examples/card-reissue/journey.json --persona-tech low --persona-patience low
```

![Emotion and load curve](docs/assets/example-curve.svg)

## How it stays honest

- **Evidence classes never mix.** Every finding is `provided`, `absent`, `interpretation`, `synthetic`, `hypothesis` or `unknown`. Synthetic personas and the load model produce hypotheses, not facts.
- **No invented screens.** What the input does not show stays `unknown`.
- **Independent auditors.** They never read each other's findings before the verdict.
- **Useful friction stays.** Confirmations of irreversible actions, consent and legal or safety steps are made faster, never removed.
- **Value failures are named.** If the service does not do the job, the verdict sets a business goal, not a UI tweak.
- **Owner decisions stay with the owner.** Service boundaries, legal, medical and financial frames are listed as options.

## Docs

- [Visual guide](docs/GUIDE.md) · [Визуальная инструкция](docs/GUIDE.ru.md)
- [journey.json format](skills/journey-audit/references/journey-format.md)
- [Screens, Figma and the report page](skills/journey-audit/references/screens.md)
- [Findings contract](skills/journey-audit/references/findings-contract.md)
- [Research behind the methods](skills/journey-audit/references/methods.md)

## FAQ

**Does it replace user research?** No. It tells you what to test and with whom; every P0 resting on a hypothesis comes with a validation task.

**Can it audit a journey written by a human?** Yes. The checks are the same; AI-generated journeys simply fail them more often.

**What inputs work?** A CJM table, a document, a user flow, Figma mock-ups, screenshots, a prototype URL, front-end code — or any combination.

**Does the browser mode submit forms?** No. It reads pages and stops before any submit, payment or sign-up.

**Can I tune the load model?** Yes. Weights are documented in [`cognitive-load.md`](skills/journey-load/references/cognitive-load.md) and live in one function of the script.

## Contributing

Issues and pull requests are welcome: new edge-case axes, flow checklists for other domains, translations, script improvements. Run `python3 -m unittest discover -s tests` before sending a change.

## License

[MIT](LICENSE)

---

**Keywords:** customer journey map audit · CJM review · user journey validation · user flow audit · UX audit · heuristic evaluation · edge cases and unhappy paths · cognitive load · Keystroke-Level Model · service blueprint · synthetic users · persona testing · usability test plan · acceptance criteria · product specs · AI-generated UX review · agent skills · subagents
