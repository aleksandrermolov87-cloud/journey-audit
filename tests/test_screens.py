"""Tests for screens.json, screen fields of findings and the report page (standard library only)."""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "journey-audit", "scripts")
SCRIPT = os.path.join(SCRIPTS, "journey_check.py")
sys.path.insert(0, SCRIPTS)
import journey_page as jp  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, encoding="utf-8",
                          env=dict(os.environ, PYTHONIOENCODING="utf-8"))


def png(w, h, shade=200):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    rows = (b"\x00" + bytes([shade]) * w) * h
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


BASE = {"severity": "high", "evidence_class": "interpretation", "confidence": "med"}


class ScreensCase(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.work)
        os.makedirs(os.path.join(self.work, "screens"))
        for name, shade in (("home", 200), ("pay", 100)):
            with open(os.path.join(self.work, "screens", name + ".png"), "wb") as f:
                f.write(png(200, 400, shade))
        self.dump("journey.json", {"title": "T <b>", "steps": [
            {"id": "s1", "actor": "user", "action": "a"}, {"id": "s2", "actor": "user", "action": "b"},
            {"id": "s3", "actor": "user", "action": "c"}]})
        self.man = {
            "source": "figma", "file": {"name": "F", "url": "https://www.figma.com/design/KEY/Name?t=1"},
            "design_system": {"name": "DS", "source": "doc"},
            "sections": [{"id": "sec", "title": "Section", "node_id": "1:2"}],
            "screens": [
                {"id": "home", "section": "sec", "title": "Home", "node_id": "1:3", "image": "screens/home.png",
                 "width": 100, "height": 200, "steps": ["s1"]},
                {"id": "pay", "section": "sec", "title": "Pay", "node_id": "1:4", "image": "screens/pay.png",
                 "width": 100, "height": 200, "steps": ["s2"]}]}
        self.dump("screens.json", self.man)
        self.cjm = dict(BASE, id="CJM-01", family="cjm", check="L16", steps=["s1"], title="Promise <script>alert(1)</script>",
                        kind="mismatch", screens=[{"id": "home", "box": [10, 20, 50, 30], "node_id": "1:9"}])
        self.edge = dict(BASE, id="EDGE-01", family="edge", check="E07", steps=["s2"], title="No error screen", kind="gap",
                         frequency=2, impact=3, gap={"screen": "Payment failed", "after": "pay", "expected": ["retry"]})
        self.load = dict(BASE, id="LOAD-01", family="load", check="C-s2", steps=["s2"], title="Nine options",
                         kind="problem", screens=[{"id": "pay"}])
        self.ds = dict(BASE, id="DS-01", family="ds", check="D2", steps=["s2"], title="Wrong button", kind="mismatch",
                       screens=[{"id": "pay", "box": [0, 150, 100, 40]}],
                       component={"name": "Pay", "status": "wrong-variant", "in_design": "Primary", "in_system": "Danger"})
        self.flow_finding = dict(BASE, id="FLOW-01", family="flow", check="F1", steps=["s1"], title="Extra step",
                                 kind="problem", screens=[{"id": "home"}])
        self.dump("flow/flow.json", {
            "start": "home", "goal": "pay", "reaches_goal": True,
            "screens": [{"id": "home", "layer": "page", "job": "a", "actions": [
                {"id": "open", "label": "Open", "to": "pay", "basis": "journey"}]},
                        {"id": "pay", "layer": "page", "job": "b", "actions": []}],
            "path": [{"screen": "home", "action": "open"}, {"screen": "pay"}]})
        self.save()

    def dump(self, rel, data):
        path = os.path.join(self.work, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

    def save(self):
        for fam in ("cjm", "edge", "load", "ds"):
            self.dump(fam + "/findings.json", {"family": fam, "findings": [getattr(self, fam)]})
        self.dump("flow/findings.json", {"family": "flow", "findings": [self.flow_finding]})

    def page(self, *args):
        res = run("page", self.work, *args)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        name = "screens-report.html" if "--inline" in args else "index.html"
        with open(os.path.join(self.work, "report", name), encoding="utf-8") as f:
            return f.read()


class ManifestTests(ScreensCase):
    def bad(self, text):
        self.dump("screens.json", self.man)
        res = run("screens", self.work)
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn(text, res.stdout)

    def test_valid_manifest_lists_steps_without_a_screen(self):
        res = run("screens", self.work)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("candidates for gaps): s3", res.stdout)

    def test_cropped_picture_is_an_error(self):
        self.man["screens"][0]["height"] = 300
        self.bad("does not match frame")

    def test_picture_outside_work_folder(self):
        self.man["screens"][0]["image"] = "../x.png"
        self.bad("inside the work folder")

    def test_unsafe_link(self):
        self.man["screens"][0]["url"] = "javascript:alert(1)"
        self.bad("url must be https")

    def test_figma_screen_needs_a_link(self):
        del self.man["screens"][0]["node_id"]
        self.bad("no Figma link")

    def test_unknown_step(self):
        self.man["screens"][0]["steps"] = ["zz"]
        self.bad("zz")

    def test_jpeg_size(self):
        path = os.path.join(self.work, "x.jpg")
        with open(path, "wb") as f:
            f.write(b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x0b\x08" + struct.pack(">HH", 844, 390) + b"\x01\x01\x11\x00")
        self.assertEqual(jp.image_size(path), (390, 844))

    def test_node_link_replaces_query(self):
        self.assertEqual(jp.node_link(self.man, "1:3"), "https://www.figma.com/design/KEY/Name?node-id=1-3")
        self.man["file"]["url"] = "https://figma.com.evil.io/design/KEY"
        self.assertEqual(jp.node_link(self.man, "1:3"), "")


class FindingTests(ScreensCase):
    def rejects(self, text):
        self.save()
        res = run("findings", self.work)
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn(text, res.stdout)

    def test_contract_ok(self):
        res = run("findings", self.work)
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_kind_is_required_with_screens(self):
        del self.cjm["kind"]
        self.rejects("kind not in")

    def test_box_outside_the_frame(self):
        self.cjm["screens"][0]["box"] = [90, 20, 50, 30]
        self.rejects("outside screen home")

    def test_gap_needs_a_place(self):
        del self.edge["gap"]["after"]
        self.rejects("gap.after")

    def test_component_needs_a_replacement(self):
        self.ds["component"]["in_system"] = None
        self.rejects("in_system is required")

    def test_missing_ds_family_is_an_error_only_with_a_design_system(self):
        shutil.rmtree(os.path.join(self.work, "ds"))
        self.assertEqual(run("findings", self.work).returncode, 1)
        del self.man["design_system"]
        self.dump("screens.json", self.man)
        self.assertEqual(run("findings", self.work).returncode, 0)

    def hint(self):
        self.save()
        clusters = json.loads(run("merge", self.work).stdout)["clusters"]
        return [c for c in clusters if c["findings"][0]["id"] == "DS-01"][0]["priority_hint"]

    def test_component_priority(self):
        self.ds["severity"] = "critical"
        self.assertEqual(self.hint(), "P2")
        self.ds["blocks_journey"] = True
        self.assertEqual(self.hint(), "P0")
        self.ds["blocks_journey"] = False
        self.ds["component"].update(status="not-in-system", in_system=None)
        self.assertEqual(self.hint(), "deferred")


class PageTests(ScreensCase):
    def test_folder_page(self):
        text = self.page()
        self.assertIn('href="https://www.figma.com/design/KEY/Name?node-id=1-2"', text)
        self.assertIn("node-id=1-9", text)
        self.assertIn("left:10.000%;top:10.000%;width:50.000%;height:15.000%", text)
        self.assertIn("Not drawn: “Payment failed”", text)
        self.assertTrue(os.path.exists(os.path.join(self.work, "report", "img", "home.png")))
        self.assertNotRegex(text, r"\{\{[A-Z0-9_]+\}\}")

    def test_text_is_escaped(self):
        text = self.page()
        self.assertNotIn("<script>alert(1)", text)
        self.assertIn("&lt;script&gt;alert(1)", text)

    def test_text_that_looks_like_a_placeholder_stays_text(self):
        self.cjm["detail"] = "{{MAIN}}"
        self.save()
        self.assertIn("{{MAIN}}", self.page())

    def test_inline_page_makes_no_requests(self):
        text = self.page("--inline")
        self.assertIn("data:image/png;base64,", text)
        self.assertNotRegex(text, r'(src|<link[^>]*href)="https?:')
        self.assertFalse(os.path.exists(os.path.join(self.work, "report", "img")))

    def test_findings_of_one_goal_share_a_card(self):
        self.load.update(steps=["s1"], screens=[{"id": "home", "box": [1, 1, 5, 5]}], kind="mismatch")
        self.save()
        self.dump("verdict/backlog.json", {"verdict": "Rework", "verdict_reason": "r", "headline": "Main point", "goals": [
            {"id": "G-01", "priority": "P0", "findings": ["CJM-01", "LOAD-01"]}], "keep": ["Confirmation"]})
        text = self.page()
        self.assertEqual(len(re.findall(r'id="f-\d+"', text)), 4)
        self.assertIn("CJM-01 · LOAD-01", text)
        self.assertIn("<h1>Main point</h1>", text)
        self.assertIn("<b class=\"p0\">P0</b> Mismatch", text)
        self.assertIn("<b class=\"p2\">P2</b> Gap", text)  # not a goal, so the verdict keeps it at P2

    def test_russian_page(self):
        self.assertIn("Не нарисовано: «Payment failed»", self.page("--lang", "ru"))

    def test_font_is_embedded_only_on_request(self):
        self.assertNotIn("@font-face", self.page())
        fonts = os.path.join(self.work, "fonts")
        os.makedirs(fonts)
        self.assertNotEqual(run("page", self.work, "--font-dir", fonts).returncode, 0)
        with open(os.path.join(fonts, "Styrene A LC-Regular.otf"), "wb") as f:
            f.write(b"OTTO")
        text = self.page("--font-dir", fonts)
        self.assertIn("@font-face", text)
        self.assertNotIn("fonts.googleapis.com", text)

    def test_device_frames(self):
        self.man["screens"][0].update(width=400, height=200)
        with open(os.path.join(self.work, "screens", "home.png"), "wb") as f:
            f.write(png(400, 200))
        self.dump("screens.json", self.man)
        text = self.page()
        self.assertIn('class="browser"', text)
        self.assertIn('<div class="phone"><div class="shot">', text)

    def test_page_needs_screens(self):
        os.remove(os.path.join(self.work, "screens.json"))
        self.assertNotEqual(run("page", self.work).returncode, 0)


if __name__ == "__main__":
    unittest.main()
