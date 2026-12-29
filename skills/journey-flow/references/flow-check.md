# Checking the flow

## 1. The map: `<work>/flow/flow.json`

The path exactly as drawn, faults included. Do not repair it here.

```json
{
  "start": "home", "goal": "receipt", "reaches_goal": true,
  "known": ["holder-name"],
  "screens": [
    {"id": "home", "layer": "page", "job": "overview",
     "actions": [{"id": "open-card", "label": "Card tile", "to": "card", "basis": "journey"}]},
    {"id": "dialog", "layer": "sheet", "over": "card", "job": "choose-block-type",
     "actions": [{"id": "forever", "label": "Forever", "to": "blocked", "basis": "journey", "asks": []}]}
  ],
  "path": [{"screen": "home", "action": "open-card"}, {"screen": "card", "action": "block"}, {"screen": "receipt"}]
}
```

| Field | Meaning |
|---|---|
| `goal` | Screen where the user's job is done; `null` if no drawn screen does it. Then `reaches_goal` is `false` |
| `known` | Keys of data the service already has at the start, when the input says so |
| `layer`, `over` | `page` · `sheet` · `dialog`; a sheet or dialog names the screen below it |
| `job` | Short key of what the user gets done here. **Same job — same key**, even if the screens look different: this is how duplicates are found |
| `state_of` | The same screen with changed data or status (loading, error, success, home after the order): the user would say "I am on the same screen". It does not count as one more screen, and coming back to it is not a loop |
| `actions[].to` | Screen id, `unknown`, or `exit` (leaves the service). List every visible action that matters for the journey, not only the main one; a list of similar rows can be one action |
| `actions[].label` | Text of the button or a short name, up to 40 characters: it stands on the arrow of the page |
| `actions[].asks` | Keys of data the user types or picks **before** the tap. The same thing has the same key on every screen |
| `actions[].taps` | Default 1; `0` for a step the system makes by itself |
| `actions[].basis` | `prototype` (a link in the mock-up) · `journey` (the map says so) · `inferred` (from the label only) |
| `path` | The main path, step by step; the last entry has no action |

Every screen of `screens.json` must be on the map, and no other. Titles, labels and text are in the user's language, keys in English.

```bash
python3 <Script> flow <work>
```

prints: `screens` (screen changes on the main path), `states` (changes of state without a new screen), `actions` (taps plus fields), `unknown` targets on the whole map, `inferred` transitions on the main path, `duplicates`, `repeats`, `stacked`, `dead_ends`, `revisits`, `shortcut` (a shorter route already drawn; not computed while `goal` is `null`). Each of these is a candidate, not a finding: look at the screens and decide.

## 2. Inheritance table

Before the checks, write a row for every transition of the main path. It goes into `report_md`.

| Transition | Already done and known | The user expects | The next screen gives | Lost or repeated |
|---|---|---|---|---|

Read it downwards: a decision made on row 2 must still hold on row 6.

## 3. Checks

| Code | Check | Typical sign |
|---|---|---|
| F1 | Every screen on the path decides or tells something the next one needs | A screen with one "Continue" button |
| F2 | One job — one screen | Two screens with the same `job`; a summary repeated on two screens |
| F3 | Nothing done before is lost or asked again: choices, data, sums, status | An address typed twice; "Permanent" chosen, but the next screen asks for the type |
| F4 | One layer at most over a page | A dialog over a sheet, a sheet opening a sheet |
| F5 | Every screen has a way on and a way back; no circles | The path returns to a screen passed earlier without a result |
| F6 | The action leads where its label promises, under the same name | "Order a new card" opens "Reissue" |
| F7 | One main route to one result | Two entries that end in different places or do the same differently |
| F8 | The path is the shortest sufficient one | A drawn `shortcut`; the owner promises one tap, the path takes three |

**A review step before paying or another irreversible action** is useful friction, but it need not be a separate screen. Merge it only if everything being confirmed (what, price, date, address) stays visible next to the final button; otherwise keep the screen.

**Evidence:** `provided` when the finding rests on what both screens show, even if the transition between them is `inferred`; say in `detail` that the transition is assumed. If the finding is about the transition itself, use `interpretation`.

Severity by consequence: the user cannot get further or decides on a false basis — `critical` or `high`; extra work or doubt — `medium`; naming — `low`.

`fix_hint` names the move from the main rule: remove, merge with which screen, state of which screen. When proposing removal, `detail` or `fix_hint` says what is lost. A missing screen is a gap: leave it to logic and edge cases unless it breaks the transition itself (F5).

## 4. Guard: `<work>/flow/after.json`

Question: **does the path with all proposed fixes stay as short and clear as it can be?** You check the verdict's fixes, not the mock-ups again.

1. Read the goals, their `resolve` decisions and specs. Build the path a user walks when all P0–P2 goals are done, exactly as the verdict wrote them, without your own shorter options. System windows outside the product count too: if the spec gives no number of taps, take the minimum and mark the action `inferred`. Same format as `flow.json`, plus:

| Field | Meaning |
|---|---|
| new entries in `screens` | need `title` and either `state_of` or `why_new` (why a state is not enough) |
| `removed` | `[{"screen", "goal", "lost"}]` — every drawn screen that disappears and what the user loses |
| `longer_because` | One or two sentences if the main path has more screens or actions than now, for example a missing step without which the job is not done |
| `status`, `returns` | `pass`, or `return` with `[{"goal": "G-04", "problem": "…", "shorter": "…"}]` |

2. For every goal ask: does it add a screen, a layer, a question, a tap? Could a removal, a merge or a state do the same? Do two goals add the same thing twice?
3. Run the script. It compares both maps and lists reasons to return. `shortcut` may be a route that skips a step the job needs; then it is no reason to return. Correct your map only where it describes the fixes wrongly; never bend it to pass. If the fix itself is longer, return it.
4. `return` names the goal and a concrete shorter option. Returning without one is not allowed. If you see no shorter option, say why in `longer_because` and pass. Specs that contradict each other are returned as well, with the version that keeps the path shorter.

Branches (errors, a found card) lengthen only their own route, but must not stack layers, ask again or duplicate a screen.
