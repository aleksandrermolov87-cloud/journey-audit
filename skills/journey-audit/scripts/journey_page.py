"""Screens manifest checks and the screens report page for journey-audit.

Used by journey_check.py (commands `screens` and `page`). Standard library only.
Every string that comes from JSON is escaped before it reaches HTML, and only https links are written.
"""
import base64
import hashlib
import html
import json
import os
import re
import shutil
import struct
from urllib.parse import urlsplit

import journey_flow as jf

KINDS = ("problem", "gap", "mismatch")
DS_STATUS = ("wrong-component", "wrong-variant", "missing-state", "detached", "token", "not-in-system")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$")
NODE_RE = re.compile(r"^I?\d+[:-]\d+(;\d+[:-]\d+)*$")
IMAGE_EXT = (".png", ".jpg", ".jpeg")
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
PAGE_LIMIT = 16 * 1024 * 1024
FONT_FAMILY = "Styrene A LC"
FONT_WEIGHTS = (("regular", 400), ("medium", 500), ("bold", 700))
FONT_TYPES = {".otf": "opentype", ".ttf": "truetype", ".woff": "woff", ".woff2": "woff2"}

L = {
    "en": {
        "problem": "Problem", "gap": "Gap", "mismatch": "Mismatch", "all": "All",
        "n_problem": "Problems", "n_gap": "Gaps", "n_mismatch": "Mismatches",
        "p0": "P0: fix before release", "gaps": "gaps: screens or states that do not exist", "mism": "mismatches",
        "title": "Screens audit: {x}", "verdict": "Verdict: {x}.", "checked": "Screens checked: {n}, sections: {m}.",
        "fix": "How to fix:", "effect": "What happens:", "deferred": "Deferred", "strip": "Screens in journey order",
        "filter": "Filter findings by type", "open_section": "Open section", "open_screen": "Open screen",
        "open_layer": "Open layer", "open_ds": "Open design system", "in_figma": " in Figma",
        "no_screen": "This screen is not in the mock-ups. It is shown where the journey needs it.",
        "no_image": "No screenshot", "clean": "No findings on this screen.", "also": "Also on this screen:",
        "screens": "Screens", "elsewhere": "Not tied to a screen", "components": "Components against the design system",
        "in_design": "In the mock-up", "in_system": "In the system", "not_in_system": "No such component",
        "not_in_system_note": "Nothing to compare with. This is not a mock-up error: the design system owner decides whether to add it.",
        "keep": "Keep", "owner": "Owner decides", "not_checked": "Not checked", "missing": "Not drawn: “{x}”",
        "path": "Path length", "path_now": "Now", "path_after": "After fixes", "n_screens": ("screen", "screens"), "n_actions": ("tap or field", "taps and fields"),
        "n_states": ("more state of these screens", "more states of these screens"),
        "path_scope": "Main path, as drawn and with all fixes. Errors and side branches are not counted.",
        "path_scope_now": "Main path as drawn. Errors and side branches are not counted.",
        "no_goal": "The drawn path stops before the user's job is done.", "longer": "Why it is longer:",
        "removed": "Removed: “{x}”. What is lost:", "t_dup": "does the same as “{x}”", "t_repeat": "asks again", "t_stack": "layer over a layer",
        "t_back": "seen before", "t_new": "new", "t_state": "state", "t_auto": "by itself", "t_unknown": "not known where it leads",
        "guess": "Transitions read from button labels, not from a prototype or the map: {n}.",
        "decision": "Decision:", "as_state": "A state of “{x}”, not a new screen", "as_merge": "Goes into “{x}”, not a new screen",
        "as_remove": "“{x}” is not needed", "as_new-screen": "New screen",
        "search": "Screens audit report: mock-ups in journey order, screenshots with outlined problems, placeholders for missing screens, mismatches with the journey and the design system. Findings filter by type.",
    },
    "ru": {
        "problem": "Проблема", "gap": "Пробел", "mismatch": "Несоответствие", "all": "Все",
        "n_problem": "Проблемы", "n_gap": "Пробелы", "n_mismatch": "Несоответствия",
        "p0": "P0: исправить до запуска", "gaps": "пробелы: экранов или состояний нет", "mism": "несоответствия",
        "title": "Аудит экранов: {x}", "verdict": "Вердикт: {x}.", "checked": "Проверено экранов: {n}, секций: {m}.",
        "fix": "Как исправить:", "effect": "К чему приводит:", "deferred": "Отложено", "strip": "Экраны по порядку пути",
        "filter": "Фильтр находок по типу", "open_section": "Открыть секцию", "open_screen": "Открыть экран",
        "open_layer": "Открыть слой", "open_ds": "Открыть дизайн-систему", "in_figma": " в Figma",
        "no_screen": "Экрана нет в макетах. Он показан там, где нужен в пути.",
        "no_image": "Скриншота нет", "clean": "На этом экране находок нет.", "also": "Ещё на этом экране:",
        "screens": "Экраны", "elsewhere": "Без привязки к экрану", "components": "Компоненты по дизайн-системе",
        "in_design": "В макете", "in_system": "В системе", "not_in_system": "Такого компонента нет",
        "not_in_system_note": "Сравнить не с чем. Это не ошибка макета: добавлять ли компонент, решает владелец дизайн-системы.",
        "keep": "Не менять", "owner": "Решает владелец", "not_checked": "Не проверено", "missing": "Не нарисовано: «{x}»",
        "path": "Длина пути", "path_now": "Сейчас", "path_after": "После исправлений", "n_screens": ("экран", "экрана", "экранов"),
        "n_actions": ("касание или поле", "касания и поля", "касаний и полей"),
        "n_states": ("состояние этих экранов", "состояния этих экранов", "состояний этих экранов"),
        "path_scope": "Основной путь: как нарисован и со всеми исправлениями. Ошибки и боковые ветки не считаются.",
        "path_scope_now": "Основной путь, как нарисован. Ошибки и боковые ветки не считаются.",
        "no_goal": "Нарисованный путь обрывается раньше, чем задача человека решена.", "longer": "Почему длиннее:",
        "removed": "Убрано: «{x}». Что теряется:", "t_dup": "повторяет «{x}»", "t_repeat": "спрашивает снова", "t_stack": "слой поверх слоя",
        "t_back": "уже был", "t_new": "новый", "t_state": "состояние", "t_auto": "само", "t_unknown": "куда ведёт, неизвестно",
        "guess": "Переходы, понятые только по подписям кнопок, а не из прототипа или карты пути: {n}.",
        "decision": "Решение:", "as_state": "Состояние экрана «{x}», а не новый экран", "as_merge": "Войдёт в экран «{x}», а не станет новым",
        "as_remove": "Экран «{x}» не нужен", "as_new-screen": "Новый экран",
        "search": "Отчёт аудита экранов: макеты по порядку пути, скриншоты с обведёнными проблемами, пробелы на месте недостающих экранов, несоответствия пути и дизайн-системе. Находки фильтруются по типу.",
    },
}


def plural(lang, n, forms):
    if lang != "ru":
        return forms[n != 1]
    if n % 10 == 1 and n % 100 != 11:
        return forms[0]
    return forms[1] if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else forms[2]


# ---------------------------------------------------------------- manifest

def load_screens(work):
    """screens.json of the work folder, or None when the audit has no screens."""
    path = os.path.join(work, "screens.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def image_size(path):
    """(width, height) of a PNG or JPEG, or None when the file is neither."""
    with open(path, "rb") as f:
        head = f.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) == 24:
            return struct.unpack(">II", head[16:24])
        if head[:2] != b"\xff\xd8":
            return None
        f.seek(2)
        while True:
            b = f.read(1)
            if not b:
                return None
            if b != b"\xff":
                continue
            while b == b"\xff":
                b = f.read(1)
            if not b:
                return None
            code = b[0]
            if code == 0x01 or 0xD0 <= code <= 0xD9:
                continue
            raw = f.read(2)
            if len(raw) < 2:
                return None
            size = struct.unpack(">H", raw)[0]
            if 0xC0 <= code <= 0xCF and code not in (0xC4, 0xC8, 0xCC):
                body = f.read(5)
                if len(body) < 5:
                    return None
                h, w = struct.unpack(">HH", body[1:5])
                return w, h
            f.seek(size - 2, 1)


def inside(work, rel):
    """Absolute path of a file inside the work folder, or None when it escapes the folder."""
    root = os.path.realpath(work)
    path = os.path.realpath(os.path.join(root, str(rel)))
    return path if path.startswith(root + os.sep) else None


def safe_url(url):
    try:
        u = urlsplit(str(url or ""))
    except ValueError:
        return ""
    return str(url) if u.scheme == "https" and u.netloc else ""


def is_figma(url):
    host = (urlsplit(url).hostname or "") if url else ""
    return host == "figma.com" or host.endswith(".figma.com")


def node_link(man, node_id):
    """Link to a Figma node: the file link without its query plus node-id."""
    base = safe_url((man.get("file") or {}).get("url"))
    if not node_id or not is_figma(base) or not NODE_RE.match(str(node_id)):
        return ""
    return base.split("?")[0].split("#")[0] + "?node-id=" + str(node_id).replace(":", "-").replace(";", "%3B")


def link_of(man, item):
    return safe_url(item.get("url")) or node_link(man, item.get("node_id"))


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_screens(work, steps=None):
    """Return (errors, warnings) for screens.json. `steps` maps main-path step ids to their actor."""
    errors, warnings = [], []
    man = load_screens(work)
    if man is None:
        return ["screens.json is missing"], []
    figma = man.get("source") == "figma"
    if man.get("source") not in ("figma", "images", "browser"):
        errors.append("source must be figma, images or browser")
    if figma and not is_figma(safe_url((man.get("file") or {}).get("url"))):
        errors.append("file.url must be an https figma.com link")
    seen, hashes = set(), {}
    sections = man.get("sections") or []
    screens = man.get("screens") or []
    if not screens:
        errors.append("no screens")
    for name, items in (("sections", sections), ("screens", screens)):
        for i, it in enumerate(items):
            where = "%s[%d] %s" % (name, i, it.get("id", "?"))
            if not ID_RE.match(str(it.get("id", ""))):
                errors.append(where + ": id must be latin letters, digits and hyphens")
            if it.get("id") in seen:
                errors.append(where + ": duplicate id")
            seen.add(it.get("id"))
            if not it.get("title"):
                errors.append(where + ": missing title")
            if it.get("url") and not safe_url(it["url"]):
                errors.append(where + ": url must be https")
            if it.get("node_id") and not NODE_RE.match(str(it["node_id"])):
                errors.append(where + ": node_id must look like 12:34")
            if figma and not link_of(man, it):
                errors.append(where + ": no Figma link: give node_id or url")
    sec_ids = {s.get("id") for s in sections}
    covered = set()
    for i, s in enumerate(screens):
        where = "screens[%d] %s" % (i, s.get("id", "?"))
        if s.get("section") and s["section"] not in sec_ids:
            errors.append(where + ": unknown section " + str(s["section"]))
        if not (number(s.get("width")) and number(s.get("height")) and s["width"] > 0 and s["height"] > 0):
            errors.append(where + ": width and height of the frame are required")
            continue
        for x in s.get("steps") or []:
            covered.add(x)
        if not s.get("image"):
            warnings.append(where + ": no screenshot, the page will show only a link")
            continue
        path = inside(work, s["image"])
        if not path or not os.path.isfile(path):
            errors.append(where + ": image not found inside the work folder: " + str(s["image"]))
            continue
        size = image_size(path) if path.lower().endswith(IMAGE_EXT) else None
        if not size or not all(size):
            errors.append(where + ": image must be a PNG or JPEG file")
            continue
        scale = size[0] / s["width"]
        if abs(size[1] - s["height"] * scale) > max(2.0, 0.02 * size[1]):
            errors.append(where + ": image %dx%d does not match frame %gx%g, outlines would be misplaced"
                          % (size[0], size[1], s["width"], s["height"]))
        with open(path, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        if digest in hashes:
            warnings.append(where + ": same picture as " + hashes[digest])
        hashes.setdefault(digest, str(s.get("id")))
    if steps is not None:
        bad = sorted(str(x) for x in covered if x not in steps and "." not in str(x))
        if bad:
            errors.append("steps not found in journey.json: " + ", ".join(bad))
        empty = [x for x, actor in steps.items() if x not in covered and actor == "user"]
        if empty:
            warnings.append("user steps without a screen (candidates for gaps): " + ", ".join(empty))
    ds = man.get("design_system")
    if ds is not None and not (isinstance(ds, dict) and ds.get("name") and ds.get("source")):
        errors.append("design_system needs name and source")
    return errors, warnings


def check_finding(f, fam, man):
    """Contract of the screen fields of one finding. `man` is screens.json or None."""
    out = []
    if fam == "ds":
        c = f.get("component")
        if not isinstance(c, dict) or not c.get("name") or not c.get("in_design"):
            out.append("ds finding needs component.name and component.in_design")
        elif c.get("status") not in DS_STATUS:
            out.append("component.status not in %s" % (DS_STATUS,))
        elif c["status"] != "not-in-system" and not c.get("in_system"):
            out.append("component.in_system is required unless status is not-in-system")
        elif c["status"] == "not-in-system" and c.get("in_system"):
            out.append("component.in_system must be empty when status is not-in-system")
        if f.get("blocks_journey") and not f.get("steps"):
            out.append("blocks_journey needs steps it blocks")
        if f.get("kind") not in (None, "mismatch"):
            out.append("ds findings are always kind mismatch")
    if man is None:
        return out
    kind = f.get("kind") or ("mismatch" if fam == "ds" else None)
    if kind not in KINDS:
        out.append("kind not in %s (required when screens.json exists)" % (KINDS,))
    sizes = {s.get("id"): s for s in man.get("screens") or []}
    refs = f.get("screens")
    if kind == "gap":
        g = f.get("gap")
        if not isinstance(g, dict) or not g.get("screen") or "after" not in g:
            out.append("kind gap needs gap.screen (what is missing) and gap.after (screen id or null)")
        elif g["after"] is not None and g["after"] not in sizes:
            out.append("gap.after: unknown screen %s" % g["after"])
    elif not isinstance(refs, list):
        out.append("screens is required ([] when the finding is not about a screen)")
    for r in refs if isinstance(refs, list) else []:
        s = sizes.get(r.get("id")) if isinstance(r, dict) else None
        if s is None:
            out.append("unknown screen in screens: %s" % (r,))
            continue
        box = r.get("box")
        if box is None:
            continue
        if not (isinstance(box, list) and len(box) == 4 and all(number(v) for v in box) and box[2] > 0 and box[3] > 0):
            out.append("box must be [x, y, width, height] in frame pixels")
        elif number(s.get("width")) and number(s.get("height")) and (
                box[0] < -1 or box[1] < -1 or box[0] + box[2] > s["width"] + 1 or box[1] + box[3] > s["height"] + 1):
            out.append("box %s is outside screen %s (%gx%g): use coordinates relative to the frame"
                       % (box, r["id"], s["width"], s["height"]))
    return out


def font_css(folder):
    """@font-face rules with the user's own font files; the files are never copied into the skill."""
    rules = []
    for style, weight in FONT_WEIGHTS:
        for name in sorted(os.listdir(folder)):
            stem, ext = os.path.splitext(name.lower())
            if stem.startswith("styrene") and stem.endswith("-" + style) and ext in FONT_TYPES:
                with open(os.path.join(folder, name), "rb") as f:
                    data = base64.b64encode(f.read()).decode("ascii")
                rules.append('@font-face{font-family:"%s";font-weight:%d;font-display:swap;src:url(data:font/%s;base64,%s) format("%s")}' % (
                    FONT_FAMILY, weight, ext[1:], data, FONT_TYPES[ext]))
                break
    if not rules:
        raise SystemExit("page: no Styrene files like 'Styrene A LC-Regular.otf' in " + folder)
    return "<style>" + "".join(rules) + "</style>"


# ---------------------------------------------------------------- cards

def not_in_system(f):
    return (f.get("component") or {}).get("status") == "not-in-system"


def build_cards(files, clusters, backlog):
    """One card per problem and place: findings of one goal (or one cluster) on one screen are shown once."""
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    goal_of, hint, cluster = {}, {}, {}
    for g in backlog.get("goals") or []:
        for x in g.get("findings") or []:
            goal_of.setdefault(x, g)
    for c in clusters:
        for x in c["findings"]:
            hint[x["id"]] = c["priority_hint"]
            cluster[x["id"]] = c["cluster"]
    deferred = set(backlog.get("deferred") or [])
    cards = {}
    for fam, doc in files.items():
        for f in doc.get("findings") or []:
            if f.get("useful_friction") and f["id"] not in goal_of:
                continue  # protects the user and nothing to fix: the verdict lists it under "Keep"
            kind = "mismatch" if fam == "ds" else f.get("kind") or "problem"
            refs = [r for r in f.get("screens") or [] if isinstance(r, dict)]
            goal = goal_of.get(f["id"])
            if goal:
                prio = goal.get("priority") or "P2"
            elif f["id"] in deferred:
                prio = "deferred"
            else:
                prio = hint.get(f["id"], "P2")
                if backlog.get("goals") and prio in ("P0", "P1"):
                    prio = "P2"  # the verdict did not make it a goal
            if kind == "gap":
                place = "gap:" + str((f.get("gap") or {}).get("after"))
            else:
                place = refs[0]["id"] if refs else ""
            cause = f["id"] if fam == "ds" else goal.get("id") if goal else cluster.get(f["id"], f["id"])
            key = (cause, kind, place, prio == "deferred")
            card = cards.setdefault(key, {"kind": kind, "prio": prio, "items": [], "ds": fam == "ds"})
            card["prio"] = min(card["prio"], prio)
            card["items"].append(f)
    out = []
    for c in cards.values():
        c["items"].sort(key=lambda f: order.get(f.get("severity"), 9))
        c["lead"] = c["items"][0]
        c["note"] = c["ds"] and not_in_system(c["lead"])
        c["refs"] = []
        for f in c["items"]:
            for r in f.get("screens") or []:
                if isinstance(r, dict) and r not in c["refs"]:
                    c["refs"].append(r)
        out.append(c)
    return out


# ---------------------------------------------------------------- page

class Page:
    def __init__(self, work, man, journey, files, clusters, backlog, lang, inline, font_dir=None, flow=None):
        self.flow = flow
        self.decision = {x: r for g in backlog.get("goals") or [] for r in g.get("resolve") or [] for x in r.get("for") or []}
        self.work, self.man, self.lang, self.inline = work, man, lang, inline
        self.font_dir = font_dir
        self.journey, self.backlog = journey, backlog
        self.w = L[lang]
        self.screens = man.get("screens") or []
        self.size = {s["id"]: s for s in self.screens}
        self.copies = {}
        cards = build_cards(files, clusters, backlog)
        self.notes = [c for c in cards if c["note"]]
        self.later = [c for c in cards if c["prio"] == "deferred" and not c["note"]]
        self.cards = [c for c in cards if c["prio"] != "deferred" and not c["note"]]
        self.order_cards()

    def order_cards(self):
        pos = {s["id"]: i for i, s in enumerate(self.screens)}
        prio = {"P0": 0, "P1": 1, "P2": 2}

        def key(c):
            if c["ds"]:
                return (3, 0, 0, prio.get(c["prio"], 3))
            if c["kind"] == "gap":
                after = (c["lead"].get("gap") or {}).get("after")
                return (0, pos[after], 1, prio.get(c["prio"], 3)) if after in pos else (2, 0, 0, prio.get(c["prio"], 3))
            if c["refs"]:
                return (0, pos.get(c["refs"][0]["id"], 0), 0, prio.get(c["prio"], 3))
            return (2, 0, 0, prio.get(c["prio"], 3))
        self.cards.sort(key=key)
        for i, c in enumerate(self.cards, 1):
            c["n"] = i

    @staticmethod
    def e(v):
        return html.escape(str(v if v is not None else ""), quote=True)

    def src(self, rel, name):
        """Image address for the page; remembers what to copy next to it."""
        path = inside(self.work, rel) if rel else None
        if not path or not os.path.isfile(path) or not path.lower().endswith(IMAGE_EXT):
            return ""
        ext = os.path.splitext(path)[1].lower()
        if self.inline:
            with open(path, "rb") as f:
                data = base64.b64encode(f.read()).decode("ascii")
            return "data:image/%s;base64,%s" % ("png" if ext == ".png" else "jpeg", data)
        self.copies["img/" + name + ext] = path
        return "img/" + name + ext

    def link(self, label, url):
        if not url:
            return ""
        tail = self.w["in_figma"] if is_figma(url) else ""
        return '<a class="open" href="%s" target="_blank" rel="noopener noreferrer">%s%s ↗</a>' % (
            self.e(url), self.e(label), self.e(tail))

    def num(self, c, tag="span"):
        href = ' href="#f-%d"' % c["n"] if tag == "a" else ""
        return '<%s class="n %s"%s>%d</%s>' % (tag, c["kind"], href, c["n"], tag)

    def on(self, sid):
        return [c for c in self.cards if c["kind"] != "gap" and any(r["id"] == sid for r in c["refs"])]

    def shot(self, s):
        src = self.src(s.get("image"), s["id"])
        if not src:
            return self.device(s, '<div class="shot empty"><span>%s</span></div>' % self.e(self.w["no_image"]))
        marks, tags, taken = [], [], []
        shown = 1000.0 if self.wide(s) else 270.0
        view = shown / s["width"]  # tags are placed for the usual width of a screenshot on the page
        for c in self.on(s["id"]):
            for r in c["refs"]:
                b = r.get("box")
                if r["id"] != s["id"] or not b:
                    continue
                x, y = (b[0] + b[2]) * view - 14, b[1] * view - 14
                while any(abs(x - tx) < 27 and abs(y - ty) < 25 for tx, ty in taken) and x > 14:
                    x -= 27
                taken.append((x, y))
                tags.append('<a class="n %s" href="#f-%d" style="left:%.3f%%;top:%.3f%%">%d</a>' % (
                    c["kind"], c["n"], 100.0 * x / shown, 100.0 * y / (s["height"] * view), c["n"]))
                marks.append('<a class="mark %s" href="#f-%d" aria-label="%s %d" style="left:%.3f%%;top:%.3f%%;width:%.3f%%;height:%.3f%%"></a>' % (
                    c["kind"], c["n"], self.e(self.w[c["kind"]]), c["n"], 100.0 * b[0] / s["width"], 100.0 * b[1] / s["height"],
                    100.0 * b[2] / s["width"], 100.0 * b[3] / s["height"]))
        img = '<img src="%s" alt="%s" width="%d" height="%d" loading="lazy">' % (
            self.e(src), self.e(s["title"]), round(s["width"]), round(s["height"]))
        frame = '<div class="shot">%s%s</div>' % (img, "".join(marks + tags))
        if self.long(s):
            frame = '<div class="scroll-y" tabindex="0" role="group" aria-label="%s">%s</div>' % (self.e(s["title"]), frame)
        return self.device(s, frame)

    def device(self, s, inner):
        """Phone body or browser window. No camera island: nothing may cover the evidence."""
        if not self.wide(s):
            return '<div class="phone">%s</div>' % inner
        url = safe_url(s.get("url"))
        name = urlsplit(url).netloc if url and not is_figma(url) else s["title"]
        return '<div class="browser"><div class="bar"><i></i><i></i><i></i><span>%s</span></div>%s</div>' % (self.e(name), inner)

    @staticmethod
    def wide(s):
        return s["width"] > s["height"] * 0.9

    @staticmethod
    def long(s):
        return s["height"] > s["width"] * 2.4

    def crop(self, ref, pad=0.08):
        s, b = self.size.get(ref.get("id")), ref.get("box")
        src = self.src(s.get("image"), s["id"]) if s and b else ""
        if not src:
            return ""
        m = max(8, pad * max(b[2], b[3]))
        x, y = max(0, b[0] - m), max(0, b[1] - m)
        w, h = min(s["width"], b[0] + b[2] + m) - x, min(s["height"], b[1] + b[3] + m) - y
        return ('<div class="crop" style="max-width:%dpx;aspect-ratio:%.4f"><img src="%s" alt="" loading="lazy" '
                'style="width:%.3f%%;left:%.3f%%;top:%.3f%%"></div>') % (
            round(min(w, 520)), w / h, self.e(src), 100.0 * s["width"] / w, -100.0 * x / w, -100.0 * y / h)

    def card(self, c, crop=False):
        f, w = c["lead"], self.w
        out = ['<div class="f %s" id="f-%d" data-k="%s">' % (c["kind"], c["n"], c["kind"]), self.num(c),
               '<p class="tag"><b class="%s">%s</b> %s</p><h4>%s</h4>' % (
                   c["prio"].lower(), self.e(c["prio"]), self.e(w[c["kind"]]), self.e(f.get("title")))]
        if crop and c["refs"]:
            out.append(self.crop(c["refs"][0]))
        if f.get("detail"):
            out.append("<p>%s</p>" % self.e(f["detail"]))
        if f.get("consequence"):
            out.append("<p><b>%s</b> %s</p>" % (self.e(w["effect"]), self.e(f["consequence"])))
        if f.get("fix_hint"):
            out.append("<p><b>%s</b> %s</p>" % (self.e(w["fix"]), self.e(f["fix_hint"])))
        for r in self.decisions(c):
            out.append("<p><b>%s</b> %s</p>" % (self.e(w["decision"]), self.e(r)))
        node = next((r["node_id"] for r in c["refs"] if r.get("node_id")), None)
        layer = self.link(w["open_layer"], node_link(self.man, node))
        ids = " · ".join(self.e(x.get("id")) for x in c["items"])
        out.append('<p class="mute">%s %s</p></div>' % (ids, layer))
        return "".join(out)

    def decisions(self, c):
        out = []
        for f in c["items"]:
            r = self.decision.get(f["id"])
            if not r or "as_" + str(r.get("as")) not in self.w:
                continue
            text = self.w["as_" + r["as"]].format(x=(self.size.get(r.get("on")) or {}).get("title", ""))
            text += ". " + r["why"] if r.get("why") else "."
            if text not in out:
                out.append(text)
        return out

    def route(self, flow, m, label):
        """One path as a chain: screens in boxes, the action the user takes on every arrow."""
        w, screens = self.w, jf.by_id(flow)

        def title(sid):
            return screens.get(sid, {}).get("title") or self.size.get(sid, {}).get("title") or sid
        again = {r["again"] for r in m["repeats"]}
        chain, seen = [], []
        for step in flow["path"]:
            sid, tags = step["screen"], []
            s, home = screens[sid], jf.base(screens, sid)
            for group in m["duplicates"]:
                if sid in group:
                    tags += [("bad", w["t_dup"].format(x=title(x))) for x in group if x != sid]
            if sid in again:
                tags.append(("bad", w["t_repeat"]))
            if sid in m["stacked"]:
                tags.append(("bad", w["t_stack"]))
            if sid in seen:
                tags.append(("", w["t_back"]))
            seen.append(sid)
            if sid not in self.size:
                tags.append(("", w["t_state"] if home != sid else w["t_new"]))
            a = jf.action_of(screens, step)
            arrow = ""
            if a:
                auto = a.get("taps", 1) == 0  # nothing to press
                note = w["t_auto"] if auto else w["t_unknown"] if a["to"] == "unknown" else ""
                arrow = '<span class="go">%s%s</span>' % (
                    "" if auto else self.e(a["label"]), "<i>%s</i>" % self.e(note) if note else "")
            chain.append('<li class="%s"><b>%s</b>%s%s</li>' % (
                "bad" if any(k for k, _ in tags) else "", self.e(title(sid)),
                "".join("<em>%s</em>" % self.e(t) for _, t in tags), arrow))
        return ('<div class="route"><div class="len"><h3>%s</h3>%s%s</div><ol>%s</ol></div>') % (
            self.e(label), "".join("<p><b>%d</b> %s</p>" % (m[k], self.e(plural(self.lang, m[k], w["n_" + k]))) for k in ("screens", "actions")),
            '<p class="mute">+ %d %s</p>' % (m["states"], self.e(plural(self.lang, m["states"], w["n_states"]))) if m["states"] else "",
            "".join(chain))

    def path_block(self):
        """The path now and, once the guard has passed, after the fixes."""
        if not self.flow:
            return ""
        w, now, after, rep = self.w, self.flow["now"], self.flow["after"], self.flow["report"]
        ok = after and rep["guard"] == []
        notes = [] if now["reaches_goal"] else [w["no_goal"]]
        out = [self.route(now, rep["now"], w["path_now"])]
        if ok:
            out.append(self.route(after, rep["after"], w["path_after"]))
            for r in after.get("removed") or []:
                notes.append(w["removed"].format(x=(self.size.get(r["screen"]) or {}).get("title", r["screen"])) + " " + r["lost"])
            if after.get("longer_because"):
                notes.append(w["longer"] + " " + after["longer_because"])
        if rep["now"]["inferred"]:
            notes.append(w["guess"].format(n=rep["now"]["inferred"]))
        return '<section id="flow"><div class="head"><h2>%s</h2><p class="mute">%s</p></div>%s%s</section>' % (
            self.e(w["path"]), self.e(w["path_scope" if ok else "path_scope_now"]), "".join(out),
            '<ul class="notes">%s</ul>' % "".join("<li>%s</li>" % self.e(x) for x in notes) if notes else "")

    def gap_art(self, c):
        g = c["lead"].get("gap") or {}
        names = [g.get("screen")]
        for f in c["items"][1:]:
            other = (f.get("gap") or {}).get("screen")
            if other and other.lower() not in [str(x).lower() for x in names]:
                names.append(other)
        items = "".join("<li>%s</li>" % self.e(x) for x in (g.get("expected") or []) + names[1:])
        return '<div class="phone none"><strong>%s</strong><ul>%s</ul></div>' % (
            self.e(self.w["missing"].format(x=g.get("screen", ""))), items)

    def gaps_after(self, sid):
        return [c for c in self.cards if c["kind"] == "gap" and (c["lead"].get("gap") or {}).get("after") == sid]

    def strip(self):
        out, w = [], self.w
        for s in self.screens:
            src = self.src(s.get("image"), s["id"])
            pic = '<img src="%s" alt="" loading="lazy">' % self.e(src) if src else ""
            out.append('<a href="#s-%s" class="%s"><div class="thumb phone">%s</div><b>%s</b><div class="dots">%s</div></a>' % (
                s["id"], "wide" if self.wide(s) else "", pic, self.e(s["title"]), "".join(self.num(c) for c in self.on(s["id"]))))
            for c in self.gaps_after(s["id"]):
                out.append('<a href="#f-%d"><div class="thumb phone none"><span>%s</span></div><b>%s</b><div class="dots">%s</div></a>' % (
                    c["n"], self.e(w["gap"]), self.e((c["lead"].get("gap") or {}).get("screen")), self.num(c)))
        return "".join(out)

    def screen(self, s):
        w, here = self.w, self.on(s["id"])
        home = [c for c in here if not c["ds"] and c["refs"][0]["id"] == s["id"]]
        also = [c for c in here if c not in home]
        big = self.wide(s) or self.long(s)
        body = ["<h3>%s</h3>" % self.e(s["title"]), self.link(w["open_screen"], link_of(self.man, s))]
        body += [self.card(c, crop=big) for c in home]
        if also:
            body.append('<p class="also">%s %s</p>' % (self.e(w["also"]), " ".join(
                '%s <span>%s</span>' % (self.num(c, "a"), self.e(c["lead"].get("title"))) for c in also)))
        if not here:
            body.append('<p class="mute">%s</p>' % self.e(w["clean"]))
        kinds = " ".join(sorted({c["kind"] for c in here}))
        out = ['<article id="s-%s" class="%s" data-kinds="%s">%s<div>%s</div></article>' % (
            s["id"], "wide" if self.wide(s) else "", kinds, self.shot(s), "".join(body))]
        for c in self.gaps_after(s["id"]):
            out.append('<article data-kinds="gap">%s<div><h3>%s</h3><p class="mute">%s</p>%s</div></article>' % (
                self.gap_art(c), self.e((c["lead"].get("gap") or {}).get("screen")), self.e(w["no_screen"]), self.card(c)))
        return "".join(out)

    def section(self, title, url, screens):
        wide = " one" if any(self.wide(s) for s in screens) else ""
        return '<section><div class="head"><h2>%s</h2>%s</div><div class="grid%s">%s</div></section>' % (
            self.e(title), self.link(self.w["open_section"], url), wide, "".join(self.screen(s) for s in screens))

    def component(self, c):
        w, f = self.w, c["lead"]
        comp = f.get("component") or {}
        left = self.crop(c["refs"][0], 0.04) if c["refs"] else ""
        pic = self.src(comp.get("system_image"), "ds-" + re.sub(r"[^A-Za-z0-9-]", "-", str(f["id"])))
        right = '<img src="%s" alt="" loading="lazy">' % self.e(pic) if pic else ""
        name = comp.get("in_system") or w["not_in_system"]
        rule = '<span class="mute">%s</span>' % self.e(comp["rule"]) if comp.get("rule") else ""
        if c["note"]:
            text = "<div><h3>%s</h3><p>%s</p><p class=\"mute\">%s</p></div>" % (
                self.e(comp.get("name")), self.e(w["not_in_system_note"]), self.e(f["id"]))
        else:
            text = self.card(c)
        return ('<div class="cmp" data-kinds="%s"><div><p class="mute">%s</p><div class="box">%s<b>%s</b></div></div>'
                '<div><p class="mute">%s</p><div class="box">%s<b>%s</b>%s</div></div>%s</div>') % (
            "" if c["note"] else "mismatch", self.e(w["in_design"]), left, self.e(comp.get("in_design")),
            self.e(w["in_system"]), right, self.e(name), rule + self.link(w["open_ds"], safe_url(comp.get("url"))), text)

    def lists(self):
        b = self.backlog
        owner = list(b.get("owner_decisions") or [])
        for g in b.get("goals") or []:
            for x in g.get("owner_decisions") or []:
                if x not in owner:
                    owner.append(x)
        cols = [(self.w["keep"], b.get("keep")), (self.w["owner"], owner), (self.w["not_checked"], b.get("not_checked"))]
        out = "".join("<div><h3>%s</h3><ul>%s</ul></div>" % (self.e(t), "".join("<li>%s</li>" % self.e(x) for x in items))
                      for t, items in cols if items)
        if self.later:
            out += "<details><summary>%s: %d</summary><ul>%s</ul></details>" % (self.e(self.w["deferred"]), len(self.later), "".join(
                "<li>%s <span class=\"mute\">%s</span></li>" % (self.e(c["lead"].get("title")), self.e(c["lead"].get("id"))) for c in self.later))
        return out

    def html(self):
        w, b, e = self.w, self.backlog, self.e
        title = w["title"].format(x=self.journey.get("title") or "")
        count = {k: sum(c["kind"] == k for c in self.cards) for k in KINDS}
        goals = self.backlog.get("goals") or []  # one goal can have several cards, the reader counts fixes
        p0 = sum(x.get("priority") == "P0" for x in goals) if goals else sum(c["prio"] == "P0" for c in self.cards)
        nums = [(p0, w["p0"], ' class="key"'), (count["gap"], w["gaps"], ""), (count["mismatch"], w["mism"], "")]
        sections, main = self.man.get("sections") or [], [self.path_block()]
        for sec in sections:
            mine = [s for s in self.screens if s.get("section") == sec["id"]]
            if mine:
                main.append(self.section(sec["title"], link_of(self.man, sec), mine))
        rest = [s for s in self.screens if s.get("section") not in {x["id"] for x in sections}]
        if rest:
            main.append(self.section(w["screens"], "", rest))
        loose = [c for c in self.cards if not c["ds"] and (
            (c["lead"].get("gap") or {}).get("after") not in self.size if c["kind"] == "gap" else not c["refs"])]
        if loose:
            main.append('<section><h2>%s</h2><div class="loose">%s</div></section>' % (
                e(w["elsewhere"]), "".join(self.card(c) for c in loose)))
        comps = [c for c in self.cards if c["ds"]] + self.notes
        if comps:
            ds = self.man.get("design_system") or {}
            main.append('<section id="components"><div class="head"><h2>%s</h2>%s</div>%s</section>' % (
                e(w["components"]), self.link(w["open_ds"], safe_url(ds.get("url"))), "".join(self.component(c) for c in comps)))
        lead = "<b>%s</b> %s " % (e(w["verdict"].format(x=b["verdict"])), e(b.get("verdict_reason"))) if b.get("verdict") else ""
        lead += e(w["checked"].format(n=len(self.screens), m=len(sections)))
        tabs = [("all", w["all"], len(self.cards))] + [(k, w["n_" + k], count[k]) for k in KINDS]
        with open(os.path.join(ASSETS, "screens-report.html"), encoding="utf-8") as f:
            tpl = f.read()
        font = font_css(self.font_dir) if self.font_dir else "" if self.inline else (
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;700&amp;display=swap">')
        parts = {
            "LANG": self.lang, "TITLE": e(title), "SEARCH": e(w["search"]), "FONT": font, "KICKER": e(title),
            "H1": e(b.get("headline") or self.journey.get("title") or title), "LEAD": lead,
            "NUMS": "".join("<div%s><b>%d</b><span>%s</span></div>" % (cls, n, e(t)) for n, t, cls in nums),
            "STRIP_LABEL": e(w["strip"]), "STRIP": self.strip(), "FILTER_LABEL": e(w["filter"]),
            "TABS": "".join('<button type="button" data-f="%s" aria-pressed="%s">%s %d</button>' % (
                k, "true" if k == "all" else "false", e(t), n) for k, t, n in tabs),
            "MAIN": "".join(main), "LISTS": self.lists(),
        }
        # One pass, so text from findings that looks like a placeholder is never expanded.
        return re.sub(r"\{\{([A-Z0-9_]+)\}\}", lambda m: parts[m.group(1)], tpl)


def write_page(work, man, journey, files, clusters, backlog, lang="en", inline=False, out=None, font_dir=None, flow=None):
    """Write the page and return (path, bytes). Folder mode: report/index.html + report/img/. Inline: one file."""
    page = Page(work, man, journey, files, clusters, backlog, lang, inline, font_dir, flow)
    text = page.html()
    path = out or os.path.join(work, "report", "screens-report.html" if inline else "index.html")
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    if page.copies:
        os.makedirs(os.path.join(folder, "img"), exist_ok=True)
    for rel, src in page.copies.items():
        shutil.copyfile(src, os.path.join(folder, rel))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path, len(text.encode("utf-8")), sorted(page.copies)
