---
name: journey-audit
description: Audit a customer journey map (CJM), user flow, service scenario or its screens (Figma mock-ups, screenshots, prototype) with parallel auditors — CJM logic, edge cases, simulated cognitive load, the path across screens and, when a design system is given, its components — plus a verdict with priorities P0–P2, goals with metrics and fix specs. For screens it builds a report page (artifact) with links to Figma sections, screenshots with outlined problems, gaps and mismatches. Use when the user asks to review, audit or validate a CJM, user journey, onboarding or checkout flow, to look at screens or mock-ups; asks "what did we miss", "find edge cases", "where will users drop off", "estimate cognitive load", "run synthetic users", "what should we fix first", "write specs to fix the flow". Russian — «проверь CJM», «аудит клиентского пути», «посмотри экраны», «проверь макеты в Figma», «краевые сценарии», «когнитивная нагрузка», «что чинить первым».
license: MIT
metadata:
  version: "1.3.0"
  family: journey-audit
  languages: "en, ru"
---

# Journey audit — orchestrator

> Русская версия инструкций: `SKILL.ru.md`. Answer in the user's language.

A journey written by AI is usually smooth: every step succeeds, the user understands everything on the first try, external systems always answer. A person who knows the product sees three kinds of gaps — **logic**, **coverage**, **load**. Each kind is checked by its own family of methods in its own agent, so auditors do not anchor on each other and run in parallel. When the user gives screens, the flow auditor follows the actions from screen to screen and protects the shortest clear path; with a design system one more auditor checks the components. The verdict agent turns all findings into decisions, and the flow auditor then checks that those decisions do not make the path longer.

```
                 ┌─ journey-cjm-auditor   (skill journey-cjm)   ─┐
journey.json ──► ├─ journey-edge-auditor  (skill journey-edge)  ─┤──► journey-verdict ──► verdict.md + specs/
  frame.md       ├─ journey-load-auditor  (skill journey-load)  ─┤     (skill journey-verdict)
screens.json     ├─ journey-flow-auditor  (skill journey-flow)  ─┤         ▲         │
                 └─ journey-ds-auditor    (skill journey-ds)    ─┘   return │         ▼
                    flow: with screens                            journey-flow-auditor (guard)
                    ds: with a design system                                │ pass
                                                                  screens given: report page
```

You (the orchestrator) prepare the input, launch the agents, validate their output and present the result. You do not write findings yourself: stepping into an auditor's work breaks its independence.

## Step 0. Frame and version

1. Check the input version: `git log -1 -- <file>` or file dates; look for a newer copy in other branches. Report the commit date, not the checkout time.
2. Write `frame.md` (5–8 lines): one main persona (others as a list), JTBD, trigger, scenario, success criterion from the user's side, device and context, source of the journey (AI / human / code), list of inputs with paths.
3. Owner's vision. If there is none, ask for 3–5 items in one message. If you cannot ask, reconstruct it from goal sections of the document and set `origin` on each item.

| Input | What to do |
|---|---|
| CJM as text or table (md, docx, Notion, Figma, screenshot) | Normalize to JSON |
| Prototype or live URL | Pass to the edge auditor for browser mode |
| Front-end code | Paths to routes, error states, copy — into `frame.md` |
| Figma mock-ups, images of screens, "look at the screens" | Collect screens, links and screenshots by `references/screens.md` → `screens.json`. The result is a report page |
| Design system (Figma library, docs, Storybook, code) | `design_system` in `screens.json`; launches the component auditor. Teaches components only. Do not demand it: offer it in one line when there are screens |
| Test runs, analytics | Paths into `frame.md`: auditors take evidence from there |

## Step 1. Normalize

Convert the journey to `journey.json` following `references/journey-format.md`: one action per step, response, emotion with a reason, `src` and `evidence` kept apart, failure and recovery, `load`, branches. List everything you had to invent in `frame.md` → "Invented during normalization".

Locate the script once and validate the file before handing it out:

```bash
JC=$(find -L ~/.claude ~/.codex ~/.agents . -maxdepth 9 -path '*journey-audit/scripts/journey_check.py' 2>/dev/null | head -1)
python3 "$JC" check <work>/journey.json
```

If the script fails or reports L00 (duplicate ids), fix the JSON. Auditors share this file and never change it.

With screens, also run `python3 "$JC" screens <work>` and fix every error before the launch.

## Step 2. Auditors in parallel

Work folder `<work>` — next to the source or where the user said. Create `cjm/`, `edge/`, `load/`, `verdict/` inside, `flow/` when there are screens, and `ds/` when a design system is given.

Launch the agents **in one message**: always three, with screens also `journey-flow-auditor` (`Run: audit`), with a design system also `journey-ds-auditor`. Use agent types `journey-cjm-auditor`, `journey-edge-auditor`, `journey-load-auditor`, `journey-flow-auditor`, `journey-ds-auditor` when available (Claude Code plugin, or Codex with `codex/agents/*.toml` copied to `~/.codex/agents/`); otherwise a general-purpose subagent (`default` / `worker` in Codex). Every prompt carries the same parameter block:

```
Brief: <this skill dir>/agents/<cjm|edge|load|flow|ds>-auditor.md
Script: <path in $JC>
Work folder: <work>
Input: <work>/journey.json, <work>/frame.md
Screens: <work>/screens.json | no
Source: <path>
Mode: full | quick
Language: en | ru
Personas: yes (N) | no          ← edge only
Browser: URL | no               ← edge only
Design system: <name, link or path>   ← ds only
Run: audit | guard              ← flow only
```

Each auditor writes `<family>/findings.json` (contract: `references/findings-contract.md`, the report goes into the `report_md` field) and returns 3–5 lines.

When all of them are back, validate and expand the reports:

```bash
python3 "$JC" findings <work>
python3 "$JC" render <work>
```

If an auditor has contract errors, send them back to that auditor and do not pass its file to the verdict. If an auditor returned its report as text (the environment blocked file creation), save it to `<family>/report.md` yourself.

**No subagents in your environment** (some coding agents): run the auditors one after another yourself, each from a clean context — read only its brief and its family skill, and do not reread previous families' findings until the verdict.

## Step 3. Verdict

Launch `journey-verdict` (or a general-purpose agent with `Brief: <this skill dir>/agents/verdict.md`) with the same work folder and script. It reads every `findings.json`, `journey.json`, `frame.md` and writes `verdict/verdict.json` (markdown in the `files` field), `backlog.json`, `merged.json`. Then run `python3 "$JC" render <work>` to get:

- `verdict/verdict.md` — verdict on the journey, priorities P0–P2, goals with metrics, TO BE, validation plan;
- `verdict/specs/G-NN.md` — a spec for every P0 and P1 goal.

**With screens — the guard.** The audit itself can make the journey longer: ten gaps easily become ten new screens. Launch `journey-flow-auditor` once more with `Run: guard`; it writes `flow/after.json`, the path with all fixes. Then:

```bash
python3 "$JC" flow <work>
```

- `guard: pass` — go on to step 4.
- Reasons to return — send them to the verdict agent word for word; it changes `resolve`, the goals and the specs, then run `render` and the guard again. Two rounds at most.
- Still not passed — the disputed point goes to "Owner decisions" with both options. The page shows the path "after fixes" only when the guard has passed. Never edit `after.json` yourself.

## Step 4. Result for the user

**With screens**, build the report page and publish it as an artifact without a separate request — `references/screens.md` → "The page":

```bash
python3 "$JC" page <work>
```

Look at the page before giving it to the user. Confidential mock-ups or real personal data on screenshots: `--inline`, a local file instead of an artifact.

Assemble `journey-audit-<slug>.md` following `references/report-format.md`: frame, summary with numbers, verdict, P0 goals with links to specs, links to family reports. Link instead of retelling.

In chat: link to the page if there is one, the verdict in one line, the path now → after fixes (screens and actions, numbers from the script), 3–5 P0/P1 goals with their metric, file paths, what was not checked.

## Modes

| Request | Run |
|---|---|
| Full audit (default) | Steps 0–4, three auditors and the verdict; with screens also the flow auditor (twice), with a design system the component auditor |
| "Only logic" / "only edge cases" / "only load" | Steps 0–1, one auditor, no verdict — or call the family skill directly: `journey-cjm`, `journey-edge`, `journey-load` |
| "Look at the screens", a Figma link | Full audit with `screens.json`; the result is the report page |
| "Check against the design system" only | Steps 0–1, `journey-ds`, then `page` without a verdict |
| "Is the path too long", "are there duplicate screens" | Steps 0–1, `journey-flow` (`Run: audit`), no verdict |
| "What to fix", findings already exist | Step 3 only |
| Quick look | `Mode: quick` — no personas, no expanded branches |

## Rules that keep the audit honest

- **Evidence classes never mix**: provided, absent, synthetic, interpretation, hypothesis, unknown. One finding — one class.
- **Do not invent screens or transitions.** Unknown stays `unknown`.
- **"Not drawn" is not "does not exist".** A gap means the screen is missing from what was given.
- **A fix must not lengthen the path.** Remove, then merge, then a state of an existing screen; a new screen only with a reason.
- **The design system teaches components only.** It does not decide the logic of the journey; a mismatch is P2 at most unless it blocks a step.
- **Useful friction stays**: confirmation of irreversible actions, consent, medical, legal and financial safeguards.
- **A value failure is not a UI failure.** If the service does not solve the job, a button will not fix it.
- **Register**: facts, numbers, consequences; no evaluative adjectives.
- **Browser**: reading forms is fine, submitting is not (except a test environment with explicit permission). Never pay, sign up on third-party services or type passwords.
- **Privacy**: never copy personal data from inputs into reports; use step ids and paraphrase.

## Files

| File | Contents |
|---|---|
| `references/journey-format.md` | journey.json schema |
| `references/findings-contract.md` | Finding format shared by all agents |
| `references/screens.md` | Screens: Figma, screens.json, outlines, report page |
| `references/report-format.md` | Work folder layout and final report |
| `references/methods.md` | Research the methods rest on |
| `agents/*.md` | Briefs of the six agents |
| `scripts/journey_check.py` | check · load · vision · curve · findings · merge · render · screens · flow · page |
| skill `journey-cjm` | CJM logic family |
| skill `journey-edge` | Secondary and edge-case scenarios family |
| skill `journey-load` | Cognitive load family |
| skill `journey-flow` | Path across screens family, guard on fixes |
| skill `journey-ds` | Components against the design system family |
| skill `journey-verdict` | Verdict, priorities and specs family |
