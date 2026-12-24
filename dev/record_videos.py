"""Records the how-to videos of the project page (docs/videos) from the real visual running in dev/harness.html.

    pip install playwright && playwright install chromium      # ffmpeg must be on PATH
    python dev/server.py                                       # in another terminal
    python dev/record_videos.py [intro install configure explore filter] [--lang en|pt]

Each video is recorded twice: wide, and a tall one for phones, so text stays readable.
The videos carry no title bar and no captions. Captions, the current step and the "this part is an
illustration" notice are page text, timed by docs/videos/cues.js, which this script also writes.

The chart is always the real src/visual.ts with sample/sample-data.csv (fictional people). Everything that
imitates Power BI Desktop or Excel is an illustration and the page says so while it is on screen.
Frames are screenshots taken one by one, so the result does not depend on how fast this machine is.
"""
import base64
import json
import pathlib
import re
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "videos"
URL = "http://localhost:8765/dev/harness.html"
# CSS pixels and pixel density. Wide: 1280x576 video. Tall (phones): 800x960 video.
SIZES = {"w": (960, 432, 4 / 3), "m": (400, 480, 2)}
FRAME = 0.05                           # seconds per frame while something moves
# Pacing: the scenes state comfortable timings, these tighten them. A caption never gets less than it takes to read.
PAUSE, MOTION = 0.5, 0.65
MIN_CAPTION, CHARS_PER_SECOND = 2.5, 28

ICON = "data:image/png;base64," + base64.b64encode((ROOT / "assets" / "icon.png").read_bytes()).decode()
ALL = ["EmployeeId", "EmployeeName", "ManagerId", "ManagerName", "Title", "Department", "Color", "ImageUrl"]
# The videos sit straight on the dark page. The chart's background is transparent, and these colours are all
# options of "Format visual"; the toolbar and the +N buttons stay light, as they do on a dark report page.
BG = "#03060b"           # decodes from H.264 as the page's --bg (#03060c)
DARK_FORMAT = {"colors": {"cardFill": {"solid": {"color": "#101b2b"}}, "cardBorder": {"solid": {"color": "#2c4160"}},
                          "textColor": {"solid": {"color": "#eaf2fb"}}},
               "connectors": {"color": {"solid": {"color": "#5d7796"}}}}
# On a phone-sized video the cards are narrower (all of these are options of "Format visual").
TALL_FORMAT = {"card": {"width": 128}, "layout": {"horizontalGap": 8}, "avatar": {"position": "top", "size": 30}}

CSS = """
body{background:#03060b;overflow:hidden;color:#eaf2fb}
/* away from the edges, which the page fades out; the status line is lightened so it reads on the dark page */
.org-tree .toolbar{top:12px;left:12px}
.org-tree .toolbar .status{color:#a9bcd2}
header,#controls,#log{display:none}
#stage{position:absolute;left:0;top:0;margin:0;border:0;background:transparent}   /* the harness paints it white */
.v{font-family:'Segoe UI',Arial,sans-serif;box-sizing:border-box}
.v *{box-sizing:border-box}
#ui{position:fixed;left:0;top:0;width:100%;height:100%;z-index:10;pointer-events:none}
#cur{position:fixed;left:0;top:0;z-index:40;pointer-events:none;width:22px;height:30px}
#ring{position:fixed;z-index:39;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;border:3px solid #0a84ff;background:rgba(10,132,255,.2);display:none;pointer-events:none}
#key{position:fixed;z-index:38;display:none;background:#1f2933;color:#fff;font-size:12px;font-weight:600;border-radius:5px;padding:2px 8px}
.panel{position:absolute;right:0;top:0;width:250px;height:100%;background:#03060b;border-left:1px solid #1c2a3d;padding:14px 18px;font-size:12.5px;color:#eaf2fb;overflow:hidden}
.panel h4{margin:0 0 10px;font-size:14px}
.well{margin-bottom:7px}
.well small{display:block;color:#8fa4bd;margin-bottom:2px}
.slot{min-height:24px;border:1px dashed #2c4160;border-radius:3px;padding:3px 7px;color:#6f859f}
.slot.on{border:1px solid #2c4160;color:#eaf2fb;background:#0c1522}
.slot.new{border:2px solid #3fa4ff;background:#0d2540;color:#fff}
.opt{display:flex;justify-content:space-between;gap:8px;padding:6px 8px;border-bottom:1px solid #1c2a3d}
.opt.new{background:#0d2540;outline:2px solid #3fa4ff;font-weight:600}
table.t{border-collapse:collapse;width:100%;color:#dbe7f5;font-size:11.5px}
table.t th,table.t td{border:1px solid #24344c;padding:3px 6px;text-align:left;white-space:nowrap}
table.t th{background:#0c1522}
/* Power BI Desktop illustration */
.pbi{position:absolute;inset:0;background:#03060b;font-size:12.5px;color:#eaf2fb}
.pbi .ribbon{height:44px;border-bottom:1px solid #1c2a3d;display:flex;gap:26px;align-items:center;padding:0 16px}
.pbi .canvas{position:absolute;left:14px;top:56px;width:486px;bottom:14px;border:1px dashed #24344c;border-radius:4px}
.pbi .vis{position:absolute;left:512px;top:44px;bottom:0;width:232px;border-left:1px solid #1c2a3d;padding:10px}
.pbi .data{position:absolute;left:744px;top:44px;bottom:0;right:0;border-left:1px solid #1c2a3d;padding:10px}
.pbi h4{margin:0 0 9px;font-size:13.5px}
.icons{display:grid;grid-template-columns:repeat(6,30px);gap:4px}
.icons i,.icons img{width:30px;height:30px;border:1px solid #24344c;border-radius:3px;background:#0c1522;display:block}
.icons i::after{content:"";display:block;margin:7px;height:14px;background:linear-gradient(90deg,#4a607c 25%,transparent 25% 40%,#4a607c 40% 65%,transparent 65% 75%,#4a607c 75%)}
.icons img.new{outline:3px solid #3fa4ff;background:#eaf2fb}
#more{display:flex;align-items:center;justify-content:center;font-style:normal;font-weight:700;width:30px;height:30px;border:1px solid #24344c;border-radius:3px;background:#0c1522}
#more::after{content:none}
.menu{position:absolute;left:470px;top:185px;width:262px;background:#0c1522;border:1px solid #2c4160;box-shadow:0 8px 24px rgba(0,0,0,.5);padding:4px 0}
.menu div{padding:8px 14px}
.menu div.hot{background:#123459;font-weight:600}
.dialog{position:absolute;left:250px;top:120px;width:440px;background:#0c1522;border:1px solid #2c4160;box-shadow:0 16px 48px rgba(0,0,0,.6);padding:20px;font-size:13.5px}
.dialog h3{margin:0 0 10px;font-size:17px}
.btns{display:flex;justify-content:flex-end;gap:8px;margin-top:18px}
.btns span{border:1px solid #44597a;padding:6px 18px;border-radius:2px}
.btns span.pri{color:#1a1a1a;background:#f2c811;border-color:#f2c811;font-weight:600}
.field{padding:5px 8px;background:#0c1522;border:1px solid #1c2a3d;margin-bottom:3px}
.chip{position:absolute;padding:5px 10px;background:#0d2540;border:2px solid #3fa4ff;border-radius:3px;box-shadow:0 6px 16px rgba(0,0,0,.2)}
.file{position:absolute;left:230px;top:110px;width:500px;background:#0c1522;border:1px solid #1c2a3d;border-radius:8px;padding:20px 24px}
.file h3{margin:0 0 4px;font-size:18px}
.file p{margin:0 0 14px;color:#8fa4bd}
#asset{border:1px solid #2c4160;border-radius:6px;padding:10px 14px;display:flex;justify-content:space-between;gap:10px;color:#6bbaff;font-weight:600}
#asset span{color:#8fa4bd;font-weight:400;white-space:nowrap}
/* phones */
.m .panel{left:0;top:auto;bottom:0;width:100%;border-left:0;border-top:1px solid #1c2a3d;padding:10px 14px}
.m .wells{display:grid;grid-template-columns:1fr 1fr;gap:0 10px}
.m .pbi{font-size:12px}
.m .pbi .ribbon{gap:12px;padding:0 10px;font-size:11.5px}
.m .pbi .canvas{left:10px;right:10px;width:auto;top:52px;height:120px;bottom:auto}
.m .pbi .vis{left:0;top:180px;width:206px;border-left:0;border-top:1px solid #1c2a3d}
.m .pbi .data{left:206px;top:180px;border-top:1px solid #1c2a3d}
.m .icons{grid-template-columns:repeat(5,30px)}
.m .menu{left:14px;top:250px;width:270px}
.m .dialog{left:20px;top:130px;width:360px}
.m .file{left:16px;top:170px;width:368px;padding:18px}
.m #asset{font-size:12.5px;padding:10px}
"""

CURSOR = ('<svg viewBox="0 0 22 30" width="22" height="30"><path d="M2 2 L2 23 L7.5 18.5 L11.5 27.5 L15.5 25.8 '
          'L11.6 17 L19 17 Z" fill="#fff" stroke="#111" stroke-width="1.8"/></svg>')


class Scene:
    def __init__(self, page, video, lang, size, frames):
        self.page, self.video, self.lang, self.size, self.dir = page, video, lang, size, frames
        self.tall = size == "m"
        self.w, self.h, _ = SIZES[size]
        self.frames, self.cues = [], []
        self.elapsed, self.kind, self.step_index = 0.0, "real", 0
        self.x, self.y = self.w * 0.75, self.h * 0.7
        page.evaluate("""([css, cursor, tall]) => {
            document.head.appendChild(Object.assign(document.createElement('style'), {textContent: css}));
            document.body.classList.toggle('m', tall);
            for (const id of ['ui', 'ring', 'key', 'cur']) {
                const d = document.createElement('div'); d.id = id; d.className = 'v'; document.body.appendChild(d);
            }
            document.getElementById('cur').innerHTML = cursor;
        }""", [CSS, CURSOR, self.tall])
        self.place()

    # ---- basics ------------------------------------------------------------------
    def t(self, en, pt):
        return pt if self.lang == "pt" else en

    def js(self, code, arg=None):
        return self.page.evaluate(code, arg)

    def html(self, ident, value):
        self.js("([i, v]) => document.getElementById(i).innerHTML = v", [ident, value])

    def place(self):
        self.js("""([x, y]) => { const c = document.getElementById('cur');
            c.style.transform = `translate(${x - 2}px, ${y - 2}px)`; }""", [self.x, self.y])

    def pointer(self, visible):
        self.js("v => document.getElementById('cur').style.visibility = v ? 'visible' : 'hidden'", visible)

    def hold(self, seconds, exact=False):
        if seconds > 0.3 and not exact:          # a pause, not a frame of something moving
            seconds *= PAUSE
        path = self.dir / f"{len(self.frames):05d}.png"
        self.page.screenshot(path=str(path))
        self.frames.append((path.name, seconds))
        self.elapsed += seconds

    def badge(self, kind):
        """What is on screen from the next caption on: real, mix, fake, github or anim."""
        self.kind = kind

    def step(self, index):
        """Which of the numbered steps under the video the next captions belong to."""
        self.step_index = index

    def read_out(self):
        """Holds the current frame until the last caption has been up long enough."""
        if not self.cues:
            return
        t, en, pt = self.cues[-1][:3]
        chars = len(re.sub("<[^>]+>", "", max(en, pt, key=len)))
        missing = max(MIN_CAPTION, chars / CHARS_PER_SECOND) - (self.elapsed - t)
        if missing > 0.01:
            self.hold(missing, exact=True)

    def say(self, en, pt, seconds=0.0):
        if self.cues and self.cues[-1][1] == en:     # same caption carries on
            if seconds:
                self.hold(seconds)
            return
        self.read_out()
        self.cues.append([round(self.elapsed, 2), en, pt, self.kind, self.step_index])
        if seconds:
            self.hold(seconds)

    def poster(self):
        """The frame now on screen, without the pointer."""
        self.pointer(False)
        suffix = ".m" if self.tall else ""
        self.page.screenshot(path=str(OUT / f"{self.video}.{self.lang}{suffix}.jpg"), type="jpeg", quality=88)
        self.pointer(True)

    # ---- the real visual ---------------------------------------------------------
    def mount(self, width=None, height=None, fields=ALL, objects=None):
        merged = {}
        for group, values in [*DARK_FORMAT.items(), *(TALL_FORMAT if self.tall else {}).items(), *(objects or {}).items()]:
            merged.setdefault(group, {}).update(values)
        self.js("o => window.harness.mount(o)",
                {"width": width or self.w, "height": height or self.h, "fields": fields, "objects": merged})

    def card(self, person, part="rect"):
        return self.js("""([name, part]) => {
            const g = [...document.querySelectorAll('#stage svg g')].find(
                e => e.querySelector(':scope > title')?.textContent.split('\\n')[0] === name);
            const r = g.querySelector(part === 'toggle' ? ':scope > g.org-toggle' : ':scope > rect').getBoundingClientRect();
            return [r.x + r.width / 2, r.y + r.height / 2];
        }""", [person, part])

    def at(self, selector, text=None):
        return self.js("""([s, t]) => {
            const e = [...document.querySelectorAll(s)].find(x => t === null || x.textContent.trim() === t);
            const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2];
        }""", [selector, text])

    def button(self, label):
        return self.at("#stage .toolbar button", label)

    # ---- pointer -----------------------------------------------------------------
    def move(self, target, seconds=0.7):
        sx, sy = self.x, self.y
        steps = max(1, round(seconds * MOTION / FRAME))
        for i in range(1, steps + 1):
            k = i / steps
            k = k * k * (3 - 2 * k)
            self.x, self.y = sx + (target[0] - sx) * k, sy + (target[1] - sy) * k
            self.page.mouse.move(self.x, self.y)
            self.place()
            self.hold(FRAME)

    def ripple(self):
        self.js("""([x, y]) => { const r = document.getElementById('ring');
            r.style.left = x + 'px'; r.style.top = y + 'px'; r.style.display = 'block'; }""", [self.x, self.y])
        self.hold(0.15)
        self.js("() => document.getElementById('ring').style.display = 'none'")

    def click(self, target, after=1.0, seconds=0.7, ctrl=False):
        self.move(target, seconds)
        if ctrl:
            self.js("""([x, y]) => { const k = document.getElementById('key'); k.textContent = 'Ctrl';
                k.style.left = x + 16 + 'px'; k.style.top = y + 18 + 'px'; k.style.display = 'block'; }""",
                    [self.x, self.y])
            self.page.keyboard.down("Control")
        self.ripple()
        self.page.mouse.down()
        self.page.mouse.up()
        if ctrl:
            self.page.keyboard.up("Control")
        self.page.wait_for_timeout(60)
        self.hold(after)
        self.js("() => document.getElementById('key').style.display = 'none'")

    def zoom(self, at, notches):
        self.move(at, 0.6)
        for _ in range(notches):
            self.page.mouse.wheel(0, -110)
            self.page.wait_for_timeout(60)
            self.hold(0.1)

    def type(self, text, per_key=0.15):
        for ch in text:
            self.page.keyboard.type(ch)
            self.hold(per_key)

    def clear_search(self, after=0.8):
        self.click(self.at("#stage .toolbar input"), after=0.2)
        self.page.keyboard.press("Control+A")
        self.page.keyboard.press("Backspace")
        self.hold(after)


# ------------------------------------------------------------------------- videos

def pbi(s, vis="", canvas="", extra=""):
    icons = "<i></i>" * (14 if s.tall else 17)
    fields = "".join(f'<div class="field" id="f{n}">{n}</div>' for n in ALL)
    ribbon = s.t("<span>File</span><b>Home</b><span>Insert</span><span>Modeling</span><span>View</span>",
                 "<span>Arquivo</span><b>Página Inicial</b><span>Inserir</span><span>Modelagem</span><span>Exibição</span>")
    s.html("ui", f'<div class="pbi"><div class="ribbon">{ribbon}</div><div class="canvas">{canvas}</div>'
                 f'<div class="vis"><h4>{s.t("Visualizations", "Visualizações")}</h4>'
                 f'<div class="icons">{icons}<i id="more">⋯</i>{vis}</div><div id="wells" style="margin-top:14px"></div></div>'
                 f'<div class="data"><h4>{s.t("Data · People", "Dados · Pessoas")}</h4>{fields}</div>{extra}</div>')


def install(s):
    s.badge("github")
    s.html("ui", '<div class="pbi"><div class="file"><h3>Releases · pbi-org-tree</h3>'
                 f'<p>{s.t("Latest version, on GitHub", "Última versão, no GitHub")}</p><div id="asset">OrganogramaByDevEduNunes.pbiviz'
                 '<span>30 KB</span></div></div></div>')
    s.say("Download the <b>.pbiviz</b> file from the project's Releases page on GitHub",
          "Baixe o arquivo <b>.pbiviz</b> na página de Releases do projeto no GitHub", 1.8)
    s.click(s.at("#asset"), after=2.0)

    s.badge("fake")
    s.step(1)
    pbi(s)
    s.say("In Power BI Desktop, open the <b>⋯</b> menu of the Visualizations pane",
          "No Power BI Desktop, abra o menu <b>⋯</b> do painel Visualizações", 2.0)
    s.click(s.at("#more"), after=0.3)
    items = [s.t("Get more visuals", "Obter mais visuais"),
             s.t("Import a visual from a file", "Importar um visual de um arquivo"),
             s.t("Remove a visual", "Remover um visual"),
             s.t("Restore default visuals", "Restaurar visuais padrão")]
    menu = '<div class="menu">' + "".join(f'<div class="{"hot" if i == 1 else ""}">{x}</div>'
                                         for i, x in enumerate(items)) + "</div>"
    pbi(s, extra=menu)
    s.say("Choose <b>Import a visual from a file</b> and pick the downloaded file",
          "Escolha <b>Importar um visual de um arquivo</b> e selecione o arquivo baixado", 1.6)
    s.poster()
    s.click(s.at(".menu div.hot"), after=0.3)

    dialog = (f'<div class="dialog"><h3>{s.t("Caution: import custom visual", "Cuidado: importar visual personalizado")}</h3>'
              f'{s.t("Only import visuals from authors you trust.", "Importe apenas visuais de autores em quem você confia.")}'
              f'<div class="btns"><span class="pri">{s.t("Import", "Importar")}</span><span>{s.t("Cancel", "Cancelar")}</span></div></div>')
    pbi(s, extra=dialog)
    s.say("Power BI asks for confirmation: click <b>Import</b>. Your admin may restrict custom visuals",
          "O Power BI pede confirmação: clique em <b>Importar</b>. O administrador pode restringir visuais", 3.0)
    s.click(s.at(".dialog span.pri"), after=0.3)

    icon = f'<img id="ot" class="new" src="{ICON}">'
    pbi(s, vis=icon)
    s.say("The <b>Org Tree</b> icon appears in the pane. Click it to add the visual to the page",
          "O ícone do <b>Org Tree</b> aparece no painel. Clique nele para adicionar o visual à página", 2.0)
    empty = (f'<div style="padding:{"28px 24px" if s.tall else "130px 40px"};text-align:center;color:#8fa4bd">Add Employee ID and Manager ID '
             '(and, optionally, names) to build the organization chart.</div>')
    s.click(s.at("#ot"), after=0.3)
    pbi(s, vis=icon, canvas=empty)
    wells = {"EmployeeId": "", "ManagerId": ""}

    def draw_wells():
        s.html("wells", "".join(
            f'<div class="well"><small>{label}</small><div id="w{key}" class="slot {"on" if wells[key] else ""}">'
            f'{wells[key] or s.t("Add data fields here", "Adicione campos aqui")}</div></div>'
            for key, label in (("EmployeeId", "Employee ID"), ("ManagerId", "Manager ID"))))

    draw_wells()
    s.step(2)
    s.say("Only two fields are required: <b>Employee ID</b> and <b>Manager ID</b>",
          "Só dois campos são obrigatórios: <b>Employee ID</b> e <b>Manager ID</b>", 2.4)
    for field in ("EmployeeId", "ManagerId"):
        s.move(s.at("#f" + field), 0.6)
        s.ripple()
        start, end = (s.x, s.y), s.at("#w" + field)
        for i in range(1, 11):
            k = i / 10
            s.x, s.y = start[0] + (end[0] - start[0]) * k, start[1] + (end[1] - start[1]) * k
            s.js("""([x, y, t]) => { let c = document.querySelector('.chip');
                if (!c) { c = document.createElement('div'); c.className = 'chip'; document.getElementById('ui').appendChild(c); }
                c.textContent = t; c.style.left = x - 30 + 'px'; c.style.top = y - 46 + 'px'; }""", [s.x, s.y, field])
            s.place()
            s.hold(FRAME)
        s.js("() => document.querySelector('.chip').remove()")
        wells[field] = field
        draw_wells()
        s.hold(1.0)

    s.html("ui", "")
    s.mount(fields=["EmployeeId", "ManagerId"])
    s.badge("real")
    s.say("Done: the chart is built from those two columns. Next: names, details and colors",
          "Pronto: o organograma sai dessas duas colunas. A seguir: nomes, detalhes e cores", 3.6)


def side(s, title, body, height=None):
    size = f' style="height:{height}px"' if height else ""
    s.html("ui", f'<div class="panel"{size}><h4>{title}</h4>{body}</div>')


def configure(s):
    s.pointer(False)
    panel_h = 236
    chart_w, chart_h = (s.w, s.h - panel_h) if s.tall else (s.w - 250, s.h)

    def show(fields, objects=None):
        s.mount(chart_w, chart_h, fields, objects)

    def panel(title, body):
        side(s, title, body, panel_h if s.tall else None)

    def wells(fields, new=()):
        rows = [("Employee ID", ["EmployeeId"]), ("Employee name", ["EmployeeName"]), ("Manager ID", ["ManagerId"]),
                ("Manager name", ["ManagerName"]), ("Card details", ["Title", "Department"]),
                ("Image URL", ["ImageUrl"]), ("Card color", ["Color"])]
        body = ""
        for label, cols in rows:
            have = [c for c in cols if c in fields]
            cls = "new" if any(c in new for c in cols) else "on" if have else ""
            body += f'<div class="well"><small>{label}</small><div class="slot {cls}">{", ".join(have) or "—"}</div></div>'
        panel(s.t("Fields", "Campos"), f'<div class="wells">{body}</div>')

    s.badge("mix")
    fields = ["EmployeeId", "ManagerId"]
    show(fields)
    wells(fields)
    s.say("With only the two required fields, each card shows the ID",
          "Só com os dois campos obrigatórios, cada card mostra o ID", 3.2)
    steps = [
        (["EmployeeName", "ManagerName"], "Add <b>names</b>: they appear on the cards and work in the search",
         "Adicione os <b>nomes</b>: aparecem nos cards e valem na busca", 4.0),
        (["Title", "Department"], "<b>Card details</b>: one extra line per column, such as title and department",
         "<b>Card details</b>: uma linha por coluna, como cargo e área", 4.0),
        (["ImageUrl"], "<b>Image URL</b>: a photo per person. Empty values show initials",
         "<b>Image URL</b>: foto de cada pessoa. Vazio mostra as iniciais", 4.0),
        (["Color"], "<b>Card color</b>: a column with colors like <b>#64C8C8</b> paints each card",
         "<b>Card color</b>: uma coluna com cores como <b>#64C8C8</b> pinta cada card", 2.6),
    ]
    for new, en, pt, seconds in steps:
        fields = fields + new
        s.step(1 if new == ["Color"] else 0)
        show(fields)
        wells(fields, new)
        s.say(en, pt, seconds)

    rows = [("Alice Prado", "#0F4C81"), ("Bruno Lima", "#64C8C8"), ("Carla Souza", "#64C8C8"),
            ("Fabio Alves", "#FDE2E2"), ("Paula Teixeira", "")]
    body = "<table class='t'><tr><th>Name</th><th>Color</th></tr>" + "".join(
        f"<tr><td>{n}</td><td style='background:{c or 'transparent'};color:{'#fff' if c == '#0F4C81' else '#1f2933' if c else '#8fa4bd'}'>{c or s.t('(empty)', '(vazio)')}</td></tr>"
        for n, c in rows) + "</table>"
    panel(s.t("The data behind it", "Os dados por trás"), body)
    s.say("Colors come from your data, and the text contrast adjusts itself. Empty = default",
          "As cores vêm dos seus dados e o contraste do texto se ajusta. Vazio = padrão", 4.6)

    s.step(2)
    objects, shown = {}, []

    def option(label, value, group, key, val, en, pt, seconds=3.6):
        objects.setdefault(group, {})[key] = val
        shown.append((label, value))
        show(ALL, objects)
        panel(s.t("Format visual", "Formatar visual"), "".join(
            f'<div class="opt {"new" if i == len(shown) - 1 else ""}"><span>{a}</span><span>{b}</span></div>'
            for i, (a, b) in enumerate(shown)))
        s.say(en, pt, seconds)

    levels = 1 if s.tall else 3
    option("Initially expanded levels", str(levels), "layout", "initialDepth", levels,
           "In <b>Format visual</b>, choose how many levels start open",
           "Em <b>Formatar visual</b>, escolha quantos níveis começam abertos")
    if s.tall:
        objects["layout"]["initialDepth"] = 2
    option("Connectors · Shape", "Curve", "connectors", "shape", "curve",
           "Connector lines can be <b>elbow</b>, <b>curve</b> or <b>straight</b>",
           "As linhas podem ser <b>cotovelo</b>, <b>curva</b> ou <b>reta</b>")
    option("Dot at child end", "On", "connectors", "endMarker", True,
           "Add a dot where each line reaches the card", "Acrescente um ponto onde cada linha chega no card", 3.0)
    if s.tall:
        option("Avatar · Shape", "Square", "avatar", "shape", "square",
               "The avatar can be a <b>circle</b>, a <b>square</b> or hidden",
               "O avatar pode ser <b>círculo</b>, <b>quadrado</b> ou oculto")
    else:
        option("Avatar · Position", "Top", "avatar", "position", "top",
               "Move the avatar to the <b>top</b> of the card", "Leve o avatar para o <b>topo</b> do card")
    option("Cards · Corner radius", "18", "card", "cornerRadius", 18,
           "Round the corners. Size, border, text and colors are there too",
           "Arredonde os cantos. Tamanho, borda, texto e cores também estão lá", 4.0)
    s.poster()


def explore(s):
    s.mount()
    s.say("Click <b>+N</b> under a card to open that team", "Clique em <b>+N</b> abaixo do card para abrir a equipe", 2.2)
    s.click(s.card("Bruno Lima", "toggle"), after=1.4)
    s.say("<b>Fit</b> re-centres the chart", "<b>Fit</b> recentraliza o organograma", 0.5)
    s.click(s.button("Fit"), after=1.0)
    s.click(s.card("Diego Rocha", "toggle"), after=1.8)
    s.say("Click <b>−</b> to close it again", "Clique em <b>−</b> para fechar", 0.8)
    s.click(s.card("Diego Rocha", "toggle"), after=1.4)
    s.say("<b>Expand all</b> opens every branch", "<b>Expand all</b> abre todos os ramos", 0.8)
    s.click(s.button("Expand all"), after=2.4)
    s.say("Mouse wheel zooms, dragging moves the chart", "A roda do mouse dá zoom e arrastar move o organograma", 0.6)
    s.zoom((s.w / 2, s.h * 0.55), 7)
    k = s.w / 960
    start = (s.x, s.y)
    s.page.mouse.down()
    s.move((start[0] + 220 * k, start[1] - 40), 1.2)
    s.move((start[0] - 160 * k, start[1] - 15), 1.4)
    s.page.mouse.up()
    s.hold(0.6)
    s.say("<b>Fit</b> brings everything back into view", "<b>Fit</b> enquadra tudo de novo", 0.6)
    s.click(s.button("Fit"), after=1.6)
    s.say("<b>Collapse all</b> goes back to the top levels", "<b>Collapse all</b> volta aos níveis do topo", 0.6)
    s.click(s.button("Collapse all"), after=1.8)

    s.step(1)
    s.say("Search by <b>name or ID</b>", "Busque por <b>nome ou ID</b>", 0.8)
    s.click(s.at("#stage .toolbar input"), after=0.4)
    s.type("Nadia")
    s.say("You see the person and <b>every manager above</b>, up to the top",
          "Aparecem a pessoa e <b>todos os gestores acima</b>, até o topo", 4.2)
    s.say("<b>+N</b> in the line brings in the other direct reports", "<b>+N</b> na linha traz os outros liderados diretos", 1.0)
    s.click(s.card("Bruno Lima", "toggle"), after=2.6)

    s.say("An exact <b>ID</b> finds just that person: 1005", "Um <b>ID</b> exato encontra só aquela pessoa: 1005", 0.6)
    s.clear_search(0.3)
    s.type("1005")
    s.hold(1.6)
    s.say("While searching, <b>Expand all</b> also opens the person's whole team",
          "Durante a busca, <b>Expand all</b> abre também toda a equipe da pessoa", 0.8)
    s.click(s.button("Expand all"), after=1.6 if s.tall else 3.4)
    if s.tall:
        s.zoom(s.card("Elisa Moraes"), 4)
        s.hold(1.8)
    s.poster()
    s.step(2)
    s.say("<b>Copy team</b> copies the person and everyone below (<b>Export team</b> saves a CSV)",
          "<b>Copy team</b> copia a pessoa e todos abaixo (<b>Export team</b> salva um CSV)", 1.6)
    s.click(s.button("Copy team"), after=3.0)

    grid = [line.split("\t") for line in s.js("() => window.__clip").splitlines()]
    if s.tall:          # not all columns fit a phone screen
        keep = [grid[0].index(c) for c in ("Level", "EmployeeName", "Title")]
        grid = [[row[i] for i in keep] for row in grid]
    table = "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{c}</{'th' if i == 0 else 'td'}>" for c in r) + "</tr>"
                    for i, r in enumerate(grid))
    inset = 14 if s.tall else 40
    s.html("ui", f'<div style="position:absolute;left:{inset}px;right:{inset}px;top:{s.h * 0.45}px;background:#03060b;'
                 'border:2px solid #107c41;box-shadow:0 16px 40px rgba(0,0,0,.6)">'
                 '<div style="background:#107c41;color:#fff;font-size:13px;padding:5px 10px">'
                 f'{s.t("Spreadsheet", "Planilha")}</div><table class="t">{table}</table></div>')
    s.badge("mix")
    s.say("Paste it into Excel. Level 0 is the searched person, 1 their direct reports…",
          "Cole no Excel. Level 0 é a pessoa buscada, 1 os liderados diretos…", 5.0)
    s.html("ui", "")
    s.badge("real")
    s.say("Clear the search to return to the full chart", "Limpe a busca para voltar ao organograma completo", 0.6)
    s.clear_search(2.4)


def filter_(s):
    s.badge("mix")
    panel_h = 200
    chart_w, chart_h = (s.w, s.h - panel_h) if s.tall else (s.w - 280, s.h)
    s.mount(chart_w, chart_h, objects={"layout": {"initialDepth": 2 if s.tall else 3}})
    people = {}
    for line in (ROOT / "sample" / "sample-data.csv").read_text(encoding="utf-8").strip().splitlines()[1:]:
        c = line.split(",")
        people[c[1]] = (c[4], c[5])
    third = "Daniel Freitas" if s.tall else "Fabio Alves"
    last = "Carla Souza" if s.tall else "Daniel Freitas"

    def table():
        names = s.js("""() => {
            const cards = [...document.querySelectorAll('#stage svg g')].filter(g => g.querySelector(':scope > title'));
            if (!cards.some(g => g.getAttribute('opacity') === '0.45')) return null;
            return cards.filter(g => g.getAttribute('opacity') === '1')
                        .map(g => g.querySelector(':scope > title').textContent.split('\\n')[0]);
        }""")
        shown = list(people) if names is None else names
        limit = 4 if s.tall else 13
        rows = "".join(f"<tr><td>{n}</td><td>{people[n][1]}</td></tr>" for n in shown[:limit])
        more = len(shown) - limit
        foot = f"<tr><td colspan=2>… +{more}</td></tr>" if more > 0 else ""
        count = s.t(f"{len(shown)} of {len(people)} people", f"{len(shown)} de {len(people)} pessoas")
        size = f"height:{panel_h}px" if s.tall else "width:280px"
        s.html("ui", f'<div class="panel" style="{size}"><h4>{s.t("Another visual: table", "Outro visual: tabela")} · {count}</h4>'
                     f'<table class="t"><tr><th>{s.t("Name", "Nome")}</th><th>{s.t("Department", "Área")}</th></tr>{rows}{foot}</table></div>')

    table()
    s.say("The org chart works as a filter for the rest of your report",
          "O organograma funciona como filtro do restante do relatório", 3.0)

    def pick(person, en, pt, seconds, ctrl=False):
        s.say(en, pt, 0.9)
        s.click(s.card(person), after=0.1, ctrl=ctrl)
        table()
        s.hold(seconds)

    pick("Bruno Lima", "<b>Click</b> a card to select that person", "<b>Clique</b> em um card para selecionar a pessoa", 3.6)
    s.poster()
    s.step(1)
    pick("Carla Souza", "<b>Ctrl</b> or <b>Shift</b> + click adds more people",
         "<b>Ctrl</b> ou <b>Shift</b> + clique soma outras pessoas", 2.2, ctrl=True)
    pick(third, "<b>Ctrl</b> or <b>Shift</b> + click adds more people",
         "<b>Ctrl</b> ou <b>Shift</b> + clique soma outras pessoas", 3.0, ctrl=True)
    s.step(2)
    s.say("Click an empty area to clear the selection", "Clique numa área vazia para limpar a seleção", 1.0)
    s.click((16, chart_h - 16), after=0.1)
    table()
    s.hold(3.0)
    pick(last, "Each card is one row of your table, so the filter follows that person",
         "Cada card é uma linha da sua tabela: o filtro segue aquela pessoa", 4.0)


def intro(s):
    """Motion graphics: a table turns into a tree. Ends on the real visual drawing the same table."""
    s.badge("anim")
    s.pointer(False)
    cw, ch = (92, 56) if s.tall else (128, 58)
    # id, name, manager id, color, then the card's centre x and top y: wide, tall
    people = [("1001", "Alice Prado", "", "#0F4C81", (645, 52), (200, 262)),
              ("1002", "Bruno Lima", "1001", "#64C8C8", (500, 182), (100, 340)),
              ("1003", "Carla Souza", "1001", "#64C8C8", (645, 182), (240, 340)),
              ("1011", "Daniel Freitas", "1001", "#64C8C8", (790, 182), (346, 340)),
              ("1004", "Diego Rocha", "1002", "#101b2b", (430, 312), (52, 418)),
              ("1005", "Elisa Moraes", "1002", "#101b2b", (570, 312), (150, 418)),
              ("1006", "Fabio Alves", "1003", "#FDE2E2", (710, 312), (260, 418))]
    top = {p[0]: p[5 if s.tall else 4] for p in people}
    cols = s.t(["Employee ID", "Name", "Manager ID"], ["Employee ID", "Nome", "Manager ID"])
    rows = "".join(f'<tr id="r{i}"><td>{i}</td><td>{n}</td><td class="m">{m or "&nbsp;"}</td></tr>'
                   for i, n, m, *_ in people)
    lines = "".join(
        f'<path id="l{i}" pathLength="1" d="M{top[m][0]},{top[m][1] + ch} V{(top[m][1] + ch + top[i][1]) / 2} '
        f'H{top[i][0]} V{top[i][1]}"/>' for i, _, m, *_ in people if m)
    cards = "".join(
        f'<div id="c{i}" style="position:absolute;width:{cw}px;height:{ch}px;left:0;top:0;opacity:0;border-radius:9px;'
        f'border:1px solid #2c4160;background:{c};color:{"#1f2933" if c in ("#64C8C8", "#FDE2E2") else "#fff"};'
        f'padding:{"9px 6px" if s.tall else "11px 10px"};font-size:{"11.5px" if s.tall else "13px"};line-height:1.45;'
        f'white-space:nowrap"><b>{n}</b><br><span style="opacity:.75">ID {i}</span></div>'
        for i, n, m, c, *_ in people)
    table_css = ("left:20px;top:14px;width:360px;font-size:13px;transform-origin:top center" if s.tall
                 else "left:30px;top:84px;width:320px;font-size:13.5px;transform-origin:left center")
    s.html("ui", '<div style="position:absolute;inset:0;background:#03060b">'
                 f'<svg width="{s.w}" height="{s.h}" style="position:absolute;left:0;top:0" fill="none" stroke="#5d7796" '
                 f'stroke-width="2">{lines}</svg>{cards}<table id="tb" class="t" style="position:absolute;{table_css}">'
                 f'<tr>{"".join(f"<th>{c}</th>" for c in cols)}</tr>{rows}</table></div>')
    s.js("""() => document.querySelectorAll('#ui path').forEach(p => {
        p.style.strokeDasharray = 1; p.style.strokeDashoffset = 1; })""")

    def table_place(k):
        """k = 0: big table in the middle; k = 1: out of the way of the tree."""
        s.js("([k, tall]) => { const t = document.getElementById('tb'); t.style.transform = tall "
             "? `translateY(${110 * (1 - k)}px)` : `translateX(${290 * (1 - k)}px) scale(${1.25 - .25 * k})`; }", [k, s.tall])

    def mark(ids, column=False):
        s.js("""([ids, column]) => { document.querySelectorAll('#tb td').forEach(d => {
            d.style.background = ''; d.style.fontWeight = ''; d.style.height = '27px'; });
            const paint = d => { d.style.background = '#16406b'; d.style.fontWeight = 600; };
            ids.forEach(i => document.querySelectorAll('#r' + i + ' td').forEach(paint));
            if (column) document.querySelectorAll('#tb td.m').forEach(paint); }""", [ids, column])

    def tween(seconds, step):
        frames = round(seconds * MOTION / FRAME)
        for i in range(1, frames + 1):
            k = i / frames
            step(k * k * (3 - 2 * k))
            s.hold(FRAME)

    def fly(ids):
        """Each card leaves its table row, lands in the tree and draws the line to its manager."""
        moves = []
        for i in ids:
            box = s.js("i => { const r = document.getElementById('r' + i).getBoundingClientRect(); "
                       "return [r.x + r.width / 2, r.y + r.height / 2]; }", i)
            x, y = top[i]
            moves.append([i, box[0] - cw / 2, box[1] - ch / 2, x - cw / 2, y])
        tween(1.1, lambda k: s.js("""([moves, k]) => moves.forEach(([i, x0, y0, x1, y1]) => {
            const c = document.getElementById('c' + i);
            c.style.opacity = Math.min(1, k * 3);
            c.style.transform = `translate(${x0 + (x1 - x0) * k}px, ${y0 + (y1 - y0) * k}px) scale(${.6 + .4 * k})`;
        })""", [moves, k]))
        tween(0.6, lambda k: s.js("([ids, k]) => ids.forEach(i => { const l = document.getElementById('l' + i); "
                                  "if (l) l.style.strokeDashoffset = 1 - k; })", [ids, k]))

    table_place(0)
    mark([])
    s.say("Start with a simple table: <b>one row per person</b>",
          "Comece com uma tabela simples: <b>uma linha por pessoa</b>", 3.8)
    mark([], column=True)
    s.step(1)
    s.say("<b>Manager ID</b> says who each person reports to",
          "<b>Manager ID</b> diz a quem cada pessoa responde", 3.8)
    tween(0.9, table_place)
    mark(["1001"])
    s.say("No manager means <b>top of the tree</b>", "Sem gestor, é o <b>topo da árvore</b>", 1.4)
    fly(["1001"])
    s.hold(1.4)
    mark(["1002", "1003", "1011"])
    s.say("Whoever has <b>Manager ID 1001</b> goes right below Alice",
          "Quem tem <b>Manager ID 1001</b> fica logo abaixo de Alice", 1.6)
    fly(["1002", "1003", "1011"])
    s.hold(2.0)
    mark(["1004", "1005", "1006"])
    s.say("And so on, level by level, for the whole company",
          "E assim por diante, nível a nível, na empresa toda", 1.2)
    fly(["1004", "1005", "1006"])
    mark([])
    s.hold(2.4)
    s.poster()

    s.html("ui", "")
    s.mount(objects={"layout": {"initialDepth": 2 if s.tall else 3}})
    s.badge("real")
    s.say("<b>Org Tree</b> does this inside Power BI, with search, zoom and filtering",
          "O <b>Org Tree</b> faz isso dentro do Power BI, com busca, zoom e filtro", 4.4)
    s.pointer(True)
    s.say("This is the real visual, drawing the same sample data", "Este é o visual real, com os mesmos dados de exemplo", 0.5)
    s.click(s.button("Expand all"), after=3.8)


VIDEOS = {"intro": intro, "install": install, "configure": configure, "explore": explore, "filter": filter_}


def encode(frames_dir, frames, target, width, height):
    listing = "".join(f"file '{n}'\nduration {d:.3f}\n" for n, d in frames) + f"file '{frames[-1][0]}'\n"
    (frames_dir / "list.txt").write_text(listing, encoding="ascii")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(frames_dir / "list.txt"),
                    "-vf", f"fps=25,scale={width}:{height}:out_color_matrix=bt709:out_range=tv,format=yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:v", "libx264", "-preset", "slow",
                    "-t", f"{sum(d for _, d in frames):.2f}", "-crf", "26", "-tune", "stillimage",
                    "-movflags", "+faststart", "-an", str(target)], check=True)


def main():
    args = sys.argv[1:]
    langs = ["en", "pt"]
    if "--lang" in args:
        i = args.index("--lang")
        langs = [args[i + 1]]
        del args[i:i + 2]
    OUT.mkdir(parents=True, exist_ok=True)
    cues_file = OUT / "cues.js"
    cues = json.loads(cues_file.read_text(encoding="utf-8").split("=", 1)[1].rstrip().rstrip(";")) if cues_file.exists() else {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for video in args or list(VIDEOS):
            for size, (w, h, scale) in SIZES.items():
                for lang in langs:
                    context = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale)
                    # Keep "Copy team" away from the real clipboard: remember the text the visual produced.
                    context.add_init_script("Object.defineProperty(navigator, 'clipboard', {value: "
                                            "{writeText: t => { window.__clip = t; return Promise.resolve(); }}})")
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(URL)
                    page.wait_for_function("window.__ready === true", timeout=60000)
                    with tempfile.TemporaryDirectory() as tmp:
                        scene = Scene(page, video, lang, size, pathlib.Path(tmp))
                        VIDEOS[video](scene)
                        scene.read_out()
                        if errors:
                            raise RuntimeError(f"{video}.{lang}.{size}: {errors}")
                        target = OUT / f"{video}.{lang}{'.m' if size == 'm' else ''}.mp4"
                        encode(scene.dir, scene.frames, target, round(w * scale), round(h * scale))
                        cues.setdefault(video, {})[size] = scene.cues
                        print(json.dumps({"file": target.name, "seconds": round(scene.elapsed, 1),
                                          "kb": target.stat().st_size // 1024}), flush=True)
                    context.close()
            cues_file.write_text("window.CUES = " + json.dumps(cues, ensure_ascii=False, separators=(",", ":")) + ";\n",
                                 encoding="utf-8", newline="\n")
        browser.close()


if __name__ == "__main__":
    main()
