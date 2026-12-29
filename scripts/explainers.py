"""Animated explainers: one SVG per featured project that shows how it works.

Each is a 1200x440 panel in the neo-brutalist style: project facts on the left,
a looping diagram on the right. Every loop lasts T seconds and is split into
phases named in the top-right corner. CSS drives fades and movement, SMIL
drives typing and things moving along paths. Under prefers-reduced-motion
the diagram shows its main state, and alternate states (class "alt") hide.
"""

from __future__ import annotations

import math

from render import esc, fam, svg, text_w, wrap_px

W, H = 1200, 440
T = 9.0
SX, SY, SW, SH = 424, 22, 752, 396   # stage box
INK = "#111"


class Anim:
    """Collects keyframes for one SVG and hands out class names."""

    def __init__(self):
        self.css, self.n = [], 0

    def kf(self, frames: str, timing="ease-in-out", dur=T, delay=0.0, extra=""):
        self.n += 1
        name = f"a{self.n}"
        self.css.append(f"@keyframes {name}{{{frames}}}.{name}{{animation:{name} {dur}s {timing} {delay}s infinite both;{extra}}}")
        return name

    def win(self, a: float, b: float, f: float = 2.0) -> str:
        """Visible from a% to b% of the loop."""
        if a <= 0:
            return self.kf(f"0%,{b - f}%{{opacity:1}}{b}%,100%{{opacity:0}}")
        if b >= 100:
            return self.kf(f"0%,{a}%{{opacity:0}}{a + f}%,100%{{opacity:1}}")
        return self.kf(f"0%,{a}%{{opacity:0}}{a + f}%,{b - f}%{{opacity:1}}{b}%,100%{{opacity:0}}")

    def move(self, a, b, frm: str, to: str, back=True):
        """Transform from frm to to between a% and b%; returns to frm at the loop end."""
        end = f"97%{{transform:{to}}}100%{{transform:{frm}}}" if back else f"100%{{transform:{to}}}"
        return self.kf(f"0%,{a}%{{transform:{frm}}}{b}%,{end}")

    def style(self) -> str:
        return "\n".join(self.css)


def typing(uid, x, y, text, key, size, a, b, cls, steps=None):
    """Text typed out between a and b (fractions of the loop) with a SMIL clip."""
    w = text_w(text, key, size) + 6
    n = steps or max(1, len(text))
    times = [0, a] + [a + (b - a) * (i + 1) / n for i in range(n)] + [.97, 1]
    vals = [0, 0] + [w * (i + 1) / n for i in range(n)] + [w, 0]
    times = ";".join(f"{v:.4f}" for v in times)
    vals = ";".join(f"{v:.1f}" for v in vals)
    clip = (f'<clipPath id="{uid}"><rect x="{x - 2}" y="{y - size}" height="{size * 1.5}" width="{w:.1f}">'
            f'<animate attributeName="width" values="{vals}" keyTimes="{times}" dur="{T}s" calcMode="discrete" repeatCount="indefinite"/></rect></clipPath>')
    return clip, f'<text x="{x}" y="{y}" class="{cls}" clip-path="url(#{uid})">{esc(text)}</text>'


def packet(path, a, b, fill, r=6, square=True, begin=0.0):
    """A dot that travels along path between a and b (fractions of the loop)."""
    a = max(a, .001)
    shape = (f'<rect x="{-r}" y="{-r}" width="{2 * r}" height="{2 * r}" fill="{fill}" stroke="{INK}" stroke-width="2"' if square
             else f'<circle r="{r}" fill="{fill}" stroke="{INK}" stroke-width="2"')
    return (shape + ' opacity="0">'
            f'<animateMotion path="{path}" dur="{T}s" begin="{begin}s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;{a:.3f};{b:.3f};1" calcMode="linear"/>'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{a:.3f};{a + .005:.3f};{b:.3f};{b + .005:.3f};1" dur="{T}s" begin="{begin}s" repeatCount="indefinite"/>'
            + ("</rect>" if square else "</circle>"))


def box(x, y, w, h, fill, t, sw=3, sh=5, cls=""):
    shadow = f'<rect x="{x + sh}" y="{y + sh}" width="{w}" height="{h}" fill="{t["shadow"]}"/>' if sh else ""
    return f'<g class="{cls}">{shadow}<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{t["line"]}" stroke-width="{sw}"/></g>'


def cylinder(x, y, w, h, fill, t, label, cls=""):
    e = h * .16
    return (f'<g class="{cls}"><path d="M{x} {y + e}v{h - 2 * e}a{w / 2} {e} 0 0 0 {w} 0v-{h - 2 * e}" fill="{fill}" stroke="{t["line"]}" stroke-width="3"/>'
            f'<ellipse cx="{x + w / 2}" cy="{y + e}" rx="{w / 2}" ry="{e}" fill="{fill}" stroke="{t["line"]}" stroke-width="3"/>'
            f'<text x="{x + w / 2}" y="{y + h * .62}" text-anchor="middle" class="sm b" style="fill:{INK}">{esc(label)}</text></g>')


def check(x, y, s, color):
    return f'<path d="M{x} {y}l{s * .35} {s * .35} {s * .65}-{s * .7}" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="square"/>'


def cross(x, y, s, color):
    return f'<path d="M{x} {y}l{s} {s}M{x + s} {y}l-{s} {s}" stroke="{color}" stroke-width="3"/>'


def phases(A: Anim, labels, t):
    """Phase name in the stage's top-right corner, one per equal slice of the loop."""
    n = len(labels)
    out = []
    for i, lab in enumerate(labels):
        a, b = 100 * i / n, 100 * (i + 1) / n
        cls = A.win(a, b, 1.5)
        txt = f"{i + 1:02d} / {n:02d}  {lab}"
        w = text_w(txt, "spacemono-bold", 13) + 24
        out.append(f'<g class="{cls}{" alt" if i else ""}"><rect x="{SX + SW - w - 14}" y="{SY + 12}" width="{w:.0f}" height="26" fill="{t["a1"]}" stroke="{t["line"]}" stroke-width="2.5"/>'
                   f'<text x="{SX + SW - 26}" y="{SY + 30}" text-anchor="end" class="sm b" style="fill:{INK}">{esc(txt)}</text></g>')
    # progress bar along the stage bottom
    bar = A.kf("from{transform:scaleX(0)}to{transform:scaleX(1)}", timing="linear", extra="transform-box:fill-box;transform-origin:left")
    out.append(f'<rect x="{SX + 3}" y="{SY + SH - 9}" width="{SW - 6}" height="6" fill="{t["a1"]}" class="{bar} motion"/>')
    return "".join(out)


def frame(t, p, stage: str, A: Anim, labels) -> str:
    """Left column with the project's facts + the stage with its diagram."""
    title_lines = wrap_px(p["title"].upper(), "archivo", 30, 350)
    tl = "".join(f'<text x="34" y="{108 + i * 36}" class="title">{esc(l)}</text>' for i, l in enumerate(title_lines))
    y = 108 + len(title_lines) * 36 + 4
    desc = wrap_px(p["desc"], "spacemono", 13.5, 350)
    dl = "".join(f'<text x="34" y="{y + i * 21}" class="desc">{esc(l)}</text>' for i, l in enumerate(desc))
    y += len(desc) * 21 + 16
    metric = f'<text x="34" y="{y}" class="metric">→ {esc(p["metric"])}</text>'
    chips, cx, cy = [], 34, y + 22
    for tech in p["tech"]:
        w = 18 + text_w(tech, "spacemono", 12)
        if cx + w > 390:
            cx, cy = 34, cy + 32
        chips.append(f'<g transform="translate({cx:.0f},{cy})"><rect width="{w:.0f}" height="24" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="2"/><text x="{w / 2:.0f}" y="16.5" text-anchor="middle" class="chip">{esc(tech)}</text></g>')
        cx += w + 8
    kick_w = text_w(p["kicker"], "spacemono-bold", 12, 1) + 20
    nudge = A.kf("0%,100%{transform:translateX(0)}50%{transform:translateX(5px)}", dur=1.8)
    phase_svg = phases(A, labels, t)  # before A.style() is read below
    body = f"""<defs><pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.5" fill="{t['dot']}"/></pattern></defs>
<style>
.title{{font:30px {fam('archivo')};fill:{t['text']}}}
.desc{{font:13.5px {fam('spacemono')};fill:{t['muted']}}}
.metric{{font:13.5px {fam('spacemono-bold')};fill:{t['warn']}}}
.chip{{font:12px {fam('spacemono')};fill:{t['text']}}}
.kick{{font:12px {fam('spacemono-bold')};fill:{INK};letter-spacing:1px}}
.sm{{font:13px {fam('spacemono')};fill:{t['text']}}}.b{{font-family:{fam('spacemono-bold')}}}
.lbl{{font:14px {fam('archivo')};fill:{t['text']}}}
.ink{{fill:{INK}}}.mut{{fill:{t['muted']}}}
{A.style()}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.alt,.motion{{display:none}}}}
</style>
<rect x="9" y="9" width="{W - 12}" height="{H - 12}" fill="{t['shadow']}"/>
<rect x="2.5" y="2.5" width="{W - 12}" height="{H - 12}" fill="{t['panel']}" stroke="{t['line']}" stroke-width="5"/>
<rect x="34" y="40" width="{kick_w:.0f}" height="28" fill="{t['a1']}" stroke="{t['line']}" stroke-width="2.5"/>
<text x="44" y="59" class="kick">{esc(p['kicker'])}</text>
{tl}{dl}{metric}{''.join(chips)}
<text x="34" y="{H - 44}" class="lbl">VIEW PROJECT</text><g class="{nudge}"><path d="M{36 + text_w('VIEW PROJECT', 'archivo', 14) + 10:.0f} {H - 49}h22m-8-8 8 8-8 8" fill="none" stroke="{t['text']}" stroke-width="3"/></g>
<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="{t['bg0']}" stroke="{t['line']}" stroke-width="4"/>
<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="url(#dots)"/>
<text x="{SX + 18}" y="{SY + 30}" class="sm b mut">HOW IT WORKS</text>
{stage}
{phase_svg}"""
    return svg(W, H, body, f"{p['title']}, animated explainer: {p['desc']}", ("archivo", "spacemono", "spacemono-bold"))


# =========================================================================== 1. irrigation


def irrigation(t, p):
    A = Anim()
    soil_y = 336
    nodes = [480, 590, 700]
    s = []
    # soil + plants
    s.append(f'<rect x="{SX + 4}" y="{soil_y}" width="372" height="{SY + SH - 4 - soil_y - 8}" fill="{t["soil"]}"/>')
    s.append(f'<line x1="{SX + 4}" x2="{SX + 376}" y1="{soil_y}" y2="{soil_y}" stroke="{t["line"]}" stroke-width="3"/>')
    for x in [450, 535, 645, 755]:
        sway = A.kf("0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}", dur=3.2, delay=x % 7 / 10, extra="transform-box:fill-box;transform-origin:bottom")
        s.append(f'<g class="{sway}"><path d="M{x} {soil_y}v-26m0 10q-14-4-16-18q14 2 16 18m0-6q14-4 16-18q-14 2-16 18" fill="{t["leaf"]}" stroke="{t["line"]}" stroke-width="2"/></g>')
    # sensor nodes + LoRa waves (phase 1)
    waves = A.win(0, 34)
    for i, x in enumerate(nodes):
        s.append(f'<line x1="{x}" x2="{x}" y1="{soil_y + 30}" y2="{soil_y - 50}" stroke="{t["line"]}" stroke-width="3"/>')
        s.append(box(x - 20, soil_y - 76, 40, 28, t["a3"], t, sw=2.5, sh=3))
        s.append(f'<text x="{x}" y="{soil_y - 57}" text-anchor="middle" class="sm b ink">N{i + 1}</text>')
        for k in range(3):
            pulse = A.kf("0%{opacity:0;transform:scale(.6)}30%{opacity:1}100%{opacity:0;transform:scale(1.25)}", dur=1.5, delay=k * .5 + i * .2,
                         extra="transform-box:fill-box;transform-origin:bottom")
            r = 12 + k * 9
            s.append(f'<g class="{waves}"><path d="M{x - r} {soil_y - 84}a{r} {r} 0 0 1 {2 * r} 0" fill="none" stroke="{t["a3"]}" stroke-width="2.5" class="{pulse}"/></g>')
    # edge controller with a tiny MLP
    ex, ey, ew, eh = 800, 74, 168, 124
    s.append(box(ex, ey, ew, eh, t["panel"], t))
    s.append(f'<rect x="{ex}" y="{ey}" width="{ew}" height="26" fill="{t["a1"]}" stroke="{t["line"]}" stroke-width="3"/><text x="{ex + 10}" y="{ey + 18}" class="sm b ink">ESP32 · INT8 MLP</text>')
    cols = [(ex + 30, 4), (ex + 84, 5), (ex + 138, 3)]
    pts = [[(cx, ey + 44 + (eh - 56) * (i + .5) / n) for i in range(n)] for cx, n in cols]
    for c in range(2):
        for (x1, y1) in pts[c]:
            for (x2, y2) in pts[c + 1]:
                s.append(f'<line x1="{x1}" y1="{y1:.0f}" x2="{x2}" y2="{y2:.0f}" stroke="{t["muted"]}" stroke-width="1" stroke-opacity=".6"/>')
    think = A.kf("0%,33%{opacity:.25}40%,48%{opacity:1}52%,58%{opacity:.4}62%,66%{opacity:1}72%,100%{opacity:.25}")
    for c, col in enumerate(pts):
        for j, (x, y) in enumerate(col):
            s.append(f'<circle cx="{x}" cy="{y:.0f}" r="6" fill="{[t["a3"], t["a2"], t["a1"]][c]}" stroke="{t["line"]}" stroke-width="2" class="{think}" style="animation-delay:{c * .25 + j * .05:.2f}s"/>')
    # packets: nodes -> controller (phase 1)
    for i, x in enumerate(nodes):
        path = f"M{x} {soil_y - 76} C{x} {ey + 40} {ex - 60} {ey + 62} {ex} {ey + 62}"
        s.append(f'<path d="{path}" fill="none" stroke="{t["muted"]}" stroke-width="1.5" stroke-dasharray="4 6"/>')
        for k in range(2):
            s.append(packet(path, .02 + k * .13 + i * .03, .14 + k * .13 + i * .03, t["a3"], r=5))
    # forecast chart (phase 2 draws the forecast)
    cx0, cy0, cw, ch = 990, 74, 172, 124
    s.append(box(cx0, cy0, cw, ch, t["panel"], t))
    s.append(f'<text x="{cx0 + 10}" y="{cy0 + 20}" class="sm b">MOISTURE +6H</text>')
    thr = cy0 + 98
    s.append(f'<line x1="{cx0 + 8}" x2="{cx0 + cw - 8}" y1="{thr}" y2="{thr}" stroke="{t["a2"]}" stroke-width="2.5" stroke-dasharray="6 4"/>')
    s.append(f'<text x="{cx0 + cw - 10}" y="{thr - 6}" text-anchor="end" class="sm b" style="fill:{t["a2"]};font-size:11px">TOO DRY</text>')
    past = f"M{cx0 + 10} {cy0 + 46} L{cx0 + 40} {cy0 + 52} L{cx0 + 70} {cy0 + 58} L{cx0 + 86} {cy0 + 64}"
    fut = f"M{cx0 + 86} {cy0 + 64} L{cx0 + 114} {cy0 + 76} L{cx0 + 140} {cy0 + 90} L{cx0 + 162} {cy0 + 100}"
    s.append(f'<path d="{past}" fill="none" stroke="{t["text"]}" stroke-width="3"/>')
    draw = A.kf("0%,34%{stroke-dashoffset:120}60%,100%{stroke-dashoffset:0}")
    s.append(f'<path d="{fut}" fill="none" stroke="{t["warn"]}" stroke-width="3.5" stroke-dasharray="120" class="{draw}"/>')
    hit = A.win(58, 100)
    s.append(f'<g class="{hit}"><circle cx="{cx0 + 162}" cy="{cy0 + 100}" r="7" fill="{t["a2"]}" stroke="{t["line"]}" stroke-width="2"/></g>')
    # pipe, valve, drippers (phase 3)
    py = 290
    vx = 884
    s.append(f'<path d="M{vx} {ey + eh} V{py} H{SX + 30}" fill="none" stroke="{t["line"]}" stroke-width="9"/>')
    s.append(f'<path d="M{vx} {ey + eh} V{py} H{SX + 30}" fill="none" stroke="{t["panel2"]}" stroke-width="4"/>')
    flow = A.kf("0%,66%{opacity:0;stroke-dashoffset:0}68%,97%{opacity:1}100%{opacity:0;stroke-dashoffset:-60}", timing="linear")
    s.append(f'<path d="M{vx} {ey + eh} V{py} H{SX + 30}" fill="none" stroke="{t["a3"]}" stroke-width="4" stroke-dasharray="10 10" class="{flow}"/>')
    closed, opened = A.win(0, 66), A.win(66, 100)
    s.append(f'<g transform="translate({vx},{py - 52})"><path d="M-16 -12 L16 12 V-12 L-16 12z" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="3"/>'
             f'<g class="{opened} alt"><path d="M-16 -12 L16 12 V-12 L-16 12z" fill="{t["a3"]}" stroke="{t["line"]}" stroke-width="3"/></g></g>')
    s.append(f'<g class="{closed}"><text x="{vx + 26}" y="{py - 46}" class="sm b">VALVE CLOSED</text></g>'
             f'<g class="{opened} alt"><text x="{vx + 26}" y="{py - 46}" class="sm b" style="fill:{t["a3"]}">VALVE OPEN</text></g>')
    drips = A.win(67, 98)
    for x in [450, 535, 645, 755]:
        for k in range(2):
            drop = A.kf(f"0%{{transform:translateY(0);opacity:1}}85%{{opacity:1}}100%{{transform:translateY({soil_y - py - 12}px);opacity:0}}", timing="ease-in", dur=.8, delay=k * .4 + x % 5 / 10)
            s.append(f'<g class="{drips} alt"><path d="M{x + 12} {py + 6}q5 8 0 12q-5-4 0-12z" fill="{t["a3"]}" stroke="{t["line"]}" stroke-width="1.5" class="{drop}"/></g>')
    # soil moisture gauge: dries during 1-2, refills in 3
    gx, gy, gw, gh = 1010, 248, 150, 34
    s.append(f'<text x="{gx}" y="{gy - 10}" class="sm b">SOIL MOISTURE</text>')
    s.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="3"/>')
    level = A.kf("0%{transform:scaleX(.62)}66%{transform:scaleX(.36)}90%,97%{transform:scaleX(.8)}100%{transform:scaleX(.62)}", extra="transform-box:fill-box;transform-origin:left")
    s.append(f'<rect x="{gx + 4}" y="{gy + 4}" width="{gw - 8}" height="{gh - 8}" fill="{t["a3"]}" class="{level}"/>')
    s.append(f'<line x1="{gx + 4 + (gw - 8) * .3:.0f}" x2="{gx + 4 + (gw - 8) * .3:.0f}" y1="{gy - 4}" y2="{gy + gh + 4}" stroke="{t["a2"]}" stroke-width="3"/>')
    s.append(f'<g class="{A.win(66, 100)} alt"><text x="{gx}" y="{gy + gh + 26}" class="sm b" style="fill:{t["a3"]}">WATERED EARLY</text></g>')
    s.append(f'<g class="{A.win(0, 66)}"><text x="{gx}" y="{gy + gh + 26}" class="sm mut">drying out…</text></g>')
    return frame(t, p, "".join(s), A, ["SENSE", "FORECAST", "WATER EARLY"])


# =========================================================================== 2. wisdom tree


def wisdom(t, p):
    A = Anim()
    s = []
    wx, wy, ww, wh = 450, 70, 290, 226
    s.append(box(wx, wy, ww, wh, t["panel"], t))
    s.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="28" fill="{t["a1"]}" stroke="{t["line"]}" stroke-width="3"/>'
             f'<text x="{wx + 10}" y="{wy + 19}" class="sm b ink">DESKTOP APP · CLASS 3</text>')
    rows = ["Student 014 · present", "Student 015 · late", "Quiz: Shapes · 18/20", "Report card · PDF"]
    for i, r in enumerate(rows):
        y = wy + 44 + i * 44
        a = 4 + i * 9
        show = A.win(a, 97)
        s.append(f'<g class="{show}{" alt" if i > 1 else ""}"><rect x="{wx + 12}" y="{y}" width="{ww - 24}" height="34" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="2"/>'
                 f'<text x="{wx + 22}" y="{y + 22}" class="sm">{esc(r)}</text>'
                 f'<g class="{A.win(a, 52)}"><rect x="{wx + ww - 92}" y="{y + 7}" width="66" height="20" fill="{t["a2"]}" stroke="{t["line"]}" stroke-width="2"/><text x="{wx + ww - 59}" y="{y + 21}" text-anchor="middle" class="sm b ink" style="font-size:11px">QUEUED</text></g>'
                 f'<g class="{A.win(54 + i * 4, 97)} alt"><rect x="{wx + ww - 92}" y="{y + 7}" width="66" height="20" fill="{t["a1"]}" stroke="{t["line"]}" stroke-width="2"/><text x="{wx + ww - 59}" y="{y + 21}" text-anchor="middle" class="sm b ink" style="font-size:11px">SYNCED</text></g></g>')
    # local sqlite
    blink = A.kf("0%,100%{opacity:1}" + "".join(f"{4 + i * 9}%{{opacity:1}}{6 + i * 9}%{{opacity:.45}}{8 + i * 9}%{{opacity:1}}" for i in range(4)))
    s.append(cylinder(wx + 70, 318, 150, 70, t["a3"], t, "SQLITE · LOCAL", cls=blink))
    s.append(f'<path d="M{wx + 145} {wy + wh} V318" stroke="{t["line"]}" stroke-width="3" stroke-dasharray="5 5"/>')
    # link + status
    lx1, lx2, ly = wx + ww + 10, 900, 140
    link = f"M{lx1} {ly} H{lx2}"
    s.append(f'<path d="{link}" stroke="{t["muted"]}" stroke-width="3" stroke-dasharray="8 7"/>')
    off, on = A.win(0, 50), A.win(50, 100)
    mx = (lx1 + lx2) / 2
    s.append(f'<g class="{off}"><rect x="{mx - 56}" y="{ly - 18}" width="112" height="36" fill="{t["a2"]}" stroke="{t["line"]}" stroke-width="3"/>{cross(mx - 44, ly - 7, 14, INK)}<text x="{mx + 8}" y="{ly + 6}" text-anchor="middle" class="sm b ink">OFFLINE</text></g>')
    s.append(f'<g class="{on} alt"><rect x="{mx - 56}" y="{ly - 18}" width="112" height="36" fill="{t["a1"]}" stroke="{t["line"]}" stroke-width="3"/>{check(mx - 46, ly - 1, 16, INK)}<text x="{mx + 10}" y="{ly + 6}" text-anchor="middle" class="sm b ink">ONLINE</text></g>')
    for k in range(4):
        s.append(packet(link, .54 + k * .06, .64 + k * .06, t["a1"], r=6))
    # cloud
    cxx, cyy = 1000, 136
    cloud = f"M{cxx - 70} {cyy + 26} a26 26 0 0 1 8-50 a36 36 0 0 1 66-16 a30 30 0 0 1 54 18 a24 24 0 0 1 4 48 z"
    s.append(f'<path d="{cloud}" fill="{t["shadow"]}" transform="translate(5 5)"/><path d="{cloud}" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="3"/>')
    s.append(f'<text x="{cxx + 4}" y="{cyy + 12}" text-anchor="middle" class="sm b">SUPABASE</text>')
    # dashboard
    dx, dy, dw, dh = 900, 214, 258, 180
    s.append(box(dx, dy, dw, dh, t["panel"], t))
    s.append(f'<rect x="{dx}" y="{dy}" width="{dw}" height="28" fill="{t["a3"]}" stroke="{t["line"]}" stroke-width="3"/><text x="{dx + 10}" y="{dy + 19}" class="sm b ink">WEB DASHBOARD</text>')
    s.append(f'<path d="M{cxx + 4} {cyy + 26} V{dy}" stroke="{t["line"]}" stroke-width="3" stroke-dasharray="5 5"/>')
    for i, hgt in enumerate([.55, .8, .4, .95, .7]):
        bx = dx + 22 + i * 46
        grow = A.kf(f"0%,{56 + i * 3}%{{transform:scaleY(.15)}}{70 + i * 3}%,96%{{transform:scaleY({hgt})}}100%{{transform:scaleY(.15)}}",
                    extra="transform-box:fill-box;transform-origin:bottom")
        s.append(f'<rect x="{bx}" y="{dy + 44}" width="30" height="120" fill="{[t["a1"], t["a2"], t["a3"]][i % 3]}" stroke="{t["line"]}" stroke-width="2.5" class="{grow}"/>')
    s.append(f'<line x1="{dx + 14}" x2="{dx + dw - 14}" y1="{dy + 164}" y2="{dy + 164}" stroke="{t["line"]}" stroke-width="3"/>')
    return frame(t, p, "".join(s), A, ["WORK OFFLINE", "SYNC WHEN ONLINE"])


# =========================================================================== 3. lyricist


def lyricist(t, p):
    A = Anim()
    s, defs = [], []
    bx, by, bw, bh = 446, 66, 708, 50
    s.append(box(bx, by, bw, bh, t["panel"], t))
    # mic + waveform (listening)
    s.append(f'<rect x="{bx + 14}" y="{by + 10}" width="30" height="30" fill="{t["a2"]}" stroke="{t["line"]}" stroke-width="2.5"/>'
             f'<path d="M{bx + 29} {by + 16}v12m-6-4a6 6 0 0 0 12 0" fill="none" stroke="{INK}" stroke-width="2.5"/>')
    listen = A.win(0, 30)
    for i in range(5):
        bar = A.kf("0%,100%{transform:scaleY(.3)}50%{transform:scaleY(1)}", dur=.6, delay=i * .1, extra="transform-box:fill-box;transform-origin:center")
        s.append(f'<g class="{listen}"><rect x="{bx + 52 + i * 7}" y="{by + 14}" width="4" height="22" fill="{t["a2"]}" class="{bar}"/></g>')
    clip, typed = typing("q", bx + 104, by + 32, "we will rok you", "spacemono-bold", 18, .03, .26, "query")
    defs.append(clip)
    s.append(typed)
    fix = A.win(30, 97)
    pill = "did you mean: we will rock you"
    pw = text_w(pill, "spacemono-bold", 12.5) + 22
    s.append(f'<g class="{fix} alt"><rect x="{bx + bw - pw - 12}" y="{by + 12}" width="{pw:.0f}" height="26" fill="{t["a1"]}" stroke="{t["line"]}" stroke-width="2.5"/><text x="{bx + bw - pw / 2 - 12:.0f}" y="{by + 30}" text-anchor="middle" class="sm b ink" style="font-size:12.5px">{pill}</text></g>')
    # pipeline
    py = 140
    stages = [("TOKENIZE", 446, 200), ("INVERTED INDEX", 676, 250), ("RANK", 956, 198)]
    for name, x, w in stages:
        s.append(box(x, py, w, 30, t["a3"], t, sw=2.5, sh=4))
        s.append(f'<text x="{x + w / 2}" y="{py + 20}" text-anchor="middle" class="sm b ink">{name}</text>')
    for (_, x1, w1), (_, x2, _) in zip(stages, stages[1:]):
        s.append(f'<path d="M{x1 + w1 + 4} {py + 15}h{x2 - x1 - w1 - 14}m-6-6 6 6-6 6" fill="none" stroke="{t["line"]}" stroke-width="3"/>')
    tokens = ["we", "will", "rock", "you"]
    tx = 456
    for i, tok in enumerate(tokens):
        w = text_w(tok, "spacemono-bold", 13) + 16
        pop = A.kf(f"0%,{33 + i * 3}%{{opacity:0;transform:translateY(-14px)}}{37 + i * 3}%,95%{{opacity:1;transform:none}}100%{{opacity:0}}")
        s.append(f'<g class="{pop}{" alt" if i else ""}"><rect x="{tx:.0f}" y="{py + 44}" width="{w:.0f}" height="24" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="2"/><text x="{tx + w / 2:.0f}" y="{py + 61}" text-anchor="middle" class="sm b">{tok}</text></g>')
        tx += w + 6
    # barrels
    for i, lab in enumerate(["a–f", "g–m", "n–s", "t–z"]):
        x = 684 + i * 60
        hot = A.kf("0%,40%{fill:" + t["panel"] + "}46%,58%{fill:" + t["a1"] + "}66%,100%{fill:" + t["panel"] + "}", delay=[0, 0, .25, .5][i] if i else .12)
        e = 7
        s.append(f'<path d="M{x} {py + 46 + e}v34a24 {e} 0 0 0 48 0v-34" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="2.5" class="{hot}"/><ellipse cx="{x + 24}" cy="{py + 46 + e}" rx="24" ry="{e}" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="2.5" class="{hot}"/>'
                 f'<text x="{x + 24}" y="{py + 82}" text-anchor="middle" class="sm" style="font-size:11px">{lab}</text>')
    # memory badge
    s.append(f'<text x="964" y="{py + 60}" class="sm mut">RAM</text><rect x="1004" y="{py + 47}" width="140" height="18" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="2.5"/>'
             f'<rect x="1008" y="{py + 51}" width="34" height="10" fill="{t["a2"]}"/><text x="1050" y="{py + 61}" class="sm b" style="font-size:11px">&lt; 40 MB</text>')
    # results
    results = [("We Will Rock You", "Queen", .94), ("Rock You Like a Hurricane", "Scorpions", .41), ("You Will Be Found", "Dear Evan Hansen", .22)]
    for i, (song, artist, score) in enumerate(results):
        y = 254 + i * 46
        show = A.kf(f"0%,{66 + i * 4}%{{opacity:0;transform:translateX(-20px)}}{72 + i * 4}%,96%{{opacity:1;transform:none}}100%{{opacity:0}}")
        bar = A.kf(f"0%,{68 + i * 4}%{{transform:scaleX(0)}}{80 + i * 4}%,96%{{transform:scaleX({score})}}100%{{transform:scaleX(0)}}", extra="transform-box:fill-box;transform-origin:left")
        hi = t["a1"] if i == 0 else t["panel"]
        s.append(f'<g class="{show}{" alt" if i else ""}"><rect x="446" y="{y}" width="708" height="38" fill="{hi}" stroke="{t["line"]}" stroke-width="2.5"/>'
                 f'<text x="462" y="{y + 25}" class="sm b" style="{"fill:" + INK if i == 0 else ""}">{i + 1}. {esc(song)}</text>'
                 f'<text x="760" y="{y + 25}" class="sm" style="fill:{INK if i == 0 else t["muted"]}">{esc(artist)}</text>'
                 f'<rect x="960" y="{y + 12}" width="140" height="14" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="2"/>'
                 f'<rect x="962" y="{y + 14}" width="136" height="10" fill="{t["a2"]}" class="{bar}"/>'
                 f'<text x="1144" y="{y + 25}" text-anchor="end" class="sm b" style="font-size:11px;{"fill:" + INK if i == 0 else ""}">{score:.2f}</text></g>')
    body = "<defs>" + "".join(defs) + f"</defs><style>.query{{font:18px {fam('spacemono-bold')};fill:{t['text']}}}</style>" + "".join(s)
    return frame(t, p, body, A, ["LISTEN & TYPE", "FIX & LOOK UP", "RANK"])


# =========================================================================== 4. storemaker


def storemaker(t, p):
    A = Anim()
    s = []
    # templates
    s.append(f'<text x="448" y="84" class="sm b">TEMPLATES</text>')
    for i in range(3):
        y = 96 + i * 98
        s.append(box(448, y, 130, 84, t["panel"], t, sw=2.5, sh=4))
        s.append(f'<rect x="458" y="{y + 10}" width="110" height="14" fill="{[t["a3"], t["a2"], t["a1"]][i]}"/>'
                 f'<rect x="458" y="{y + 32}" width="50" height="40" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="1.5"/>'
                 f'<rect x="516" y="{y + 32}" width="52" height="18" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="1.5"/>'
                 f'<rect x="516" y="{y + 54}" width="52" height="18" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="1.5"/>')
    sel = A.kf("0%{transform:translateY(0)}10%,28%{transform:translateY(98px)}33%,97%{transform:translateY(98px)}100%{transform:translateY(0)}")
    s.append(f'<rect x="440" y="88" width="146" height="100" fill="none" stroke="{t["a2"]}" stroke-width="5" class="{sel}"/>')
    # store window
    sx, sy, sw, sh = 610, 70, 316, 330
    s.append(box(sx, sy, sw, sh, t["panel"], t))
    s.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="26" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="3"/>' + "".join(f'<circle cx="{sx + 16 + i * 14}" cy="{sy + 13}" r="4" fill="{t["line"]}"/>' for i in range(3))
             + f'<text x="{sx + 60}" y="{sy + 18}" class="sm" style="font-size:11px">your-store.shop</text>')
    blocks = [("nav", sx + 12, sy + 36, sw - 24, 22, t["a2"]), ("hero", sx + 12, sy + 66, sw - 24, 84, t["a1"])]
    for i, (_, x, y, w, h, c) in enumerate(blocks):
        drop = A.kf(f"0%,{33 + i * 5}%{{opacity:0;transform:translateY(-30px)}}{39 + i * 5}%,96%{{opacity:1;transform:none}}100%{{opacity:0}}", timing="cubic-bezier(.3,1.5,.5,1)")
        s.append(f'<g class="{drop}{" alt" if i else ""}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="{t["line"]}" stroke-width="2.5"/>'
                 + (f'<text x="{x + 16}" y="{y + 38}" class="lbl" style="fill:{INK};font-size:20px">SUMMER DROP</text><rect x="{x + 16}" y="{y + 50}" width="90" height="22" fill="{INK}"/><text x="{x + 61}" y="{y + 65}" text-anchor="middle" class="sm b" style="fill:{t["a1"]};font-size:11px">SHOP NOW</text>' if i else "")
                 + "</g>")
    for i in range(3):
        x = sx + 12 + i * 100
        drop = A.kf(f"0%,{44 + i * 4}%{{opacity:0;transform:translateY(-40px)}}{51 + i * 4}%,96%{{opacity:1;transform:none}}100%{{opacity:0}}", timing="cubic-bezier(.3,1.6,.5,1)")
        s.append(f'<g class="{drop} alt"><rect x="{x}" y="{sy + 162}" width="92" height="150" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="2.5"/>'
                 f'<rect x="{x + 10}" y="{sy + 172}" width="72" height="60" fill="{[t["a3"], t["a2"], t["a1"]][i]}" stroke="{t["line"]}" stroke-width="2"/>'
                 f'<rect x="{x + 10}" y="{sy + 242}" width="56" height="8" fill="{t["muted"]}"/><rect x="{x + 10}" y="{sy + 256}" width="32" height="8" fill="{t["muted"]}"/>'
                 f'<rect x="{x + 10}" y="{sy + 276}" width="72" height="24" fill="{INK}"/><text x="{x + 46}" y="{sy + 292}" text-anchor="middle" class="sm b" style="fill:#fff;font-size:10.5px">ADD TO CART</text></g>')
    # cursor clicks add to cart on product 2
    cur = A.kf(f"0%,66%{{transform:translate(200px,60px);opacity:0}}68%{{opacity:1}}74%,78%{{transform:translate(0,0)}}76%{{transform:translate(0,0) scale(.85)}}90%{{opacity:1}}96%,100%{{opacity:0;transform:translate(0,0)}}")
    cx, cy = sx + 150, sy + 290
    s.append(f'<g class="{cur} motion"><path d="M{cx} {cy}l0 24 6-6 5 11 5-2-5-11 9 0z" fill="#fff" stroke="{INK}" stroke-width="2"/></g>')
    # backend
    s.append(box(956, 90, 200, 56, t["a3"], t))
    s.append(f'<text x="1056" y="114" text-anchor="middle" class="sm b ink">GO · GIN API</text><text x="1056" y="134" text-anchor="middle" class="sm ink" style="font-size:11px">JWT · roles · orders</text>')
    s.append(cylinder(986, 196, 140, 76, t["a1"], t, "POSTGRES"))
    s.append(f'<path d="M1056 146 V196" stroke="{t["line"]}" stroke-width="3" stroke-dasharray="5 5"/>')
    order = f"M{sx + 200} {sy + 290} C 940 {sy + 290} 900 118 956 118"
    s.append(f'<path d="{order}" fill="none" stroke="{t["muted"]}" stroke-width="2" stroke-dasharray="5 6"/>')
    s.append(packet(order, .76, .84, t["a2"], r=7))
    s.append(packet("M1056 146 V214", .84, .88, t["a2"], r=6))
    toast = A.kf("0%,88%{opacity:0;transform:translateY(16px)}91%,97%{opacity:1;transform:none}100%{opacity:0}")
    s.append(f'<g class="{toast} alt">{box(956, 312, 200, 48, t["panel"], t, sh=4)}{check(970, 338, 16, t["a3"])}<text x="996" y="342" class="sm b">ORDER #1042</text></g>')
    return frame(t, p, "".join(s), A, ["PICK A TEMPLATE", "STORE BUILDS ITSELF", "TAKE ORDERS"])


# =========================================================================== 5. 3d customizer


def customizer(t, p):
    A = Anim()
    s = []
    colors = [t["a1"], t["a2"], t["a3"], "#2b2b2b"]
    n = len(colors)

    def cycle(shade):  # face colour steps through the swatches
        frames = "".join(f"{100 * i / n:.1f}%,{100 * (i + 1) / n - 3:.1f}%{{fill:{c}}}" for i, c in enumerate(colors)) + f"100%{{fill:{colors[0]}}}"
        return A.kf(frames)

    cx, cy, r = 720, 232, 92
    top = f"M{cx} {cy - r} L{cx + r * .87:.0f} {cy - r / 2:.0f} L{cx} {cy} L{cx - r * .87:.0f} {cy - r / 2:.0f}z"
    left = f"M{cx - r * .87:.0f} {cy - r / 2:.0f} L{cx} {cy} L{cx} {cy + r} L{cx - r * .87:.0f} {cy + r / 2:.0f}z"
    right = f"M{cx} {cy} L{cx + r * .87:.0f} {cy - r / 2:.0f} L{cx + r * .87:.0f} {cy + r / 2:.0f} L{cx} {cy + r}z"
    bob = A.kf("0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}", dur=3)
    face = cycle(0)
    # turntable
    spin = A.kf("to{transform:rotate(360deg)}", timing="linear", dur=12, extra="transform-box:fill-box;transform-origin:center")
    s.append(f'<ellipse cx="{cx}" cy="{cy + r + 26}" rx="150" ry="34" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-width="3"/>')
    s.append(f'<g transform="translate({cx} {cy + r + 26}) scale(1 .227)"><circle r="128" fill="none" stroke="{t["muted"]}" stroke-width="10" stroke-dasharray="30 22" class="{spin}"/></g>')
    s.append(f'<g class="{bob}"><path d="{top}" class="{face}" stroke="{t["line"]}" stroke-width="3.5" stroke-linejoin="round"/>'
             f'<path d="{left}" class="{face}" stroke="{t["line"]}" stroke-width="3.5" stroke-linejoin="round"/><path d="{left}" fill="#000" opacity=".18"/>'
             f'<path d="{right}" class="{face}" stroke="{t["line"]}" stroke-width="3.5" stroke-linejoin="round"/><path d="{right}" fill="#000" opacity=".36"/>'
             f'<path d="{top}" fill="none" stroke="{t["line"]}" stroke-width="3.5" stroke-linejoin="round"/>')
    shine = A.kf("0%,20%{transform:translateX(-140px);opacity:0}30%{opacity:.6}50%,100%{transform:translateX(140px);opacity:0}", dur=4.5)
    s.append(f'<clipPath id="cl"><path d="{left}"/><path d="{right}"/><path d="{top}"/></clipPath><g clip-path="url(#cl)"><rect x="{cx - 30}" y="{cy - r}" width="26" height="{2 * r}" fill="#fff" class="{shine} motion" transform="skewX(-20)"/></g></g>')
    # orbit arrows
    s.append(f'<path d="M{cx - 150} {cy - 40} a150 60 0 0 1 60 -64" fill="none" stroke="{t["muted"]}" stroke-width="2.5" stroke-dasharray="6 6"/><path d="M{cx - 96} {cy - 106}l8 2-4 8" fill="none" stroke="{t["muted"]}" stroke-width="2.5"/>')
    s.append(f'<text x="{cx - 190}" y="{cy - 60}" class="sm mut" style="font-size:11px">orbit</text>')
    # panel
    px, py, pw, ph = 956, 64, 200, 284
    s.append(box(px, py, pw, ph, t["panel"], t))
    s.append(f'<rect x="{px}" y="{py}" width="{pw}" height="28" fill="{t["a1"]}" stroke="{t["line"]}" stroke-width="3"/><text x="{px + 10}" y="{py + 19}" class="sm b ink">CUSTOMIZE</text>')
    s.append(f'<text x="{px + 14}" y="{py + 52}" class="sm b">COLOR</text>')
    for i, c in enumerate(colors):
        s.append(f'<rect x="{px + 14 + i * 44}" y="{py + 62}" width="34" height="34" fill="{c}" stroke="{t["line"]}" stroke-width="2.5"/>')
    ring = A.kf("".join(f"{100 * i / n:.1f}%,{100 * (i + 1) / n - 3:.1f}%{{transform:translateX({i * 44}px)}}" for i in range(n)) + "100%{transform:translateX(0)}")
    s.append(f'<rect x="{px + 8}" y="{py + 56}" width="46" height="46" fill="none" stroke="{t["text"]}" stroke-width="3" class="{ring}"/>')
    for i, (lab, a, b) in enumerate([("METALNESS", .2, .8), ("ROUGHNESS", .7, .3), ("LIGHT", .4, .9)]):
        y = py + 128 + i * 44
        knob = A.kf(f"0%,100%{{transform:translateX({a * 150:.0f}px)}}50%{{transform:translateX({b * 150:.0f}px)}}", dur=6 + i)
        s.append(f'<text x="{px + 14}" y="{y}" class="sm" style="font-size:11px">{lab}</text><line x1="{px + 18}" x2="{px + 182}" y1="{y + 14}" y2="{y + 14}" stroke="{t["line"]}" stroke-width="3"/>'
                 f'<rect x="{px + 12}" y="{y + 6}" width="14" height="16" fill="{t["a2"]}" stroke="{t["line"]}" stroke-width="2" class="{knob}"/>')
    s.append(f'<rect x="{px + 14}" y="{py + 252}" width="{pw - 28}" height="24" fill="{INK}"/><text x="{px + pw / 2}" y="{py + 268}" text-anchor="middle" class="sm b" style="fill:{t["a1"]};font-size:11.5px">SNAPSHOT</text>')
    # flash + saved strip
    flash = A.kf("0%,88%{opacity:0}90%{opacity:.85}95%,100%{opacity:0}")
    s.append(f'<rect x="{SX + 4}" y="{SY + 4}" width="{SW - 8}" height="{SH - 8}" fill="#fff" class="{flash} motion"/>')
    s.append(f'<text x="448" y="380" class="sm b">SAVED</text>')
    for i, c in enumerate(colors[:3]):
        pop = A.kf(f"0%,{20 + i * 25}%{{opacity:.25}}{24 + i * 25}%,96%{{opacity:1}}100%{{opacity:.25}}")
        s.append(f'<rect x="{510 + i * 40}" y="362" width="30" height="26" fill="{c}" stroke="{t["line"]}" stroke-width="2" class="{pop}"/>')
    return frame(t, p, "".join(s), A, ["PICK A COLOR", "TUNE MATERIAL", "SNAPSHOT"])


# =========================================================================== 6. videocall


def videocall(t, p):
    A = Anim()
    s, defs = [], []
    tiles = [(446, "YOU · EN", t["a2"]), (806, "FRIEND · FR", t["a3"])]
    for i, (x, name, c) in enumerate(tiles):
        s.append(box(x, 64, 348, 214, t["panel2"], t))
        s.append(f'<circle cx="{x + 174}" cy="140" r="34" fill="{c}" stroke="{t["line"]}" stroke-width="3"/>'
                 f'<path d="M{x + 104} 250 q0-60 70-60 q70 0 70 60z" fill="{c}" stroke="{t["line"]}" stroke-width="3"/>'
                 f'<rect x="{x + 10}" y="240" width="{text_w(name, "spacemono-bold", 12) + 16:.0f}" height="26" fill="{INK}"/><text x="{x + 18}" y="257" class="sm b" style="fill:#fff;font-size:12px">{name}</text>')
        speak = A.win(0, 50) if i == 0 else A.win(50, 100)
        s.append(f'<g class="{speak}{" alt" if i else ""}"><rect x="{x - 4}" y="60" width="356" height="222" fill="none" stroke="{t["a1"]}" stroke-width="6"/>')
        for k in range(6):
            bar = A.kf("0%,100%{transform:scaleY(.25)}50%{transform:scaleY(1)}", dur=.5 + k % 3 * .12, delay=k * .07, extra="transform-box:fill-box;transform-origin:bottom")
            s.append(f'<rect x="{x + 290 + k * 8}" y="236" width="5" height="30" fill="{t["a1"]}" class="{bar}"/>')
        s.append("</g>")
    lines = [
        (0, 50, "Hello! Can you hear me?", "FR", "Bonjour ! Tu m'entends ?"),
        (50, 100, "Oui, parfaitement !", "EN", "Yes, perfectly!"),
    ]
    for j, (a, b, said, lang, tr) in enumerate(lines):
        g = A.win(a, b)
        c1, t1 = typing(f"c{j}", 470, 324, said, "spacemono-bold", 16, a / 100 + .02, a / 100 + .2, "cap")
        c2, t2 = typing(f"t{j}", 518, 376, tr, "spacemono-bold", 16, a / 100 + .24, a / 100 + .4, "cap")
        defs += [c1, c2]
        s.append(f'<g class="{g}{" alt" if j else ""}">{box(446, 296, 708, 42, t["panel"], t, sw=2.5, sh=4)}{t1}'
                 f'{box(446, 348, 708, 42, t["a1"], t, sw=2.5, sh=4)}<rect x="456" y="357" width="46" height="24" fill="{INK}"/><text x="479" y="374" text-anchor="middle" class="sm b" style="fill:{t["a1"]};font-size:12px">{lang}</text>'
                 + t2.replace('class="cap"', f'class="cap" style="fill:{INK}"') + "</g>")
    body = "<defs>" + "".join(defs) + f"</defs><style>.cap{{font:16px {fam('spacemono-bold')};fill:{t['text']}}}</style>" + "".join(s)
    return frame(t, p, body, A, ["YOU SPEAK", "THEY REPLY"])


EXPLAINERS = {
    "smart-irrigation": irrigation, "wisdom-tree": wisdom, "lyricist": lyricist,
    "storemaker": storemaker, "3d-customizer": customizer, "videocall": videocall,
}

# =========================================================================== section headers


def section(t, title: str, sub: str = "") -> str:
    """A section heading with a slow star and a sweep along its rule."""
    Wd, Hd = 1200, 92
    A = Anim()
    tw = text_w(title, "archivo", 30) + 44
    spin = A.kf("to{transform:rotate(360deg)}", timing="linear", dur=14, extra="transform-box:fill-box;transform-origin:center")
    sweep = A.kf(f"0%{{transform:translateX(0)}}100%{{transform:translateX({Wd - tw - 160:.0f}px)}}", timing="ease-in-out", dur=7)
    sx = tw + 70
    star = " ".join(f"{sx + (17 if i % 2 == 0 else 8) * math.cos(math.pi * i / 5 - math.pi / 2):.1f},{46 + (17 if i % 2 == 0 else 8) * math.sin(math.pi * i / 5 - math.pi / 2):.1f}" for i in range(10))
    body = f"""<style>.h{{font:30px {fam('archivo')};fill:{INK}}}.s{{font:13px {fam('spacemono')};fill:{t['muted']}}}
{A.style()}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect x="12" y="20" width="{tw:.0f}" height="56" fill="{t['shadow']}"/>
<rect x="5" y="13" width="{tw:.0f}" height="56" fill="{t['a1']}" stroke="{t['line']}" stroke-width="4"/>
<text x="27" y="53" class="h">{esc(title)}</text>
<polygon points="{star}" fill="{t['a2']}" stroke="{t['line']}" stroke-width="2.5" class="{spin}"/>
<line x1="{sx + 34}" x2="{Wd - 6}" y1="46" y2="46" stroke="{t['line']}" stroke-width="3"/>
<rect x="{sx + 34}" y="42" width="60" height="8" fill="{t['a3']}" stroke="{t['line']}" stroke-width="2" class="{sweep}"/>
<text x="{Wd - 6}" y="78" text-anchor="end" class="s">{esc(sub)}</text>"""
    return svg(Wd, Hd, body, title, ("archivo", "spacemono"))


SECTIONS = {
    "builds": ("FEATURED BUILDS", "how they work, animated"),
    "recent": ("RECENTLY SHIPPED", "updates itself daily"),
    "toolbox": ("TOOLBOX", "what I build with"),
    "skyline": ("CONTRIBUTION SKYLINE", "every commit, in 3D"),
}
