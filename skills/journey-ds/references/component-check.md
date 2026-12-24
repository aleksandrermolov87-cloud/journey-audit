# Component check

## 1. Learn the system

Read the source before looking at the screens; otherwise you will fit the rules to what is drawn.

| Source | How to read |
|---|---|
| Figma library | Figma tools: list the libraries of the file, search the system for each component the journey needs, take a screenshot of the component and read its variants and description |
| Documentation or Storybook URL | Browser or fetch, read only: the component index first, then the pages you need |
| Code or tokens | Component names, props, variants, token files. Read only |
| PDF, images | Read the pages with components; quote the page number |

Write a short table into `report_md`: component · what it is for · variants · states · rule · where it is written. Only what this journey needs, not the whole system.

## 2. Inventory

For every screen in `screens.json` list the components: buttons, fields, selectors, dialogs, statuses, notifications, navigation, list rows, cards. Note the variant and the box in frame pixels. With Figma, take component and variant names from the layer data, not from the look.

## 3. Compare

| Check | Question | `status` |
|---|---|---|
| D1 | Is this the component the system prescribes for the job? (a dialog for a choice the system gives to a sheet, a chip as a button) | `wrong-component` |
| D2 | Is the variant right? (Primary for a destructive action, a small size where the system asks for a large one) | `wrong-variant` |
| D3 | Do the states the journey needs exist? (error, loading, disabled, empty) — take the need from `failure`, `wait_s` and `fields` in journey.json: every input needs an error state. A missing state of a component is yours; a whole missing screen belongs to the edge family | `missing-state` |
| D4 | Is it an instance of the library component, or a detached or hand-drawn copy? Are colours, type and spacing tokens? | `detached` · `token` |
| D5 | Is there such a component in the system at all? | `not-in-system` |

One cause is one finding: the same wrong button on five screens is one finding with five entries in `screens`.

## 4. Write the finding

The finding has to teach: a designer who has not read the system should know what to take and why.

```json
{
  "id": "DS-01", "family": "ds", "check": "D2", "kind": "mismatch", "severity": "medium",
  "steps": ["s3"], "screens": [{"id": "dialog", "box": [16, 540, 358, 48], "node_id": "12:40"}],
  "title": "Permanent block uses the Primary button",
  "detail": "Both options look the same, the irreversible one is not marked",
  "evidence_class": "provided", "evidence_ref": "Design system, Button → Danger",
  "fix_hint": "Replace with Button / Danger, size L",
  "confidence": "high", "root_cause": "component-mismatch",
  "component": {
    "name": "Block permanently button", "status": "wrong-variant",
    "in_design": "Button / Primary", "in_system": "Button / Danger",
    "rule": "Danger is for actions that cannot be undone",
    "url": "https://…/button#danger", "system_image": "ds/img/button-danger.png"
  }
}
```

`rule` is a paraphrase of the system's rule, not your opinion. If the system shows the component but gives no rule, leave `rule` out and use `evidence_class: "interpretation"`.

`root_cause`: if the component is only a symptom of a cause another family would name too (`internal-language`, `unknown-wait`), use that label so the verdict can merge them; otherwise `component-mismatch`.

Two rules of the system contradict each other — do not choose: describe both in `report_md` as a question to the system owner and report only what breaks both.

A documented exception wins: if the system or the team's notes allow the deviation, it is not a finding.
