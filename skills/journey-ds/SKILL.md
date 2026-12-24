---
name: journey-ds
description: Component audit of mock-ups or live screens against a design system the user provides (Figma library, documentation, Storybook, code or tokens). The design system is the teacher for components only — right component, variant, states, detached layers, tokens — with the rule it is based on and the exact replacement; components missing from the system are reported as such, never invented. Part of the journey-audit family; usually run by the journey-ds-auditor agent when a design system is given. Call directly when the user asks "do these screens follow our design system", "which component should be here", "find detached or custom components". Russian — «проверь по дизайн-системе», «те ли компоненты», «сверь макеты с библиотекой».
license: MIT
metadata:
  version: "1.2.1"
  family: journey-audit
---

# Family: components against the design system

> Русская версия: `SKILL.ru.md`, справочник — `references/ru/component-check.md`.

The family's question: **is every component on the screens the one the design system prescribes for this job, in the right variant and with the states it needs?**

The design system is the teacher **for components only**. It does not judge the logic of the journey, missing scenarios or load, and a screen that follows it perfectly can still fail the user. If you notice something on those axes, write one line under "Hand over to other families".

## Input

`screens.json` (field `design_system`: `name`, `source`, `url`), `screens/*.png`, `journey.json`, `frame.md`. Without a design system this family does not run: do not compare screens with a system you know from memory (Material, Apple HIG and so on) unless the user named it.

## Method

Follow `references/component-check.md`:

1. Learn: read the system first and write down the components this journey needs, with their purpose, variants, states and rules.
2. Inventory: list the components on every screen.
3. Compare: five checks D1–D5.
4. Report: each finding names the rule and the exact replacement.

## Output

`<work>/ds/findings.json` — contract `journey-audit/references/findings-contract.md`, ids `DS-NN`, `kind: "mismatch"`, field `component` required, report in `report_md`. Component pictures from the system, if you can export them: `<work>/ds/img/<name>.png`, path in `component.system_image`.

## Priority

A component mismatch is P2 at most by itself. Set `blocks_journey: true` only when it stops or misleads the user on a named step (a destructive action that looks safe, a field with no way to show an error the journey needs), and describe the consequence. Then it is ranked like any other finding.

## Boundaries

- A component the system does not have is not a mock-up error: `status: "not-in-system"`, `in_system: null`, `severity: "low"`. The owner of the system decides whether to add it.
- Never invent component names, variants or rules. If you could not open a page of the system, it goes to `not_checked`.
- A screenshot does not show whether a layer is detached. Report `detached` only from Figma data or code.
- Do not change the mock-ups or the design system.
