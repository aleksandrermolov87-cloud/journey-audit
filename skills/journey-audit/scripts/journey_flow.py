"""Flow map of the screens: path length, duplicates, stacked layers, repeated questions, and the guard on fixes.

Used by journey_check.py (command `flow`) and by the report page. Standard library only.
`flow/flow.json` is the path as drawn, `flow/after.json` the path with the fixes of the verdict.
The agent describes screens and actions; every number is counted here.
"""
import json
import os

LAYERS = ("page", "sheet", "dialog")
BASIS = ("prototype", "journey", "inferred")
OUTSIDE = ("unknown", "exit")  # targets that are not screens
LABEL = 40  # longer labels do not fit on an arrow
RESOLVE = ("state", "merge", "remove", "new-screen")


def load_flow(work, name="flow"):
    path = os.path.join(work, "flow", name + ".json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def by_id(flow):
    return {s.get("id"): s for s in flow.get("screens") or []}


def base(screens, sid):
    """A state belongs to its screen: it is not one more screen."""
    return (screens.get(sid) or {}).get("state_of") or sid


def action_of(screens, step):
    for a in (screens.get(step.get("screen")) or {}).get("actions") or []:
        if a.get("id") == step.get("action"):
            return a
    return None


def cost(action):
    """Touches plus fields. A system step has taps 0."""
    return action.get("taps", 1) + len(action.get("asks") or [])


# ---------------------------------------------------------------- map

def check_map(flow, man, after=False):
    """Errors that make the numbers meaningless."""
    errors, drawn = [], [s["id"] for s in man.get("screens") or [] if s.get("id")]
    items, screens = flow.get("screens") or [], by_id(flow)
    if len(screens) != len(items):
        errors.append("duplicate or missing screen ids")
    gone = {r.get("screen") for r in flow.get("removed") or []} if after else set()
    lost = [x for x in drawn if x not in screens and x not in gone]
    if lost:
        errors.append("screens not mapped: " + ", ".join(lost))
    for sid, s in screens.items():
        if sid not in drawn and not after:
            errors.append("%s is not in screens.json: a missing screen is a gap finding, not a part of the map" % sid)
        if sid not in drawn and not s.get("title"):
            errors.append("%s: missing title" % sid)
        if s.get("layer") not in LAYERS:
            errors.append("%s: layer not in %s" % (sid, LAYERS))
        if s.get("layer") in LAYERS[1:] and s.get("over") not in screens:
            errors.append("%s: a sheet or dialog needs `over`, the screen below it" % sid)
        if not s.get("job"):
            errors.append("%s: missing job (what the user gets done here)" % sid)
        parent = s.get("state_of")
        if parent and (parent == sid or parent not in screens or screens[parent].get("state_of")):
            errors.append("%s: state_of must name a screen that is not a state itself" % sid)
        for a in s.get("actions") or []:
            if a.get("to") not in screens and a.get("to") not in OUTSIDE:
                errors.append("%s.%s: unknown screen %s (use \"unknown\" when the input does not say)" % (
                    sid, a.get("id"), a.get("to")))
            if a.get("basis") not in BASIS:
                errors.append("%s.%s: basis not in %s" % (sid, a.get("id"), BASIS))
            if not a.get("label") or len(a["label"]) > LABEL:
                errors.append("%s.%s: label is required, up to %d characters, as on the button" % (sid, a.get("id"), LABEL))
            taps = a.get("taps", 1)
            if not isinstance(taps, int) or isinstance(taps, bool) or taps < 0:
                errors.append("%s.%s: taps must be a whole number" % (sid, a.get("id")))
        if depth(screens, sid) is None:
            errors.append("%s: layers form a circle" % sid)
    if flow.get("start") not in screens:
        errors.append("start: unknown screen %s" % flow.get("start"))
    if flow.get("goal") is not None and flow["goal"] not in screens:
        errors.append("goal: unknown screen %s" % flow["goal"])
    if not isinstance(flow.get("reaches_goal"), bool):
        errors.append("reaches_goal must be true or false")
    path = flow.get("path") or []
    if not path:
        errors.append("path is empty")
    elif path[0].get("screen") != flow.get("start"):
        errors.append("path must begin at start")
    for i, step in enumerate(path):
        sid = step.get("screen")
        if sid not in screens:
            errors.append("path[%d]: unknown screen %s" % (i, sid))
            continue
        if i == len(path) - 1:
            continue
        a, nxt = action_of(screens, step), path[i + 1].get("screen")
        if a is None:
            errors.append("path[%d]: no action %s on %s" % (i, step.get("action"), sid))
        elif a.get("to") != nxt and a.get("to") != "unknown":
            errors.append("path[%d]: %s leads to %s, not %s" % (i, a["id"], a.get("to"), nxt))
    return errors


def depth(screens, sid):
    """How many layers lie under this one; None when they form a circle."""
    n, seen = 0, set()
    while (screens.get(sid) or {}).get("layer") in LAYERS[1:]:
        if sid in seen:
            return None
        seen.add(sid)
        n, sid = n + 1, screens[sid].get("over")
    return n


def shortcut(flow, screens, walked):
    """A drawn route from start to goal with fewer transitions than the main path, or None."""
    goal = flow.get("goal")
    if goal is None or goal not in walked:
        return None
    routes, seen = [[flow["start"]]], {flow["start"]}
    while routes:
        route = routes.pop(0)
        if route[-1] == goal:
            return route if len(route) < walked.index(goal) + 1 else None
        for a in screens[route[-1]].get("actions") or []:
            if a["to"] in screens and a["to"] not in seen:
                seen.add(a["to"])
                routes.append(route + [a["to"]])
    return None


def measure(flow):
    """Numbers of a valid map."""
    screens = by_id(flow)
    path = flow["path"]
    walked = [p["screen"] for p in path]
    bases = [base(screens, x) for x in walked]
    steps = [(p["screen"], action_of(screens, p)) for p in path[:-1]]
    asked, repeats = {k: None for k in flow.get("known") or []}, []
    for sid, a in steps:
        for key in a.get("asks") or []:
            if key in asked:
                repeats.append({"what": key, "first": asked[key], "again": sid})
            else:
                asked[key] = sid
    jobs = {}
    for sid, s in screens.items():
        jobs.setdefault(s["job"], {}).setdefault(base(screens, sid), sid)
    return {
        "screens": sum(i == 0 or b != bases[i - 1] for i, b in enumerate(bases)),
        "states": sum(b == bases[i - 1] for i, b in enumerate(bases) if i),
        "actions": sum(cost(a) for _, a in steps),
        "unknown": ["%s.%s" % (sid, a.get("id")) for sid, s in screens.items() for a in s.get("actions") or [] if a["to"] == "unknown"],
        "inferred": sum(a["basis"] == "inferred" for _, a in steps),
        "duplicates": [list(x.values()) for x in jobs.values() if len(x) > 1],
        "repeats": repeats,
        "stacked": [sid for sid in screens if depth(screens, sid) > 1],
        "dead_ends": [sid for sid, s in screens.items() if not s.get("actions") and sid != flow.get("goal")],
        "revisits": sorted({x for i, x in enumerate(walked) if x in walked[:i]}),
        "shortcut": shortcut(flow, screens, walked),
    }


# ---------------------------------------------------------------- guard

def check_resolve(backlog, gaps, screens):
    """Every missing screen of a goal has a decision, and a new screen is the last resort."""
    out = []
    for g in backlog.get("goals") or []:
        gid, decided = g.get("id"), set()
        for r in g.get("resolve") or []:
            how = r.get("as")
            decided.update(r.get("for") or [])
            if how not in RESOLVE:
                out.append("%s: `as` not in %s" % (gid, RESOLVE))
            elif how in ("new-screen", "remove") and not r.get("why"):
                out.append("%s: %s needs why" % (gid, how))
            elif how != "new-screen" and r.get("on") not in screens:
                out.append("%s: %s needs `on`, an existing screen" % (gid, how))
        out += ["%s: no decision for gap %s" % (gid, x) for x in g.get("findings") or [] if x in gaps and x not in decided]
    return out


def guard(now, after, old, new, man):
    """Reasons to send the fixes back: they make the path longer or messier without saying why."""
    out = ["%s: %s" % (r.get("goal"), r.get("problem")) for r in after.get("returns") or []]
    if after.get("status") not in ("pass", "return"):
        out.append("status must be pass or return")
    elif after["status"] == "return" and not out:
        out.append("status is return, but returns is empty")
    longer = ["%s %d → %d" % (k, old[k], new[k]) for k in ("screens", "actions") if new[k] > old[k]]
    if longer and not after.get("longer_because"):
        out.append("path got longer (%s) without longer_because" % ", ".join(longer))
    if now["reaches_goal"] and not after["reaches_goal"]:
        out.append("the path no longer reaches the goal")
    drawn = {s.get("id") for s in man.get("screens") or []}
    for sid, s in by_id(after).items():
        if sid not in drawn and not s.get("state_of") and not s.get("why_new"):
            out.append("%s: a new screen needs why_new (why a state of an existing screen is not enough)" % sid)
    for r in after.get("removed") or []:
        if not r.get("lost"):
            out.append("%s: say what is lost when the screen is removed" % r.get("screen"))
    out += ["stacked layers: " + x for x in new["stacked"] if x not in old["stacked"]]
    out += ["dead end: " + x for x in new["dead_ends"] if x not in old["dead_ends"]]
    was = [r["what"] for r in old["repeats"]]
    out += ["asked again: %s on %s" % (r["what"], r["again"]) for r in new["repeats"] if r["what"] not in was]
    out += ["duplicate screens: " + ", ".join(x) for x in new["duplicates"] if x not in old["duplicates"]]
    return out


def report(work, man, backlog, gaps):
    """{"errors", "now", "after", "guard"}; `after` and `guard` are None until the second run."""
    out = {"errors": [], "now": None, "after": None, "guard": None}
    now, after = load_flow(work), load_flow(work, "after")
    if now is None:
        out["errors"].append("no flow/flow.json")
        return out
    out["errors"] += check_map(now, man)
    if after is not None:
        out["errors"] += ["after: " + x for x in check_map(after, man, True)]
    if out["errors"]:
        return out
    out["now"] = measure(now)
    if after is not None:
        out["after"] = measure(after)
        drawn = {s.get("id") for s in man.get("screens") or []}
        out["guard"] = guard(now, after, out["now"], out["after"], man) + check_resolve(backlog, gaps, drawn)
    return out
