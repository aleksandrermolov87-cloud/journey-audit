---
name: journey-flow
description: "Flow audit across screens: follows what the user has already done, what each action leads to and what comes next, and protects the shortest clear path. Finds extra steps, duplicate screens, data or choices asked twice, stacked sheets and dialogs, loops, dead ends and buttons that lead somewhere else than they promise; a second run checks that proposed fixes do not make the path longer. Part of the journey-audit family; usually run by the journey-flow-auditor agent. Call directly when the user asks \"is this flow too long\", \"are there duplicate screens\", \"what happens after this screen\", \"shorten the path\". Russian — «путь слишком длинный», «есть ли дубли экранов», «что идёт после экрана», «сократи путь»."
license: MIT
metadata:
  version: "1.3.0"
  family: journey-audit
---

# Family: flow across screens

> Русская версия: `SKILL.ru.md`, справочник — `references/ru/flow-check.md`.

The family's question: **knowing what the user did before this screen and what they do after it, is this the shortest path that is still clear and safe?**

A screen can look fine on its own and still lengthen the journey, repeat a neighbour, or ask for what is already known. So nothing is judged in isolation here: the unit is the transition, not the screen.

## Two runs

| Run | When | Input | Result |
|---|---|---|---|
| `audit` | With the other auditors | `screens.json`, `screens/*.png`, `journey.json`, `frame.md` | `flow/flow.json` (the path as drawn) and `flow/findings.json` |
| `guard` | After the verdict | The same plus `verdict/backlog.json`, `verdict/verdict.json`, every `findings.json` | `flow/after.json` (the path with the fixes), status `pass` or `return` |

Without screens this family does not run: there are no transitions to follow.

## Method

`references/flow-check.md`: the map format, the inheritance table, checks F1–F8, how to choose the shortest fix, the guard.

## Main rule

A fix must not lengthen the main path. Try in this order and stop at the first that works:

1. **Remove** the step.
2. **Merge** it with a neighbouring screen.
3. **State** of an existing screen: progress, error, success, empty.
4. **New screen** — only with a reason why a state is not enough.

## Boundaries

- **Useful friction stays**: confirmation of irreversible actions, consent, medical, legal and financial safeguards. You may make it faster. Set `useful_friction: true` and never propose to remove it.
- **Fewer taps is not the goal by itself.** Three obvious taps beat one doubtful one. Do not merge two decisions into one overloaded screen; when a merge would do that, say so and keep both.
- **Do not invent transitions.** `to: "unknown"` when neither prototype links, the map nor the label tells where an action leads.
- **Removing is a proposal.** Every proposed removal or merge names what the user loses.
- The numbers come from the script. Never write a path length you counted by hand.
- Do not change mock-ups, `journey.json`, `screens.json` or the verdict's files.
