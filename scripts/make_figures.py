"""Generate the six figures of the case study.

Each figure is an SVG inside an HTML page, rendered by headless Chromium
at 2x (3200 x 1800 pixels) and saved to ../figures/.

Figures 1, 4 and 6 read their numbers from ../data/metrics.csv, figure 7 from ../data/pilot-runs.csv.
Figures 2, 3 and 5 are diagrams: their text is written by hand in this file
and must be kept in line with METHODOLOGY.md and review-summary.md.

Colours: blue = with the framework, orange = the project's own rules.
See README.md in this folder for how to run it.
"""
import csv
import os
import tempfile

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "figures")
DATA = os.path.join(ROOT, "data", "metrics.csv")
FONTS = os.path.join(HERE, "node_modules", "@fontsource")


def load_metrics():
    """Rows of the direct comparison, as {(workflow, metric): value}."""
    table = {}
    with open(DATA, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["experiment_id"] == "direct-comparison" and row["value"] != "":
                table[(row["workflow"], row["metric"])] = row["value"]
    return table


M = load_metrics()


def num(workflow, metric):
    return float(M[(workflow, metric)])


def pair_of(metric):
    return num("framework", metric), num("project-rules", metric)


def duration(minutes):
    minutes = int(round(minutes))
    return f"{minutes // 60} h {minutes % 60:02d} min"


def millions(value):
    return f"{value / 1e6:.2f} million"


def integer(value):
    return f"{int(value):,}"

SHEET = "#eef1f5"
INK = "#14213d"
GRAPHITE = "#566176"
RULE = "#c2cad6"
BLUE = "#1f5fd1"
ORANGE = "#e85d0c"
BLIND = "#8791a1"
BLUE_TOP, BLUE_LEFT, BLUE_RIGHT = "#dbe6fb", "#a9c2f1", "#86a8ea"

WITH = "With my framework"
WITHOUT = "Project's own rules"


def font_face(family, pkg, weight):
    path = os.path.join(FONTS, pkg, "files", f"{pkg}-latin-{weight}-normal.woff2")
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};"
            f"src:url('file://{path}') format('woff2');}}")


CSS = "".join([
    font_face("Barlow", "barlow", 400),
    font_face("Barlow", "barlow", 500),
    font_face("Barlow", "barlow", 600),
    font_face("Barlow SC", "barlow-semi-condensed", 500),
    font_face("Barlow SC", "barlow-semi-condensed", 600),
    "html,body{margin:0;background:%s}" % SHEET,
    "svg{display:block}",
    "text{font-family:'Barlow';font-size:20px;fill:%s}" % INK,
    ".t{font-family:'Barlow SC';font-weight:600;font-size:46px;letter-spacing:-.2px}",
    ".st{font-size:22px;fill:%s}" % GRAPHITE,
    ".h{font-family:'Barlow SC';font-weight:600;font-size:26px}",
    ".b{font-weight:600}",
    ".m{font-weight:500}",
    ".g{fill:%s}" % GRAPHITE,
    ".s{font-size:19px}",
    ".num{font-family:'Barlow SC';font-weight:600;font-variant-numeric:tabular-nums}",
    ".e{text-anchor:end}",
    ".c{text-anchor:middle}",
])


def sheet(body, fig, title, subtitle, note, legend=True):
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">',
        f'<rect width="1600" height="900" fill="{SHEET}"/>',
        f'<rect x="24" y="24" width="1552" height="852" fill="none" stroke="{INK}" stroke-width="1.5"/>',
        f'<line x1="24" y1="816" x2="1576" y2="816" stroke="{INK}" stroke-width="1.5"/>',
        f'<line x1="150" y1="816" x2="150" y2="876" stroke="{INK}" stroke-width="1.5"/>',
        f'<text x="87" y="854" class="h c" style="font-size:24px">Fig. {fig}</text>',
        f'<text x="174" y="853" class="s g">{note}</text>',
        f'<text x="64" y="98" class="t">{title}</text>',
    ]
    if subtitle:
        parts.append(f'<text x="64" y="136" class="st">{subtitle}</text>')
    if legend:
        parts += [
            f'<line x1="1108" y1="816" x2="1108" y2="876" stroke="{INK}" stroke-width="1.5"/>',
            f'<rect x="1132" y="838" width="16" height="16" fill="{BLUE}"/>',
            f'<text x="1158" y="853" class="s">{WITH}</text>',
            f'<rect x="1354" y="838" width="16" height="16" fill="{ORANGE}"/>',
            f'<text x="1380" y="853" class="s">{WITHOUT}</text>',
        ]
    parts.append(body)
    parts.append("</svg>")
    return "".join(parts)


def bar(x, y, w, h, colour, r=4):
    """Square at the baseline, rounded at the data end."""
    w = max(w, 2)
    r = min(r, w / 2)
    return (f'<path d="M{x},{y} h{w - r} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r} '
            f'a{r},{r} 0 0 1 -{r},{r} h-{w - r} z" fill="{colour}"/>')


def pair(x, y, head, rest, cls="h"):
    """Heading followed by a plain phrase on the same line, spaced by the renderer."""
    return (f'<text x="{x}" y="{y}"><tspan class="{cls}">{head}</tspan>'
            f'<tspan class="g" dx="12">{rest}</tspan></text>')


# 1 ---------------------------------------------------------------------------
def fig_time():
    x0, x1 = 96, 1504
    per_h = (x1 - x0) / 24
    min_a, min_b = pair_of("elapsed_wall_clock")
    a, b = min_a / 60, min_b / 60
    xa, xb = x0 + a * per_h, x0 + b * per_h
    s = []
    # extension lines down to the ruler
    for x, y in ((xa, 372), (xb, 562)):
        s.append(f'<line x1="{x:.1f}" y1="{y}" x2="{x:.1f}" y2="664" stroke="{INK}" '
                 f'stroke-width="1.2" stroke-dasharray="3 5"/>')
    s.append(f'<line x1="{x0}" y1="262" x2="{x0}" y2="664" stroke="{INK}" stroke-width="1.5"/>')
    # bars
    s.append(f'<text x="{x0 + 16}" y="268" class="m" style="font-size:24px">{WITH}</text>')
    s.append(bar(x0, 288, xa - x0, 84, BLUE, 5))
    s.append(f'<text x="{xa:.1f}" y="268" class="num e" style="font-size:50px">{duration(min_a)}</text>')
    s.append(f'<text x="{x0 + 16}" y="458" class="m" style="font-size:24px">{WITHOUT}</text>')
    s.append(bar(x0, 478, xb - x0, 84, ORANGE, 5))
    s.append(f'<text x="{xb + 22:.1f}" y="538" class="num" style="font-size:50px">{duration(min_b)}</text>')
    # ruler
    s.append(f'<line x1="{x0}" y1="664" x2="{x1}" y2="664" stroke="{INK}" stroke-width="1.5"/>')
    for h in range(25):
        x = x0 + h * per_h
        long = h % 6 == 0
        s.append(f'<line x1="{x:.1f}" y1="664" x2="{x:.1f}" y2="{684 if long else 674}" '
                 f'stroke="{INK}" stroke-width="{1.5 if long else 1}"/>')
        if long:
            label = "0" if h == 0 else f"{h} h"
            s.append(f'<text x="{x:.1f}" y="716" class="c g num" style="font-size:22px">{label}</text>')
    return sheet("".join(s), 1, "Same request, same starting code, same model",
                 "Elapsed wall-clock time from the first message to the final report",
                 "The longer run includes a night and time spent waiting for an answer.")


# 2 ---------------------------------------------------------------------------
def plate(cx, cy, a, b, t, top, left, right, dashed=False):
    if dashed:
        d = 'stroke-dasharray="7 6"'
        pts = f"{cx},{cy - b} {cx + a},{cy} {cx},{cy + b} {cx - a},{cy}"
        return (f'<polygon points="{pts}" fill="none" stroke="{GRAPHITE}" stroke-width="1.5" {d}/>'
                f'<polyline points="{cx - a},{cy} {cx - a},{cy + t} {cx},{cy + b + t} '
                f'{cx + a},{cy + t} {cx + a},{cy}" fill="none" stroke="{GRAPHITE}" '
                f'stroke-width="1.5" {d}/>')
    st = f'stroke="{INK}" stroke-width="1.5" stroke-linejoin="round"'
    return (
        f'<polygon points="{cx - a},{cy} {cx},{cy + b} {cx},{cy + b + t} {cx - a},{cy + t}" fill="{left}" {st}/>'
        f'<polygon points="{cx},{cy + b} {cx + a},{cy} {cx + a},{cy + t} {cx},{cy + b + t}" fill="{right}" {st}/>'
        f'<polygon points="{cx},{cy - b} {cx + a},{cy} {cx},{cy + b} {cx - a},{cy}" fill="{top}" {st}/>'
    )


def tile(x, y, s, ratio, lift, top, side, stroke=INK):
    """Small raised lozenge on a plate. (x, y) is the centre of its top face."""
    k = s * ratio
    st = f'stroke="{stroke}" stroke-width="1.2" stroke-linejoin="round"'
    return (
        f'<polygon points="{x - s},{y} {x},{y + k} {x + s},{y} {x + s},{y + lift} '
        f'{x},{y + k + lift} {x - s},{y + lift}" fill="{side}" {st}/>'
        f'<polygon points="{x},{y - k} {x + s},{y} {x},{y + k} {x - s},{y}" fill="{top}" {st}/>'
    )


def fig_architecture():
    cx, a, b, t = 340, 250, 62, 20
    ratio = b / a
    ys = [240, 358, 476, 594, 712]
    s = []
    # exploded-view guide lines
    for x in (cx - a, cx + a):
        s.append(f'<line x1="{x}" y1="{ys[0]}" x2="{x}" y2="{ys[4]}" stroke="{INK}" '
                 f'stroke-width="1" stroke-dasharray="2 6"/>')
    # platform underneath
    s.append(plate(cx, ys[4], a, b, t, None, None, None, dashed=True))
    # gate engine: the one solid plate
    s.append(plate(cx, ys[3], a, b, t, BLUE, "#174aa6", "#123c88"))
    for i in range(6):
        s.append(tile(cx - 150 + i * 60, ys[3] - 4, 20, ratio, 6, "#ffffff", "#c9d6ee"))
    # reviewers and records
    s.append(plate(cx, ys[2], a, b, t, BLUE_TOP, BLUE_LEFT, BLUE_RIGHT))
    for x in (cx - 120, cx - 60):
        s.append(tile(x, ys[2] - 8, 22, ratio, 12, "#ffffff", BLUE_RIGHT))
    for k in range(3):
        s.append(tile(cx + 90, ys[2] + 2 - k * 6, 46, ratio, 3, "#ffffff", BLUE_LEFT))
    # modules
    s.append(plate(cx, ys[1], a, b, t, BLUE_TOP, BLUE_LEFT, BLUE_RIGHT))
    for i in range(10):
        s.append(tile(cx - 189 + i * 42, ys[1] - 3, 15, ratio, 5, "#ffffff", BLUE_RIGHT))
    # kernel
    s.append(plate(cx, ys[0], a, b, t, BLUE_TOP, BLUE_LEFT, BLUE_RIGHT))
    s.append(tile(cx, ys[0] - 6, 70, ratio, 9, "#ffffff", BLUE_RIGHT))

    text = [
        ("Kernel",
         ["One instruction file under 8,000 bytes. It sorts each task into one of three paths:",
          "small, bounded or architectural."], INK),
        ("Ten modules, loaded on demand",
         ["Skills that enter the context only when the task calls for them: discover, specify,",
          "design, plan, build, test first, debug, verify, review, secure."], INK),
        ("Two reviewers and the project records",
         ["Read-only agents on a stronger model than the one writing the code.",
          "Status, evidence and review receipts are kept on disk, in the repository."], INK),
        ("Gate engine",
         ["Run by hooks, outside the model: at session start, at every stop, when a reviewer ends.",
          "Six gates: verification, scope, acceptance, review, design, security."], INK),
        ("Claude Code",
         ["The agent underneath. Everything above it was added by the framework."], GRAPHITE),
    ]
    for y, (head, lines, colour) in zip(ys, text):
        dash = ' stroke-dasharray="7 6"' if colour == GRAPHITE else ""
        s.append(f'<line x1="{cx + a}" y1="{y}" x2="652" y2="{y}" stroke="{colour}" '
                 f'stroke-width="1.2"{dash}/>')
        s.append(f'<circle cx="{cx + a}" cy="{y}" r="4.5" fill="{colour}"/>')
        s.append(f'<text x="672" y="{y + 8}" class="h" style="fill:{colour}">{head}</text>')
        for i, line in enumerate(lines):
            s.append(f'<text x="672" y="{y + 38 + i * 26}" class="g">{line}</text>')
    return sheet("".join(s), 2, "The framework, in four layers",
                 "What sat on top of the agent and travelled with the repository",
                 "The gate engine was designed to block completion until every applicable gate had evidence.",
                 legend=False)


# 3 ---------------------------------------------------------------------------
def fig_design():
    ya, yb, ym = 340, 540, 440
    s = []
    lw = 'fill="none" stroke-width="8" stroke-linecap="round"'
    # coloured lanes
    s.append(f'<path d="M228,{ym} C300,{ym} 290,{ya} 362,{ya} L920,{ya}" stroke="{BLUE}" {lw}/>')
    s.append(f'<path d="M228,{ym} C300,{ym} 290,{yb} 362,{yb} L920,{yb}" stroke="{ORANGE}" {lw}/>')
    # blinded lanes
    s.append(f'<path d="M920,{ya} C1010,{ya} 1000,{ym} 1080,{ym}" stroke="{BLIND}" {lw}/>')
    s.append(f'<path d="M920,{yb} C1010,{yb} 1000,{ym} 1080,{ym}" stroke="{BLIND}" {lw}/>')
    s.append(f'<path d="M1080,{ym} C1140,{ym} 1140,384 1200,384 L1290,384 C1350,384 1340,{ym} 1400,{ym}" stroke="{BLIND}" {lw}/>')
    s.append(f'<path d="M1080,{ym} C1140,{ym} 1140,496 1200,496 L1290,496 C1350,496 1340,{ym} 1400,{ym}" stroke="{BLIND}" {lw}/>')
    # commit
    s.append(f'<circle cx="228" cy="{ym}" r="15" fill="{INK}"/>')
    s.append(f'<text x="198" y="{ym - 20}" class="h e">One commit</text>')
    s.append(f'<text x="198" y="{ym + 8}" class="g e">real codebase,</text>')
    s.append(f'<text x="198" y="{ym + 34}" class="g e">about 3,400 tests</text>')
    # copies
    for y, colour in ((ya, BLUE), (yb, ORANGE)):
        s.append(f'<circle cx="380" cy="{y}" r="10" fill="{SHEET}" stroke="{colour}" stroke-width="5"/>')
    s.append(pair(398, ya - 34, "Copy A", "framework installed, run first"))
    s.append(pair(398, yb + 48, "Copy B", "a clean clone of the project as it was, run second,"))
    s.append(f'<text x="398" y="{yb + 76}" class="g">with no link back to copy A</text>')
    # controls between the lanes
    s.append(f'<line x1="398" y1="{ya + 22}" x2="398" y2="{yb - 22}" stroke="{INK}" stroke-width="1.2"/>')
    for y, d in ((ya + 22, 8), (yb - 22, -8)):
        s.append(f'<polyline points="392,{y + d} 398,{y} 404,{y + d}" fill="none" stroke="{INK}" stroke-width="1.2"/>')
    s.append(f'<text x="422" y="412" class="b">Held constant</text>')
    s.append(f'<text x="422" y="438" class="g">first prompt, model, machine, person answering</text>')
    s.append(f'<text x="422" y="476" class="b">Measured in both</text>')
    s.append(f'<text x="422" y="502" class="g">the same list of figures, each with its source</text>')
    # export screen
    s.append(f'<line x1="920" y1="262" x2="920" y2="618" stroke="{INK}" stroke-width="1.5" stroke-dasharray="7 6"/>')
    s.append(f'<text x="920" y="212" class="h c">Source and tests only</text>')
    s.append(f'<text x="920" y="240" class="g c">no history, no process files</text>')
    # coin flip
    s.append(f'<circle cx="1080" cy="{ym}" r="17" fill="{SHEET}" stroke="{INK}" stroke-width="1.5"/>')
    s.append(f'<line x1="1080" y1="{ym + 17}" x2="1080" y2="566" stroke="{INK}" stroke-width="1.2" stroke-dasharray="2 5"/>')
    s.append(f'<text x="1080" y="592" class="b c">Random assignment</text>')
    s.append(f'<text x="1080" y="618" class="g c">decides which is X</text>')
    s.append(f'<text x="1245" y="366" class="h c">X</text>')
    s.append(f'<text x="1245" y="532" class="h c">Y</text>')
    # reviewer
    s.append(f'<circle cx="1400" cy="{ym}" r="22" fill="{SHEET}" stroke="{INK}" stroke-width="1.5"/>')
    s.append(f'<circle cx="1400" cy="{ym}" r="12" fill="{INK}"/>')
    s.append(f'<text x="1536" y="516" class="h e">Blind reviewer</text>')
    for i, line in enumerate(("fresh session, stronger model,", "fixed checklist,",
                              "file and line for every finding")):
        s.append(f'<text x="1536" y="{544 + i * 26}" class="g e">{line}</text>')
    # written first
    s.append(f'<line x1="1400" y1="330" x2="1400" y2="{ym - 22}" stroke="{INK}" stroke-width="1.2" stroke-dasharray="2 5"/>')
    s.append(f'<text x="1536" y="262" class="h e">Written before the review</text>')
    s.append(f'<text x="1536" y="290" class="g e">the rule that decides the winner,</text>')
    s.append(f'<text x="1536" y="316" class="g e">and the limits of the test</text>')
    s = ['<g transform="translate(0,40)">'] + s + ["</g>"]
    return sheet("".join(s), 3, "How the comparison was built",
                 "One deliberate difference: the framework",
                 "The reviewer was not told which workflow produced each implementation.")


# 4 ---------------------------------------------------------------------------
def fig_numbers():
    # label, metric in data/metrics.csv, formatter for each of the two values
    spec = [
        ("Elapsed time", "elapsed_wall_clock", duration, duration),
        ("Output tokens", "output_tokens", millions, millions),
        ("Context compactions", "context_compactions_main_session", integer, integer),
        ("Messages from the owner", "owner_messages", integer, integer),
        ("Separate review agents", "separate_review_agents", integer, integer),
        ("Product code added, lines", "product_code_added", integer, integer),
        ("Test cases added", "test_cases_added", integer, lambda v: "about " + integer(v)),
        ("Framework files and process|records committed, lines",
         "framework_files_and_process_records_committed", integer, integer),
    ]
    rows = []
    for name, metric, fmt_a, fmt_b in spec:
        a, b = pair_of(metric)
        if metric == "output_tokens":  # bar lengths use the rounded figures shown
            wa, wb = round(a / 1e6, 2), round(b / 1e6, 2)
        else:
            wa, wb = a, b
        rows.append((name, wa, wb, fmt_a(a), fmt_b(b)))
    x0, wmax, top, rh = 500, 760, 178, 78
    s = [f'<line x1="{x0}" y1="{top}" x2="{x0}" y2="{top + rh * len(rows)}" stroke="{INK}" stroke-width="1.5"/>']
    for i, (name, a, b, la, lb) in enumerate(rows):
        y = top + i * rh
        if i:
            s.append(f'<line x1="64" y1="{y}" x2="1536" y2="{y}" stroke="{RULE}" stroke-width="1"/>')
        parts = name.split("|")
        for k, part in enumerate(parts):
            yy = y + 47 + k * 27 - (len(parts) - 1) * 13
            s.append(f'<text x="64" y="{yy}" class="m" style="font-size:23px">{part}</text>')
        top_v = max(a, b)
        for v, label, colour, dy in ((a, la, BLUE, 16), (b, lb, ORANGE, 42)):
            w = v / top_v * wmax
            if v > 0:
                s.append(bar(x0, y + dy, w, 20, colour))
            s.append(f'<text x="{x0 + max(w, 0) + 12:.1f}" y="{y + dy + 17}" class="num" '
                     f'style="font-size:23px">{label}</text>')
    return sheet("".join(s), 4, "The two runs in eight figures",
                 "Every row has its own scale",
                 "Figures reported by each session about its own work.")


# 5 ---------------------------------------------------------------------------
def fig_verdict():
    rows = [
        ("Security", 0, ["No exploitable flaw was reported. Concerns included uncapped",
                         "paid API usage and undefined personal data retention."]),
        ("Correctness", 2, ["It restored conversations and pending actions after a reload",
                            "or a restart. Mine lost them."]),
        ("Tests", 1, ["Both had a test for every rule, run against a real database."]),
        ("Maintainability", 2, ["It added code beside the existing code. Mine edited shared",
                                "paths that every module uses."]),
        ("Distance to production", 2, ["Mine simulated the model, so about 1,500 of its lines",
                                       "would be thrown away."]),
    ]
    stops = [450, 640, 830]
    heads = [(WITH, BLUE), ("Equal", BLIND), (WITHOUT, ORANGE)]
    top, rh = 232, 114
    s = []
    for x, (name, _) in zip(stops, heads):
        s.append(f'<text x="{x}" y="206" class="s m c">{name}</text>')
    for i, (area, pick, why) in enumerate(rows):
        y = top + i * rh
        yc = y + rh / 2
        s.append(f'<line x1="64" y1="{y}" x2="1536" y2="{y}" stroke="{RULE if i else INK}" '
                 f'stroke-width="{1 if i else 1.5}"/>')
        s.append(f'<text x="64" y="{yc + 9}" class="h">{area}</text>')
        s.append(f'<line x1="{stops[0]}" y1="{yc}" x2="{stops[2]}" y2="{yc}" stroke="{INK}" stroke-width="1.5"/>')
        for j, x in enumerate(stops):
            if j == pick:
                s.append(f'<circle cx="{x}" cy="{yc}" r="21" fill="{heads[j][1]}" stroke="{SHEET}" stroke-width="4"/>')
            else:
                s.append(f'<line x1="{x}" y1="{yc - 8}" x2="{x}" y2="{yc + 8}" stroke="{INK}" stroke-width="1.5"/>')
        y_text = yc + 7 - (len(why) - 1) * 13
        for k, line in enumerate(why):
            s.append(f'<text x="940" y="{y_text + k * 26}" class="g">{line}</text>')
    return sheet("".join(s), 5, "Which version the blind reviewer preferred",
                 "Five areas, one reviewer, labels assigned at random",
                 "The reviewer read the code without running it.")


# 6 ---------------------------------------------------------------------------
def fig_sessions():
    s = []
    x0, x1 = 372, 1520
    # with the framework: one line, 36 breaks
    s.append(pair(64, 208, WITH, "One main session builds the feature; reviews run in separate agents."))
    n = int(num("framework", "context_compactions_main_session"))
    n_design = int(num("framework", "context_compactions_design_phase"))
    n_build = int(num("framework", "context_compactions_build_phase"))
    s.append(f'<text x="64" y="326" class="num" style="font-size:104px">{n}</text>')
    s.append(f'<text x="64" y="362" class="g">context compactions</text>')
    s.append(f'<text x="{x0}" y="262" class="g">questions, specification, design, plan, backend, frontend, tests, evidence</text>')
    gap = 9
    seg = ((x1 - x0) - gap * n) / (n + 1)
    breaks = []
    for i in range(n + 1):
        xs = x0 + i * (seg + gap)
        s.append(f'<rect x="{xs:.1f}" y="285" width="{seg:.1f}" height="14" fill="{BLUE}"/>')
        if i < n:
            breaks.append(xs + seg + gap / 2)
    for (i0, i1, label) in ((0, n_design - 1, f"{n_design} during design"),
                            (n_design, n - 1, f"{n_build} during the build")):
        xa, xb = breaks[i0] - 6, breaks[i1] + 6
        s.append(f'<polyline points="{xa:.1f},314 {xa:.1f},326 {xb:.1f},326 {xb:.1f},314" '
                 f'fill="none" stroke="{INK}" stroke-width="1.2"/>')
        s.append(f'<text x="{xa:.1f}" y="352" class="s">{label}</text>')
    s.append(f'<line x1="64" y1="420" x2="1536" y2="420" stroke="{RULE}" stroke-width="1"/>')
    # without it: coordinator and two workers
    yc, y1, y2 = 590, 660, 730
    s.append(pair(64, 500, WITHOUT, "a coordinator and two workers"))
    s.append(f'<text x="64" y="652" class="num" style="font-size:104px">0</text>')
    s.append(f'<text x="64" y="688" class="g">context compactions</text>')
    lw = f'fill="none" stroke="{ORANGE}" stroke-width="6" stroke-linecap="round"'
    for y in (y1, y2):
        s.append(f'<path d="M560,{yc} C620,{yc} 600,{y} 660,{y} L1220,{y} C1280,{y} 1260,{yc} 1320,{yc}" {lw}/>')
    s.append(f'<rect x="{x0}" y="{yc - 7}" width="{x1 - x0}" height="14" fill="{ORANGE}"/>')
    s.append(pair(x0, 562, "Coordinator", "plans, writes one contract, verifies", "b"))
    s.append(pair(680, y1 - 16, "Backend agent", "writes only in its own folder", "b"))
    s.append(pair(680, y2 - 16, "Frontend agent", "writes only in its own folder", "b"))
    return sheet("".join(s), 6, "Two ways to organise the same work", None,
                 "Each gap represents one compaction. Not drawn to scale.")


# 7 ---------------------------------------------------------------------------
PILOT = os.path.join(ROOT, "data", "pilot-runs.csv")


def minutes_seconds(seconds):
    total = round(float(seconds))
    return f"{total // 60} min {total % 60:02d} s"


def fig_pilot():
    with open(PILOT, newline="", encoding="utf-8") as fh:
        rows = sorted(csv.DictReader(fh), key=lambda r: int(r["order"]))
    runs = []
    for r in rows:
        framework = r["configuration"] == "framework"
        runs.append((f"Run {r['order']}",
                     "with my framework" if framework else "project's own rules",
                     BLUE if framework else ORANGE,
                     float(r["output_tokens"]), f"{int(r['output_tokens']):,}",
                     float(r["session_time_s"]), minutes_seconds(r["session_time_s"]),
                     r["reviewer_launches"],
                     f"{r['acceptance_passed']} of {r['acceptance_total']}"))

    def mean(config, column):
        values = [float(r[column]) for r in rows if r["configuration"] == config]
        return sum(values) / len(values)
    rt = mean("framework", "output_tokens") / mean("project-rules", "output_tokens")
    rn = mean("framework", "session_time_s") / mean("project-rules", "session_time_s")

    xl, xt, wt, xs, ws, xr, xa = 64, 300, 330, 770, 240, 1262, 1456
    top, rh = 262, 112
    tmax = max(r[3] for r in runs)
    smax = max(r[5] for r in runs)
    s = []
    for x, label, cls in ((xt, "Output tokens", ""), (xs, "Session time", ""),
                          (xr, "Internal reviews", " c"), (xa, "Hidden tests", " c")):
        s.append(f'<text x="{x}" y="{top - 26}" class="h{cls}">{label}</text>')
    s.append(f'<line x1="64" y1="{top}" x2="1536" y2="{top}" stroke="{INK}" stroke-width="1.5"/>')
    for x in (xt, xs):
        s.append(f'<line x1="{x}" y1="{top}" x2="{x}" y2="{top + rh * len(runs)}" stroke="{INK}" stroke-width="1.5"/>')
    for i, (name, conf, colour, tok, ltok, sec, lsec, rev, tests) in enumerate(runs):
        y = top + i * rh
        if i:
            s.append(f'<line x1="64" y1="{y}" x2="1536" y2="{y}" stroke="{RULE}" stroke-width="1"/>')
        s.append(f'<text x="{xl}" y="{y + 52}" class="h">{name}</text>')
        s.append(f'<text x="{xl}" y="{y + 80}" class="s g">{conf}</text>')
        w = tok / tmax * wt
        s.append(bar(xt, y + 38, w, 36, colour, 5))
        s.append(f'<text x="{xt + w + 14:.1f}" y="{y + 66}" class="num" style="font-size:28px">{ltok}</text>')
        w = sec / smax * ws
        s.append(bar(xs, y + 38, w, 36, colour, 5))
        s.append(f'<text x="{xs + w + 14:.1f}" y="{y + 66}" class="num" style="font-size:28px">{lsec}</text>')
        s.append(f'<text x="{xr}" y="{y + 66}" class="num c" style="font-size:28px">{rev}</text>')
        s.append(f'<text x="{xa}" y="{y + 66}" class="num c" style="font-size:28px">{tests}</text>')
    yb = top + rh * len(runs)
    s.append(f'<line x1="64" y1="{yb}" x2="1536" y2="{yb}" stroke="{INK}" stroke-width="1.5"/>')
    s.append(f'<text x="{xl}" y="{yb + 44}" class="m" style="font-size:23px">On average the framework used {rt:.1f} times the '
             f'output tokens and {rn:.1f} times the session time.</text>')
    return sheet("".join(s), 7, "The pilot: four runs under rules fixed in advance",
                 "One feature on an open-source server. Figures read from the session transcripts by a collector.",
                 "Runs in the order they were executed. Session time excludes waits.")


FIGURES = [
    ("01-elapsed-time.png", fig_time),
    ("02-framework-architecture.png", fig_architecture),
    ("03-test-design.png", fig_design),
    ("04-what-each-run-cost.png", fig_numbers),
    ("05-reviewer-verdict.png", fig_verdict),
    ("06-one-session-or-three.png", fig_sessions),
    ("07-pilot-four-runs.png", fig_pilot),
]

if __name__ == "__main__":
    with sync_playwright() as p:
        # Set CHROME_PATH to use an installed Chrome instead of Playwright's Chromium.
        chrome = os.environ.get("CHROME_PATH")
        args = ["--allow-file-access-from-files"]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            args.append("--no-sandbox")  # Chromium refuses to start as root otherwise
        browser = p.chromium.launch(executable_path=chrome, args=args)
        page = browser.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=2)
        work = tempfile.mkdtemp()
        os.makedirs(OUT, exist_ok=True)
        for name, fn in FIGURES:
            html = f"<!doctype html><meta charset='utf-8'><style>{CSS}</style>{fn()}"
            path = os.path.join(work, name.replace(".png", ".html"))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(html)
            page.goto("file://" + path)
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(150)
            page.screenshot(path=os.path.join(OUT, name))
            print("written", name)
        browser.close()
