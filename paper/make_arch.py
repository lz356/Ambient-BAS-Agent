"""Fig. 1: architecture - building and people, conventional ambient stack (reflexes), LLM operator (judgement).

Boxes sit on a fixed grid (inches) and all connectors are orthogonal paths in dedicated channels. The script measures
every text after drawing and fails if a text leaves its box, two boxes overlap or a connector crosses a box.
python paper/make_arch.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent / "figures"
plt.rcParams.update({"font.family": "DejaVu Sans"})

# Sizes: the figure is 7.6 in wide and is printed at about 6.5 in, so 8-pt text is about 7 pt on the page.
W, H = 7.6, 5.13
F_PANEL, F_SUB, F_TITLE, F_BODY, F_LABEL = 9.4, 8.0, 9.0, 8.0, 7.6
PITCH = 0.165                                   # line pitch of box text (in)
INK, MUTED, WIRE = "#1f2328", "#57606a", "#57606a"
C = {"bld": ("#f6f8fa", "#8c959f"), "ppl": ("#fff8e1", "#9a6700"), "cas": ("#e6f4ea", "#1a7f37"),
     "llm": ("#e8f0fe", "#0969da"), "env": ("#fdecea", "#cf222e")}

fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
boxes, texts, segs, panels, labels = {}, [], [], [], []
P_Y0, P_Y1 = 0.34, H - 0.32                     # panels
B_Y0, B_Y1 = P_Y0 + 0.12, P_Y1 - 0.60           # boxes inside the panels


def panel(x0, x1, title, sub, key):
    ec = C[key][1]
    ax.add_patch(FancyBboxPatch((x0, P_Y0), x1 - x0, P_Y1 - P_Y0, boxstyle="round,pad=0,rounding_size=0.08", fc="none",
                                ec=ec, lw=1.0, ls=(0, (4, 2))))
    panels.append((x0, x1, ax.text(x0 + 0.09, P_Y1 - 0.09, title, ha="left", va="top", fontsize=F_PANEL, weight="bold", color=ec)))
    panels.append((x0, x1, ax.text(x0 + 0.09, P_Y1 - 0.33, sub, ha="left", va="top", fontsize=F_SUB, color=MUTED, style="italic")))


def box(name, x, y0, y1, w, title, lines, key):
    fc, ec = C[key]
    ax.add_patch(FancyBboxPatch((x, y0), w, y1 - y0, boxstyle="round,pad=0,rounding_size=0.05", fc=fc, ec=ec, lw=0.9))
    boxes[name] = (x, y0, w, y1 - y0)
    texts.append((name, ax.text(x + 0.08, y1 - 0.08, title, ha="left", va="top", fontsize=F_TITLE, weight="bold", color=INK)))
    for i, ln in enumerate(lines):
        texts.append((name, ax.text(x + 0.08, y1 - 0.30 - PITCH * i, ln, ha="left", va="top", fontsize=F_BODY, color=INK)))


def column(x, w, items):
    """Stack boxes from B_Y1 down to B_Y0 with equal gaps; each height follows its number of text lines."""
    hs = [0.37 + PITCH * len(it[2]) for it in items]
    gap = (B_Y1 - B_Y0 - sum(hs)) / (len(items) - 1)
    assert gap > 0.12, gap
    y = B_Y1
    for (name, title, lines, key), h in zip(items, hs):
        box(name, x, y - h, y, w, title, lines, key)
        y -= h + gap


def wire(pts, color=WIRE, head=True):
    for (a, b) in zip(pts[:-2], pts[1:-1]):
        ax.add_line(Line2D([a[0], b[0]], [a[1], b[1]], lw=0.9, color=color, solid_capstyle="butt"))
        segs.append((a, b))
    a, b = pts[-2], pts[-1]
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>" if head else "-", mutation_scale=9, lw=0.9, color=color,
                                 shrinkA=0, shrinkB=0.5))
    segs.append((a, b))


def label(x, y, s, color=MUTED, rot=0):
    labels.append(ax.text(x, y, s, ha="center", va="center", fontsize=F_LABEL, color=color, rotation=rot,
                          bbox=dict(fc="white", ec="none", pad=0.8)))


# columns and channels
xA0, xA1 = 0.24, 2.14          # panel A
xB0, xB1 = 2.66, 4.86          # panel B
xC0, xC1 = 5.42, 7.54          # panel C
pad = 0.06
gAB, gBC1, gBC2 = 2.40, 5.06, 5.24     # vertical channels
yTop, yBot1, xLeft = H - 0.15, 0.15, 0.10

panel(xA0, xA1, "Building and people", "EmuBAS (EnergyPlus in loop)", "bld")
panel(xB0, xB1, "Conventional ambient stack", "always on; closed world", "cas")
panel(xC0, xC1, "LLM operator", "wakes on events; open world", "llm")

wA, wB, wC = xA1 - xA0 - 2 * pad, xB1 - xB0 - 2 * pad, xC1 - xC0 - 2 * pad
column(xA0 + pad, wA, [
    ("ppl", "People", ["occupants: text messages", "manager: requests, notices", "utility: signals, e-mails"], "ppl"),
    ("bas", "Building + BAS", ["DOE large office: 16 zones,", "4 AHUs, chillers, boiler", "G36 control sequences",
                               "sensor errors, occupancy", "PMV/PPD-driven complaints", "labelled faults (truth)"], "bld"),
    ("crew", "Maintenance crew", ["inspects named equipment,", "repairs faults it finds,", "reports back"], "ppl")])
column(xB0 + pad, wB, [
    ("det", "Detect", ["normal-behaviour models,", "APAR-style rules, alarms,", "grid: DR signal, price"], "cas"),
    ("dia", "Diagnose", ["fault classifier trained on", "labelled fault weeks"], "cas"),
    ("ref", "Reflexes", ["occupied standby, DR and", "price set-up, pre-cooling"], "cas"),
    ("ft", "Functional tests", ["stroke damper, valve or coil,", "check the response"], "cas")])
column(xC0 + pad, wC, [
    ("att", "Attention", ["messages, events, findings,", "test verdicts, crew feedback,", "daily reviews, follow-ups"], "llm"),
    ("rsn", "Reasoning (local LLM)", ["ReAct tool loop over trends", "and points; case notes and", "work orders as memory"], "llm"),
    ("env", "Safety envelope", ["bounded, expiring writes"], "env"),
    ("act", "Actions", ["replies, set points, overrides,", "tests, work orders, escalation"], "llm")])


def side(n, s, f=0.5):
    x, y, w, h = boxes[n]
    return {"l": (x, y + f * h), "r": (x + w, y + f * h), "t": (x + f * w, y + h), "b": (x + f * w, y)}[s]


# people -> attention over the top
p0, p1 = side("ppl", "t", 0.97), side("att", "t", 0.93)
wire([p0, (p0[0], yTop), (p1[0], yTop), p1])
label((xB0 + xB1) / 2, yTop, "messages")
# telemetry: BAS -> detect through channel AB
a, b = side("bas", "r", 0.8), side("det", "l", 0.35)
wire([a, (gAB, a[1]), (gAB, b[1]), b])
label(gAB, (a[1] + b[1]) / 2, "telemetry", rot=90)
# reflex set points -> BAS
a = side("ref", "l", 0.5)
wire([a, (side("bas", "r")[0], a[1])])
label(gAB, a[1] + 0.22, "set\npoints")
# detect -> diagnose
wire([side("det", "b", 0.5), side("dia", "t", 0.5)])
# events: detect -> attention
a, b = side("det", "r", 0.62), side("att", "l", 0.62)
wire([a, b])
label((xB1 + xC0) / 2, a[1] + 0.14, "events")
# findings: diagnose -> attention through channel BC1
a, b = side("dia", "r", 0.5), side("att", "l", 0.3)
wire([a, (gBC1, a[1]), (gBC1, b[1]), b])
label(gBC1, (a[1] + b[1]) / 2, "findings", rot=90)
# verdicts: tests -> attention through channel BC2
a, b = side("ft", "r", 0.5), side("att", "l", 0.12)
wire([a, (gBC2, a[1]), (gBC2, b[1]), b])
label(gBC2, a[1] + 0.42 * (b[1] - a[1]), "test verdicts", rot=90)
# LLM column
wire([side("att", "b"), side("rsn", "t")])
wire([side("rsn", "b"), side("env", "t")])
wire([side("env", "b"), side("act", "t")])
# actions -> crew, BAS and people along the bottom and the left edge
a = side("act", "b", 0.5)
wire([a, (a[0], yBot1), (side("crew", "b", 0.5)[0], yBot1), side("crew", "b", 0.5)])
label((xB0 + xB1) / 2 + 0.3, yBot1, "work orders, set points, schedule overrides, replies")
wire([(side("crew", "b", 0.5)[0], yBot1), (xLeft, yBot1), (xLeft, side("bas", "l", 0.3)[1]), side("bas", "l", 0.3)])
wire([(xLeft, side("bas", "l", 0.3)[1]), (xLeft, side("ppl", "l", 0.5)[1]), side("ppl", "l", 0.5)])
# ---------------------------------------------------------------- checks
fig.canvas.draw()
ren = fig.canvas.get_renderer()
inv = ax.transData.inverted()
bad = []
for name, t in texts:
    bb = t.get_window_extent(ren)
    (x0, y0), (x1, y1) = inv.transform((bb.x0, bb.y0)), inv.transform((bb.x1, bb.y1))
    x, y, w, h = boxes[name]
    if x0 < x or x1 > x + w - 0.02 or y0 < y + 0.02 or y1 > y + h:
        bad.append(("text", name, t.get_text(), round(x1 - (x + w), 3), round(y0 - y, 3)))
def ext(t):
    bb = t.get_window_extent(ren)
    (x0, y0), (x1, y1) = inv.transform((bb.x0, bb.y0)), inv.transform((bb.x1, bb.y1))
    return x0, y0, x1, y1


for x0p, x1p, t in panels:
    x0, y0, x1, y1 = ext(t)
    if x1 > x1p - 0.05:
        bad.append(("panel heading too wide", t.get_text(), round(x1 - x1p, 3)))
for i, t in enumerate(labels):
    x0, y0, x1, y1 = ext(t)
    for n, (x, y, w, h) in boxes.items():
        if x0 < x + w and x < x1 and y0 < y + h and y < y1:
            bad.append(("label on box", t.get_text(), n))
    for u in labels[i + 1:]:
        a0, b0, a1, b1 = ext(u)
        if x0 < a1 and a0 < x1 and y0 < b1 and b0 < y1:
            bad.append(("labels overlap", t.get_text(), u.get_text()))
names = list(boxes)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        a, b = boxes[names[i]], boxes[names[j]]
        if a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]:
            bad.append(("overlap", names[i], names[j]))
eps = 0.01
for (p, q) in segs:
    for n, (x, y, w, h) in boxes.items():
        xs, ys = sorted([p[0], q[0]]), sorted([p[1], q[1]])
        # strictly inside the rectangle shrunk by eps (touching an edge is how connectors attach)
        if xs[1] > x + eps and xs[0] < x + w - eps and ys[1] > y + eps and ys[0] < y + h - eps:
            bad.append(("wire crosses", n, p, q))
if bad:
    raise SystemExit("layout problems:\n" + "\n".join(map(str, bad)))
OUT.mkdir(exist_ok=True)
fig.savefig(OUT / "fig_arch.png", dpi=300)
fig.savefig(OUT / "fig_arch.pdf")
print("ok")
