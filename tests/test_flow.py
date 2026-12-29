"""Tests for the flow map: path length, duplicates, layers, repeats and the guard on fixes (standard library only)."""
import copy
import json
import os
import unittest

from test_screens import BASE, ScreensCase, jp, png, run


def act(aid, to, **kw):
    return dict({"id": aid, "label": aid.title(), "to": to, "basis": "journey"}, **kw)


class FlowCase(ScreensCase):
    """home -> pay -> code -> home; `pay` asks for a sum."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.work, "screens", "code.png"), "wb") as f:
            f.write(png(200, 400, 50))
        self.man["screens"].append({"id": "code", "section": "sec", "title": "Code", "node_id": "1:5",
                                    "image": "screens/code.png", "width": 100, "height": 200, "steps": ["s3"]})
        self.dump("screens.json", self.man)
        self.now = {
            "start": "home", "goal": "code", "reaches_goal": True, "known": [],
            "screens": [
                {"id": "home", "layer": "page", "job": "overview", "actions": [act("open", "pay")]},
                {"id": "pay", "layer": "page", "job": "enter-sum", "actions": [act("next", "code", asks=["sum"])]},
                {"id": "code", "layer": "page", "job": "confirm", "actions": []}],
            "path": [{"screen": "home", "action": "open"}, {"screen": "pay", "action": "next"}, {"screen": "code"}]}
        self.dump("flow/flow.json", self.now)
        self.backlog = {"verdict": "Rework", "goals": [
            {"id": "G-01", "priority": "P0", "title": "g", "findings": ["EDGE-01"],
             "resolve": [{"for": ["EDGE-01"], "as": "state", "on": "pay"}]}]}

    def flow(self, code=0):
        self.dump("flow/flow.json", self.now)
        res = run("flow", self.work, "--json")
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        return json.loads(res.stdout)

    def after(self, **kw):
        out = dict(copy.deepcopy(self.now), status="pass", returns=[], **kw)
        out["screens"].append({"id": "pay-failed", "title": "Payment failed", "layer": "page", "job": "retry",
                               "state_of": "pay", "actions": [act("retry", "code")]})
        return out

    def guard(self, after, text=None):
        self.dump("verdict/backlog.json", self.backlog)
        self.dump("flow/after.json", after)
        out = self.flow(1 if text else 0)
        if text:
            self.assertIn(text, " | ".join(out["errors"] + (out["guard"] or [])))
        else:
            self.assertEqual(out["guard"], [])
        return out


class NowTests(FlowCase):
    def test_length_counts_screens_taps_and_fields(self):
        now = self.flow()["now"]
        self.assertEqual((now["screens"], now["actions"]), (3, 3))  # two taps and one field

    def test_system_step_is_not_an_action(self):
        self.now["screens"][0]["actions"][0]["taps"] = 0
        self.assertEqual(self.flow()["now"]["actions"], 2)

    def test_state_of_a_screen_is_not_one_more_screen(self):
        self.now["screens"][2]["state_of"] = "pay"
        now = self.flow()["now"]
        self.assertEqual((now["screens"], now["states"]), (2, 1))  # not hidden: states are counted apart

    def test_same_job_on_two_screens_is_a_duplicate(self):
        self.now["screens"][2]["job"] = "enter-sum"
        self.assertEqual(self.flow()["now"]["duplicates"], [["pay", "code"]])

    def test_state_with_the_job_of_its_screen_is_not_a_duplicate(self):
        self.now["screens"][2].update(job="enter-sum", state_of="pay")
        self.assertEqual(self.flow()["now"]["duplicates"], [])

    def test_data_asked_twice(self):
        self.now["screens"][0]["actions"][0]["asks"] = ["sum"]
        self.assertEqual(self.flow()["now"]["repeats"], [{"what": "sum", "first": "home", "again": "pay"}])

    def test_known_data_asked_again(self):
        self.now["known"] = ["sum"]
        self.assertEqual(self.flow()["now"]["repeats"], [{"what": "sum", "first": None, "again": "pay"}])

    def test_sheet_over_sheet_is_stacked(self):
        self.now["screens"][1].update(layer="sheet", over="home")
        self.assertEqual(self.flow()["now"]["stacked"], [])
        self.now["screens"][2].update(layer="dialog", over="pay")
        self.assertEqual(self.flow()["now"]["stacked"], ["code"])

    def test_loop_and_dead_end(self):
        self.now["screens"][1]["actions"] = [act("back", "home")]
        self.now["path"] = [{"screen": "home", "action": "open"}, {"screen": "pay", "action": "back"}, {"screen": "home"}]
        self.now.update(goal=None, reaches_goal=False)
        now = self.flow()["now"]
        self.assertEqual(now["revisits"], ["home"])
        self.assertEqual(now["dead_ends"], ["code"])

    def test_same_screen_in_a_new_state_is_not_a_loop(self):
        self.now["screens"][2]["state_of"] = "home"
        self.assertEqual(self.flow()["now"]["revisits"], [])

    def test_goal_screen_is_not_a_dead_end(self):
        self.assertEqual(self.flow()["now"]["dead_ends"], [])

    def test_unknown_transition_is_counted_not_guessed(self):
        self.now["screens"][1]["actions"][0]["to"] = "unknown"
        self.now["screens"][0]["actions"].append(act("more", "unknown"))
        self.assertEqual(self.flow()["now"]["unknown"], ["home.more", "pay.next"])

    def test_shorter_route_that_is_already_drawn(self):
        self.assertIsNone(self.flow()["now"]["shortcut"])
        self.now["screens"][0]["actions"].append(act("fast", "code"))
        self.assertEqual(self.flow()["now"]["shortcut"], ["home", "code"])

    def rejects(self, text):
        self.assertIn(text, " | ".join(self.flow(1)["errors"]))

    def test_path_must_follow_the_actions(self):
        self.now["path"][0]["action"] = "nope"
        self.rejects("no action nope on home")

    def test_path_must_land_where_the_action_leads(self):
        self.now["screens"][0]["actions"][0]["to"] = "code"
        self.rejects("open leads to code, not pay")

    def test_every_drawn_screen_is_mapped(self):
        self.now["screens"][0]["actions"].append(act("x", "ghost"))
        self.rejects("unknown screen ghost")
        self.now["screens"].pop()
        self.rejects("not mapped: code")

    def test_overlays_in_a_circle_do_not_hang(self):
        self.now["screens"][1].update(layer="sheet", over="code")
        self.now["screens"][2].update(layer="sheet", over="pay")
        self.rejects("circle")

    def test_label_is_short_as_on_the_button(self):
        self.now["screens"][0]["actions"][0]["label"] = "x" * 41
        self.rejects("label")

    def test_no_map_is_an_error(self):
        os.remove(os.path.join(self.work, "flow", "flow.json"))
        self.assertEqual(run("flow", self.work).returncode, 1)


class GuardTests(FlowCase):
    def test_fix_as_a_state_passes(self):
        out = self.guard(self.after())
        self.assertEqual(out["after"]["screens"], out["now"]["screens"])

    def longer(self, **kw):
        a = self.after()
        a["screens"].append(dict({"id": "sure", "title": "Sure?", "layer": "page", "job": "sure", "new": True,
                                  "actions": [act("yes", "code")]}, **kw))
        a["screens"][1]["actions"][0]["to"] = "sure"
        a["path"] = [{"screen": "home", "action": "open"}, {"screen": "pay", "action": "next"},
                     {"screen": "sure", "action": "yes"}, {"screen": "code"}]
        return a

    def test_longer_path_needs_a_reason(self):
        a = self.longer(why_new="irreversible")
        self.guard(a, "path got longer")
        a["longer_because"] = "The payment cannot be undone"
        self.guard(a)

    def test_new_screen_needs_a_reason(self):
        a = self.longer()
        a["longer_because"] = "x"
        self.guard(a, "why_new")

    def test_fix_must_not_stack_layers(self):
        a = self.after()
        a["screens"][1].update(layer="sheet", over="home")
        a["screens"][-1].update(layer="dialog", over="pay")
        self.guard(a, "stacked layers: pay-failed")

    def test_fix_must_not_ask_twice(self):
        a = self.after()
        a["screens"][0]["actions"][0]["asks"] = ["sum"]
        self.guard(a, "asked again: sum")

    def test_fix_must_not_duplicate_a_screen(self):
        a = self.after()
        a["screens"][-1].update(job="confirm")
        self.guard(a, "duplicate screens: code, pay-failed")

    def test_every_gap_needs_a_decision(self):
        del self.backlog["goals"][0]["resolve"]
        self.guard(self.after(), "G-01: no decision for gap EDGE-01")

    def test_new_screen_decision_needs_a_reason(self):
        self.backlog["goals"][0]["resolve"] = [{"for": ["EDGE-01"], "as": "new-screen"}]
        self.guard(self.after(), "G-01: new-screen needs why")

    def test_removed_screen_names_what_is_lost(self):
        a = self.after()
        a["screens"] = [s for s in a["screens"] if s["id"] != "code"]
        a["screens"][1]["actions"][0]["to"] = "pay-failed"
        a["screens"][-1]["actions"] = []
        a.update(goal="pay-failed", path=[{"screen": "home", "action": "open"}, {"screen": "pay", "action": "next"},
                                          {"screen": "pay-failed"}])
        self.guard(a, "not mapped: code")
        a["removed"] = [{"screen": "code", "goal": "G-01"}]
        self.guard(a, "code: say what is lost")
        a["removed"][0]["lost"] = "nothing: the bank already knows the code"
        self.guard(a)

    def test_agent_can_return_the_fix(self):
        a = self.after()
        a.update(status="return", returns=[{"goal": "G-01", "problem": "extra tap", "shorter": "show it in place"}])
        self.guard(a, "G-01: extra tap")

    def test_fix_must_not_lose_the_goal(self):
        a = self.after()
        a["reaches_goal"] = False
        self.guard(a, "no longer reaches the goal")


class ContractTests(FlowCase):
    def test_flow_family_is_required_with_screens(self):
        os.remove(os.path.join(self.work, "flow", "findings.json"))
        res = run("findings", self.work)
        self.assertEqual(res.returncode, 1)
        self.assertIn("missing flow/findings.json", res.stdout)

    def test_flow_findings_need_a_valid_map(self):
        self.now["path"][0]["action"] = "nope"
        self.dump("flow/flow.json", self.now)
        self.assertIn("no action nope", run("findings", self.work, "--family", "flow").stdout)


class FlowPageTests(FlowCase):
    def test_block_shows_now_and_after(self):
        self.guard(self.after())
        text = self.page()
        self.assertIn('id="flow"', text)
        self.assertIn("Path length", text)
        self.assertIn("After fixes", text)

    def test_arrow_carries_the_action(self):
        self.now["screens"][0]["actions"][0]["label"] = "Pay <now>"
        self.dump("flow/flow.json", self.now)
        self.assertIn("Pay &lt;now&gt;", self.page())

    def test_after_is_hidden_until_the_guard_passes(self):
        a = self.after()
        a["screens"][0]["actions"][0]["asks"] = ["sum"]
        self.guard(a, "asked again")
        self.assertNotIn("After fixes", self.page())

    def test_gap_card_names_the_decision(self):
        self.guard(self.after())
        self.assertIn("A state of “Pay”, not a new screen", self.page())

    def test_russian_numbers_agree(self):
        text = self.page("--lang", "ru")
        self.assertIn("<b>3</b> экрана", text)
        self.assertEqual([jp.plural("ru", n, ("экран", "экрана", "экранов")) for n in (1, 11, 22, 7)],
                         ["экран", "экранов", "экрана", "экранов"])

    def test_page_without_a_map_still_builds(self):
        os.remove(os.path.join(self.work, "flow", "flow.json"))
        self.assertNotIn('id="flow"', self.page())


if __name__ == "__main__":
    unittest.main()
