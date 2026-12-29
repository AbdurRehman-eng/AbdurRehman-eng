"""SVG renderers for every style: hero banner, neofetch card and project cards.

A style is a hero drawing plus fonts, dark/light palettes and the treatment the
shared cards get. Fonts are embedded as base64 WOFF2 subsets (see make_fonts.py)
because SVGs in a README are loaded as <img> and cannot fetch web fonts.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import math
import random
import re
import textwrap
from pathlib import Path

FONT_DIR = Path(__file__).resolve().parent / "fonts"
META = json.loads((FONT_DIR / "meta.json").read_text())
MONO_KEYS = {"jbmono", "jbmono-bold", "vt323", "plex", "plex-semi", "sharetech", "spacemono", "spacemono-bold"}

NAME = "Abd Ur Rehman"
ROLES = ["Full-Stack Engineer", "Edge AI & TinyML Builder", "Security & ML Enthusiast"]
TAGS = ["NUST · SE ’27", "Pakistan", "60+ projects shipped"]
TICKER = ["Next.js", "React", "TypeScript", "Python", "Go", "Edge AI", "TinyML", "ESP32", "LoRa",
          "Supabase", "Postgres", "Three.js", "Electron", "Security", "Deepfake detection", "Hyperledger Fabric"]

SYS_MONO = "ui-monospace,Consolas,'Liberation Mono',Menlo,monospace"
SYS_SANS = "'Segoe UI',-apple-system,Helvetica,Arial,sans-serif"
SYS_SERIF = "Georgia,'Times New Roman',serif"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def fam(key: str) -> str:
    fallback = SYS_MONO if key in MONO_KEYS else (SYS_SERIF if key.startswith("iserif") else SYS_SANS)
    return f"'{key}',{fallback}"


def faces(*keys: str) -> str:
    out = []
    for k in dict.fromkeys(keys):
        b64 = base64.b64encode((FONT_DIR / f"{k}.woff2").read_bytes()).decode()
        out.append(f"@font-face{{font-family:'{k}';src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "\n".join(out)


def adv(key: str) -> float:
    return META[key]["advance"]


def text_w(s: str, key: str, size: float, spacing: float = 0) -> float:
    """Text width from the font's real advance widths (kerning ignored)."""
    w = META[key]["widths"]
    return sum(w.get(ch, adv(key)) for ch in s) * size + spacing * len(s)


def wrap_px(s: str, key: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and text_w(trial, key, size) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + ([cur] if cur else [])


def glyph(ch: str, key: str, fallback: str) -> str:
    """ch if the embedded font has it, else a fallback it does have."""
    return ch if ch in META[key]["widths"] else fallback


def svg(w: int, h: int, body: str, title: str, fonts: tuple = ()) -> str:
    style = f"<style>{faces(*fonts)}</style>\n" if fonts else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}">\n<title>{esc(title)}</title>\n{style}{body}\n</svg>\n')


ROLE_CSS = """
.role{opacity:0;animation:role 9s infinite}.r1{animation-delay:3s}.r2{animation-delay:6s}
@keyframes role{0%{opacity:0;transform:translateY(10px)}4%,30%{opacity:1;transform:none}34%,100%{opacity:0;transform:translateY(-10px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.r0{opacity:1}.motion{display:none}}
"""


def roles(x, y, cls="", prefix="", anchor="start"):
    return "".join(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="role r{i} {cls}">{esc(prefix + r)}</text>'
                   for i, r in enumerate(ROLES))


def hero_title():
    return "Abd Ur Rehman: Full-Stack Engineer, Edge AI and TinyML builder, security and ML enthusiast"


# =========================================================================== heroes
W, H = 1200, 400


def hero_neural(t, S):
    layers, xs = [5, 7, 6, 3], [770, 880, 990, 1100]
    nodes = [(li, x, 75 + 250 * (i + .5) / n) for li, (n, x) in enumerate(zip(layers, xs)) for i in range(n)]
    edges, k = [], 0
    for li in range(3):
        for (_, x1, y1) in [p for p in nodes if p[0] == li]:
            for (_, x2, y2) in [p for p in nodes if p[0] == li + 1]:
                k += 1
                hot = k % 4 == 0
                edges.append(f'<line x1="{x1}" y1="{y1:.1f}" x2="{x2}" y2="{y2:.1f}" stroke="{t["a1"] if hot else t["faint"]}" '
                             f'stroke-width="{1.2 if hot else .8}"' + (f' stroke-dasharray="3 9" class="flow" style="animation-duration:{1.6 + (k * 37 % 19) / 10:.1f}s"' if hot else "") + "/>")
    circles = "".join(f'<circle cx="{x}" cy="{y:.1f}" r="7" fill="{t["panel"]}" stroke="{c}" stroke-width="2"/><circle cx="{x}" cy="{y:.1f}" r="3.2" fill="{c}" class="pulse" style="animation-delay:{(j * .23) % 2.4:.2f}s"/>'
                      for j, (li, x, y) in enumerate(nodes) for c in [[t["a2"], t["a1"], t["a1"], t["a3"]][li]])
    chips, cx = [], 72
    for label in TAGS:
        w = 24 + text_w(label, "jbmono", 13)
        chips.append(f'<g transform="translate({cx:.0f},276)"><rect width="{w:.0f}" height="30" rx="15" fill="{t["panel2"]}" stroke="{t["border"]}"/><text x="{w / 2:.0f}" y="20" text-anchor="middle" class="chip">{esc(label)}</text></g>')
        cx += w + 10
    body = f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['bg0']}"/><stop offset="1" stop-color="{t['bg1']}"/></linearGradient>
<linearGradient id="nm" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t['a1']}"/><stop offset=".5" stop-color="{t['a2']}"/><stop offset="1" stop-color="{t['a3']}"/>
<animateTransform attributeName="gradientTransform" type="translate" values="-0.4 0;0.4 0;-0.4 0" dur="8s" repeatCount="indefinite"/></linearGradient>
<radialGradient id="g1"><stop offset="0" stop-color="{t['a1']}" stop-opacity=".28"/><stop offset="1" stop-color="{t['a1']}" stop-opacity="0"/></radialGradient>
<radialGradient id="g2"><stop offset="0" stop-color="{t['a3']}" stop-opacity=".22"/><stop offset="1" stop-color="{t['a3']}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.2" fill="{t['dot']}"/></pattern>
<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['a1']}" stop-opacity="0"/><stop offset="1" stop-color="{t['a1']}" stop-opacity=".16"/></linearGradient>
<clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>
<style>
.hello{{font:18px {fam('jbmono')};fill:{t['a1']}}}
.name{{font:66px {fam('grotesk')};letter-spacing:-1.5px}}
.role{{font:26px {fam('jbmono-bold')};fill:{t['text']}}}
.chip{{font:13px {fam('jbmono')};fill:{t['muted']}}}
.cursor{{animation:blink 1s steps(1) infinite}}.flow{{animation:flow 2s linear infinite}}
.pulse{{animation:pulse 2.4s ease-in-out infinite}}
.d1{{animation:drift 14s ease-in-out infinite alternate}}.d2{{animation:drift 18s ease-in-out infinite alternate-reverse}}
.scan{{animation:scan 6s linear infinite}}.rise{{animation:rise .9s cubic-bezier(.2,.8,.2,1) both}}
@keyframes blink{{50%{{opacity:0}}}}@keyframes flow{{to{{stroke-dashoffset:-24}}}}@keyframes pulse{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
@keyframes drift{{to{{transform:translate(60px,30px)}}}}@keyframes scan{{from{{transform:translateY(-120px)}}to{{transform:translateY({H}px)}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(14px)}}}}
{ROLE_CSS}</style>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#dots)"/>
<circle cx="300" cy="80" r="260" fill="url(#g1)" class="d1"/><circle cx="980" cy="330" r="280" fill="url(#g2)" class="d2"/>
<rect width="{W}" height="120" fill="url(#scan)" class="scan motion"/>
<g>{''.join(edges)}</g><g>{circles}</g>
<text x="770" y="356" class="chip">inputs</text><text x="1100" y="356" class="chip" text-anchor="middle">forecast</text>
<g class="rise"><text x="72" y="100" class="hello">&gt; whoami<tspan class="cursor">_</tspan></text></g>
<g class="rise" style="animation-delay:.15s"><text x="68" y="172" class="name" fill="url(#nm)">{NAME}</text></g>
<g class="rise" style="animation-delay:.3s">{roles(72, 236)}</g>
<g class="rise" style="animation-delay:.45s">{''.join(chips)}</g></g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="none" stroke="{t['border']}"/>"""
    return svg(W, H, body, hero_title(), ("grotesk", "jbmono", "jbmono-bold"))


def hero_synthwave(t, S):
    hz, vx = 268, 880
    rnd = random.Random(7)
    stars = "".join(f'<circle cx="{rnd.uniform(10, W - 10):.0f}" cy="{rnd.uniform(8, hz - 40):.0f}" r="{rnd.choice([.8, 1, 1.3, 1.8])}" fill="{t["star"]}" class="tw" style="animation-delay:{rnd.uniform(0, 4):.1f}s;animation-duration:{rnd.uniform(2, 5):.1f}s"/>' for _ in range(70))
    # floor lines: each moves to the next one's position, so the loop is seamless
    n = 11
    ps = [hz + (H - hz + 30) * (i / n) ** 2.2 for i in range(n + 1)]
    hlines = "".join(f'<line x1="0" x2="{W}" y1="{ps[i]:.1f}" y2="{ps[i]:.1f}" stroke="{t["grid"]}" stroke-width="{1 + i * .18:.2f}">'
                     f'<animate attributeName="y1" from="{ps[i]:.1f}" to="{ps[i + 1]:.1f}" dur="1.4s" repeatCount="indefinite"/>'
                     f'<animate attributeName="y2" from="{ps[i]:.1f}" to="{ps[i + 1]:.1f}" dur="1.4s" repeatCount="indefinite"/></line>' for i in range(n))
    vlines = "".join(f'<line x1="{vx + i * 22}" y1="{hz}" x2="{vx + i * 260}" y2="{H + 20}" stroke="{t["grid"]}" stroke-width="1.2"/>' for i in range(-12, 13))
    stripes = "".join(f'<rect x="0" y="{hz - 92 + i * 18}" width="{W}" height="{2 + i * 1.6:.1f}" fill="#000"/>' for i in range(6))
    mountains = f"M600 {hz} L660 222 L700 246 L760 196 L820 240 L850 230 L905 182 L960 236 L1010 214 L1060 250 L1120 206 L1200 244 L1200 {hz} Z"
    chips, cx = [], 64
    for label in TAGS:
        w = 26 + text_w(label, "jbmono", 13)
        chips.append(f'<g transform="translate({cx:.0f},224)"><rect width="{w:.0f}" height="30" rx="4" fill="{t["panel"]}" fill-opacity=".7" stroke="{t["a2"]}" stroke-width="1.5" filter="url(#glow)"/><text x="{w / 2:.0f}" y="20" text-anchor="middle" class="chip">{esc(label)}</text></g>')
        cx += w + 12
    body = f"""<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['bg0']}"/><stop offset=".7" stop-color="{t['bg1']}"/><stop offset="1" stop-color="{t['horizon']}"/></linearGradient>
<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['floor0']}"/><stop offset="1" stop-color="{t['floor1']}"/></linearGradient>
<linearGradient id="sun" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe259"/><stop offset=".45" stop-color="#ff7e5f"/><stop offset="1" stop-color="#ff2bd6"/></linearGradient>
<linearGradient id="chrome" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['c0']}"/><stop offset=".48" stop-color="{t['c1']}"/><stop offset=".52" stop-color="{t['c2']}"/><stop offset="1" stop-color="{t['c3']}"/></linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['floor0']}"/><stop offset=".25" stop-color="{t['floor0']}" stop-opacity="0"/></linearGradient>
<mask id="sm"><rect width="{W}" height="{H}" fill="#fff"/><g>{stripes}<animateTransform attributeName="transform" type="translate" values="0 0;0 18" dur="1.6s" repeatCount="indefinite"/></g></mask>
<filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="neon" x="-10%" y="-40%" width="120%" height="180%"><feGaussianBlur in="SourceAlpha" stdDeviation="6" result="b"/><feFlood flood-color="{t['a1']}" flood-opacity="{t['glow']}" result="f"/><feComposite in="f" in2="b" operator="in" result="g"/><feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath><clipPath id="above"><rect width="{W}" height="{hz}"/></clipPath></defs>
<style>
.name{{font:70px {fam('monoton')};letter-spacing:2px}}
.role{{font:26px {fam('audiowide')};fill:{t['a2']}}}
.chip{{font:13px {fam('jbmono-bold')};fill:{t['a2']}}}
.kick{{font:15px {fam('audiowide')};fill:{t['a1']};letter-spacing:6px}}
.tw{{animation:tw 3s ease-in-out infinite}}@keyframes tw{{50%{{opacity:.15}}}}
.flick{{animation:flick 7s infinite}}@keyframes flick{{0%,93%,100%{{opacity:1}}94%{{opacity:.55}}95%{{opacity:1}}97%{{opacity:.7}}}}
.in{{animation:in 1.1s cubic-bezier(.2,.8,.2,1) both}}@keyframes in{{from{{opacity:0;transform:translateX(-30px)}}}}
.sunb{{animation:sunb 5s ease-in-out infinite}}@keyframes sunb{{50%{{opacity:.85}}}}
{ROLE_CSS}</style>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>{stars}
<g clip-path="url(#above)"><circle cx="{vx}" cy="{hz - 20}" r="130" fill="url(#sun)" mask="url(#sm)" class="sunb"/></g>
<path d="{mountains}" fill="{t['mount']}" stroke="{t['a1']}" stroke-width="1.5" stroke-opacity=".8"/>
<rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#floor)"/>
<g>{vlines}{hlines}</g><rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#fade)"/>
<line x1="0" x2="{W}" y1="{hz}" y2="{hz}" stroke="{t['a1']}" stroke-width="2" filter="url(#glow)"/>
<g class="in"><text x="66" y="70" class="kick">PORTFOLIO · 2026</text></g>
<g class="in flick" style="animation-delay:.15s,1.2s" filter="url(#neon)"><text x="60" y="150" class="name" fill="url(#chrome)" textLength="{min(700, text_w(NAME.upper(), 'monoton', 70, 2)):.0f}" lengthAdjust="spacingAndGlyphs">{NAME.upper()}</text></g>
<g class="in" style="animation-delay:.3s" filter="url(#glow)">{roles(64, 202)}</g>
<g class="in" style="animation-delay:.45s">{''.join(chips)}</g></g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{t['a1']}" stroke-opacity=".5" stroke-width="2"/>"""
    return svg(W, H, body, hero_title(), ("monoton", "audiowide", "jbmono-bold"))


def hero_crt(t, S):
    boot = ["ABD-OS 27.12 (nust-se) tty1", "", "[  OK  ] Mounted /projects (60+ shipped)",
            "[  OK  ] Loaded module edge_ai (int8, 0.72 KB)", "[  OK  ] Started full-stack.service",
            "[  OK  ] Started security-research.service", "", "login: abdur"]
    lines = []
    for i, l in enumerate(boot):
        if not l:
            continue
        ok = l.startswith("[  OK  ]")
        txt = (f'<tspan class="dim">[  </tspan><tspan class="ok">OK</tspan><tspan class="dim">  ]</tspan>{esc(l[8:])}' if ok else esc(l))
        lines.append(f'<text x="60" y="{58 + i * 24}" class="boot" style="animation-delay:{.2 + i * .28:.2f}s">{txt}</text>')
    nm = f"{NAME.lower().replace(' ', '_')}"
    size = 88
    cw = size * adv("vt323")
    full = len(nm) * cw + 30
    steps = ";".join(f"{(len(nm) * cw * i / len(nm)):.0f}" for i in range(len(nm) + 1))
    keytimes = ";".join(f"{.55 + .4 * i / len(nm):.3f}" for i in range(len(nm) + 1))
    bars = []
    for i, (label, vals) in enumerate([("FULLSTACK", "86;94;78;90;86"), ("EDGE_AI", "62;88;70;95;62"),
                                       ("SECURITY", "74;60;84;66;74"), ("ML", "55;80;68;90;55")]):
        y = 92 + i * 52
        bars.append(f'<text x="850" y="{y}" class="mon">{label}</text>'
                    f'<rect x="850" y="{y + 10}" width="290" height="16" fill="none" stroke="{t["a1"]}" stroke-opacity=".6"/>'
                    f'<rect x="853" y="{y + 13}" height="10" fill="{t["a1"]}" width="200"><animate attributeName="width" values="{";".join(str(int(int(v) * 2.84)) for v in vals.split(";"))}" dur="{5 + i}s" repeatCount="indefinite"/></rect>')
    body = f"""<defs>
<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".55" stop-color="{t['bg1']}"/><stop offset="1" stop-color="{t['bg0']}"/></radialGradient>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="{t['scan']}"/></pattern>
<linearGradient id="roll" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['a1']}" stop-opacity="0"/><stop offset=".5" stop-color="{t['a1']}" stop-opacity=".07"/><stop offset="1" stop-color="{t['a1']}" stop-opacity="0"/></linearGradient>
<filter id="ph" x="-5%" y="-20%" width="110%" height="140%"><feGaussianBlur stdDeviation="{t['bloom']}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="c"><rect width="{W}" height="{H}" rx="26"/></clipPath>
<clipPath id="type"><rect x="56" y="200" height="{size + 10}" width="{full:.0f}"><animate attributeName="width" values="0;{steps}" keyTimes="0;{keytimes}" dur="4.5s" calcMode="discrete" fill="freeze"/></rect></clipPath></defs>
<style>
text{{font-family:{fam('vt323')};fill:{t['a1']}}}
.boot{{font-size:22px;animation:on .01s steps(1) both}}.dim{{fill:{t['muted']}}}.ok{{fill:{t['ok']}}}
.name{{font-size:{size}px}}.role{{font-size:34px;fill:{t['text']}}}.mon{{font-size:20px;fill:{t['muted']}}}
.cur{{animation:blink 1s steps(1) infinite}}
.flicker{{animation:flicker 4s infinite}}.roll{{animation:roll 7s linear infinite}}
@keyframes on{{from{{opacity:0}}}}@keyframes blink{{50%{{opacity:0}}}}
@keyframes flicker{{0%,100%{{opacity:1}}48%{{opacity:.97}}50%{{opacity:.93}}52%{{opacity:.98}}}}
@keyframes roll{{from{{transform:translateY(-200px)}}to{{transform:translateY({H}px)}}}}
{ROLE_CSS}</style>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="url(#vig)"/>
<g class="flicker" filter="url(#ph)">
{''.join(lines)}
<g clip-path="url(#type)"><text x="58" y="{200 + size - 14}" class="name">{nm}</text></g>
<rect x="{60 + len(nm) * cw:.0f}" y="{200 + 14}" width="{cw * .9:.0f}" height="{size - 30}" fill="{t['a1']}" class="cur"/>
{roles(60, 352, prefix="> ")}
<text x="850" y="58" class="mon">SYSTEM LOAD</text>{''.join(bars)}
</g>
<rect width="{W}" height="{H}" fill="url(#scan)"/>
<rect width="{W}" height="200" fill="url(#roll)" class="roll motion"/></g>
<rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="26" fill="none" stroke="{t['border']}" stroke-width="4"/>"""
    return svg(W, H, body, hero_title(), ("vt323",))


def hero_editorial(t, S):
    ticker = "  ✦  ".join(TICKER) + "  ✦  "
    tw = text_w(ticker, "plex-semi", 17)
    stand = textwrap.wrap("Builds full-stack products, tiny neural networks for microcontrollers, and software that holds up under attack.", 30)
    stand_svg = "".join(f'<text x="836" y="{150 + i * 34}" class="stand rise" style="animation-delay:{.5 + i * .08:.2f}s">{esc(l)}</text>' for i, l in enumerate(stand))
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{H}"/></clipPath></defs>
<style>
.mast{{font:13px {fam('plex-semi')};fill:{t['text']};letter-spacing:3px}}
.name{{font:132px {fam('iserif')};fill:{t['text']};letter-spacing:-3px}}
.it{{font-family:{fam('iserif-italic')};fill:{t['a1']}}}
.stand{{font:27px {fam('iserif-italic')};fill:{t['text']}}}
.role{{font:15px {fam('plex-semi')};fill:{t['muted']};letter-spacing:2.5px}}
.small{{font:12px {fam('plex')};fill:{t['muted']};letter-spacing:2px}}
.tick{{font:17px {fam('plex-semi')};fill:{t['bg0']};letter-spacing:1px}}
.rise{{animation:rise 1s cubic-bezier(.2,.8,.2,1) both}}@keyframes rise{{from{{opacity:0;transform:translateY(18px)}}}}
.ul{{stroke-dasharray:640;animation:ul 1.4s .7s cubic-bezier(.6,0,.2,1) both}}@keyframes ul{{from{{stroke-dashoffset:640}}}}
.mq{{animation:mq 38s linear infinite}}@keyframes mq{{to{{transform:translateX(-{tw:.0f}px)}}}}
{ROLE_CSS}</style>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{t['bg0']}"/>
<text x="60" y="44" class="mast">EST. 2024</text>
<text x="{W / 2}" y="44" class="mast" text-anchor="middle">PORTFOLIO ✦ SOFTWARE ✦ HARDWARE</text>
<text x="{W - 60}" y="44" class="mast" text-anchor="end">PAKISTAN</text>
<line x1="60" x2="{W - 60}" y1="60" y2="60" stroke="{t['text']}" stroke-width="2.5"/>
<line x1="60" x2="{W - 60}" y1="66" y2="66" stroke="{t['text']}" stroke-width=".8"/>
<text x="56" y="214" class="name rise" style="animation-delay:.1s">Abd Ur <tspan class="it">Rehman</tspan></text>
<path d="M62 238 H700" stroke="{t['a1']}" stroke-width="3" class="ul"/>
<text x="62" y="276" class="small">NOW SHOWING —</text>
<g>{roles(196, 276)}</g>
<line x1="800" x2="800" y1="96" y2="300" stroke="{t['faint']}" stroke-width="1"/>
<text x="836" y="112" class="small rise" style="animation-delay:.4s">IN BRIEF</text>
{stand_svg}
<rect y="{H - 62}" width="{W}" height="62" fill="{t['text']}"/>
<g class="mq"><text x="0" y="{H - 25}" class="tick">{esc(ticker * 3)}</text></g></g>"""
    return svg(W, H, body, hero_title(), ("iserif", "iserif-italic", "plex", "plex-semi"))


def hero_blueprint(t, S):
    cx0, cy0, cs = 840, 120, 150  # chip
    pins = []
    for i in range(6):
        p = cx0 + 18 + i * 23
        pins += [f'<rect x="{p}" y="{cy0 - 10}" width="8" height="10" fill="{t["a1"]}"/>', f'<rect x="{p}" y="{cy0 + cs}" width="8" height="10" fill="{t["a1"]}"/>']
        q = cy0 + 18 + i * 23
        pins += [f'<rect x="{cx0 - 10}" y="{q}" width="10" height="8" fill="{t["a1"]}"/>', f'<rect x="{cx0 + cs}" y="{q}" width="10" height="8" fill="{t["a1"]}"/>']
    traces = [
        f"M{cx0 - 10} {cy0 + 22} H760 L730 92 H640",
        f"M{cx0 - 10} {cy0 + 68} H700 L672 168 H600",
        f"M{cx0 - 10} {cy0 + 114} H740 L700 288 H630",
        f"M{cx0 + 22} {cy0 - 10} V70 L900 40 H1010",
        f"M{cx0 + 114} {cy0 - 10} V82 L1000 62 H1150",
        f"M{cx0 + cs + 10} {cy0 + 45} H1060 L1090 140 H1150",
        f"M{cx0 + cs + 10} {cy0 + 114} H1040 L1070 268 H1150",
        f"M{cx0 + 68} {cy0 + cs + 10} V318 L880 350 H760",
    ]
    tr = "".join(f'<path d="{d}" fill="none" stroke="{t["a1"]}" stroke-width="2" stroke-opacity=".75" class="draw" style="animation-delay:{.2 + i * .12:.2f}s"/>' for i, d in enumerate(traces))
    pads = []
    for d in traces:
        x = y = 0.0
        for cmd, a, b in re.findall(r"([MHVL])\s*(-?\d+\.?\d*)(?:\s+(-?\d+\.?\d*))?", d):
            if cmd in "ML":
                x, y = float(a), float(b)
            elif cmd == "H":
                x = float(a)
            else:
                y = float(a)
        pads.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{t["bg0"]}" stroke="{t["a1"]}" stroke-width="2"/><circle cx="{x}" cy="{y}" r="2" fill="{t["a1"]}"/>')
    pulses = "".join(f'<circle r="3.5" fill="{t["a2"]}" filter="url(#gl)"><animateMotion dur="{2.2 + (i * 0.7) % 2:.1f}s" begin="{i * .35:.2f}s" repeatCount="indefinite" path="{d}" keyPoints="1;0" keyTimes="0;1" calcMode="linear"/></circle>' for i, d in enumerate(traces))
    chips, cx = [], 62
    for label in TAGS:
        w = 24 + text_w(label, "sharetech", 14)
        chips.append(f'<g transform="translate({cx:.0f},282)"><rect width="{w:.0f}" height="28" fill="{t["bg0"]}" stroke="{t["text"]}" stroke-width="1.2"/><text x="{w / 2:.0f}" y="19" text-anchor="middle" class="ann" style="fill:{t["text"]}">{esc(label)}</text></g>')
        cx += w + 12
    nw = text_w(NAME.upper(), "chakra", 66, 1)
    reg = "".join(f'<path d="M{x - 12} {y}h24M{x} {y - 12}v24" stroke="{t["text"]}" stroke-width="1.2"/><circle cx="{x}" cy="{y}" r="6" fill="none" stroke="{t["text"]}"/>' for x, y in [(24, 24), (W - 24, 24), (24, H - 24), (W - 24, H - 24)])
    body = f"""<defs>
<pattern id="g1" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="{t['grid']}" stroke-width=".6"/></pattern>
<pattern id="g2" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M100 0H0V100" fill="none" stroke="{t['grid2']}" stroke-width="1"/></pattern>
<marker id="ar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 1L10 5L0 9z" fill="{t['text']}"/></marker>
<filter id="gl" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="c"><rect width="{W}" height="{H}" rx="6"/></clipPath></defs>
<style>
.name{{font:66px {fam('chakra')};fill:{t['text']};letter-spacing:1px}}
.ann{{font:14px {fam('sharetech')};fill:{t['muted']};letter-spacing:1px}}
.role{{font:24px {fam('sharetech')};fill:{t['a2']}}}
.chipl{{font:22px {fam('chakra')};fill:{t['text']}}}
.draw{{stroke-dasharray:700;animation:draw 2.2s cubic-bezier(.6,0,.2,1) both}}@keyframes draw{{from{{stroke-dashoffset:700}}}}
.in{{animation:in .8s ease-out both}}@keyframes in{{from{{opacity:0}}}}
.blink{{animation:bl 1.4s steps(1) infinite}}@keyframes bl{{50%{{opacity:.2}}}}
{ROLE_CSS}</style>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{t['bg0']}"/><rect width="{W}" height="{H}" fill="url(#g1)"/><rect width="{W}" height="{H}" fill="url(#g2)"/>
{reg}
<text x="62" y="76" class="ann in">DWG NO. AR-2027 · SHEET 01 / 01 · SCALE 1:1</text>
<text x="58" y="150" class="name in" style="animation-delay:.2s" textLength="{nw:.0f}" lengthAdjust="spacing">{NAME.upper()}</text>
<path d="M62 176 H{58 + nw:.0f}" stroke="{t['text']}" stroke-width="1.2" marker-start="url(#ar)" marker-end="url(#ar)" class="in" style="animation-delay:.5s"/>
<path d="M62 164 V188 M{58 + nw:.0f} 164 V188" stroke="{t['text']}" stroke-width="1"/>
<g>{roles(62, 226, prefix="⌁ ")}</g>
{''.join(chips)}
{tr}{''.join(pads)}
<rect x="{cx0}" y="{cy0}" width="{cs}" height="{cs}" rx="6" fill="{t['bg0']}" stroke="{t['text']}" stroke-width="2"/>{''.join(pins)}
<circle cx="{cx0 + 16}" cy="{cy0 + 16}" r="4" fill="none" stroke="{t['text']}"/>
<text x="{cx0 + cs / 2}" y="{cy0 + 72}" text-anchor="middle" class="chipl">ESP32</text>
<text x="{cx0 + cs / 2}" y="{cy0 + 96}" text-anchor="middle" class="ann">EDGE · AI</text>
<circle cx="{cx0 + cs - 18}" cy="{cy0 + cs - 18}" r="4" fill="{t['a2']}" class="blink"/>
<g>{pulses}</g>
<g transform="translate({W - 330},{H - 78})" class="ann"><rect width="300" height="54" fill="{t['bg0']}" stroke="{t['text']}" stroke-width="1.2"/>
<path d="M0 27H300M150 0V54" stroke="{t['text']}" stroke-width=".8"/>
<text x="10" y="19">DRAWN BY</text><text x="10" y="46" style="fill:{t['text']}">A. U. REHMAN</text>
<text x="160" y="19">STATUS</text><text x="160" y="46" style="fill:{t['a2']}">SHIPPING</text></g></g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="6" fill="none" stroke="{t['text']}" stroke-opacity=".5" stroke-width="2"/>"""
    return svg(W, H, body, hero_title(), ("chakra", "sharetech"))


def hero_aurora(t, S):
    blobs = [("#7c3aed", 260, 120, 260, "b1"), ("#06b6d4", 620, 300, 240, "b2"), ("#22c55e", 980, 120, 230, "b3"), ("#ec4899", 1080, 330, 200, "b4")]
    bl = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * .7:.0f}" fill="{c}" opacity="{t["blob"]}" class="{k}"/>' for c, x, y, r, k in blobs)
    rnd = random.Random(3)
    spark = "".join(f'<path d="M{x} {y - s}Q{x} {y} {x + s} {y}Q{x} {y} {x} {y + s}Q{x} {y} {x - s} {y}Q{x} {y} {x} {y - s}z" fill="{t["text"]}" class="sp" style="animation-delay:{rnd.uniform(0, 3):.1f}s"/>'
                    for x, y, s in [(rnd.randint(800, 1160), rnd.randint(30, 370), rnd.choice([4, 6, 9])) for _ in range(14)])
    orbits = []
    for i, (rx, ry, rot, dur, col) in enumerate([(150, 52, -18, 6, "#22d3ee"), (150, 52, 42, 8, "#a78bfa"), (150, 52, 102, 10, "#f472b6")]):
        path = f"M{-rx} 0a{rx} {ry} 0 1 0 {2 * rx} 0a{rx} {ry} 0 1 0 {-2 * rx} 0"
        orbits.append(f'<g transform="translate(980 200) rotate({rot})"><path d="{path}" fill="none" stroke="{t["text"]}" stroke-opacity=".22" stroke-width="1.2"/>'
                      f'<circle r="7" fill="{col}" filter="url(#bl2)"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{path}"/></circle>'
                      f'<circle r="3.5" fill="#fff"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{path}"/></circle></g>')
    chips, cx = [], 100
    for label in TAGS:
        w = 30 + text_w(label, "outfit-semi", 14)
        chips.append(f'<g transform="translate({cx:.0f},270)"><rect width="{w:.0f}" height="32" rx="16" fill="{t["glass"]}" stroke="{t["glass_b"]}"/><text x="{w / 2:.0f}" y="21" text-anchor="middle" class="chip">{esc(label)}</text></g>')
        cx += w + 10
    body = f"""<defs>
<filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter>
<filter id="bl2" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="5"/></filter>
<linearGradient id="nm" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['n0']}"/><stop offset="1" stop-color="{t['n1']}"/></linearGradient>
<linearGradient id="rl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#22d3ee"/><stop offset=".5" stop-color="#a78bfa"/><stop offset="1" stop-color="#f472b6"/></linearGradient>
<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity="{t['shine']}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<radialGradient id="orb"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#c4b5fd"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="{W}" height="{H}" rx="28"/></clipPath><clipPath id="gc"><rect x="60" y="56" width="680" height="288" rx="26"/></clipPath></defs>
<style>
.name{{font:{min(74, 600 / text_w(NAME, 'syne', 1, 0)):.1f}px {fam('syne')};letter-spacing:-1px}}
.hi{{font:16px {fam('outfit-semi')};fill:{t['muted']};letter-spacing:4px}}
.role{{font:28px {fam('outfit-semi')}}}
.chip{{font:14px {fam('outfit-semi')};fill:{t['text']}}}
.b1{{animation:m1 16s ease-in-out infinite alternate}}.b2{{animation:m2 19s ease-in-out infinite alternate}}
.b3{{animation:m1 22s ease-in-out infinite alternate-reverse}}.b4{{animation:m2 17s ease-in-out infinite alternate-reverse}}
@keyframes m1{{to{{transform:translate(140px,60px) scale(1.2)}}}}@keyframes m2{{to{{transform:translate(-160px,-50px) scale(.85)}}}}
.sp{{animation:sp 3s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}@keyframes sp{{0%,100%{{opacity:.1;transform:scale(.4)}}50%{{opacity:.9;transform:scale(1)}}}}
.shine{{animation:shine 6s ease-in-out infinite}}@keyframes shine{{0%{{transform:translateX(-700px)}}60%,100%{{transform:translateX(900px)}}}}
.pul{{animation:pul 4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}@keyframes pul{{50%{{transform:scale(1.15)}}}}
.in{{animation:in 1s cubic-bezier(.2,.8,.2,1) both}}@keyframes in{{from{{opacity:0;transform:translateY(16px)}}}}
{ROLE_CSS}</style>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{t['bg0']}"/>
<g filter="url(#bl)">{bl}</g>{spark}
<circle cx="980" cy="200" r="46" fill="url(#orb)" class="pul"/>
{''.join(orbits)}
<rect x="60" y="56" width="680" height="288" rx="26" fill="{t['glass']}" stroke="{t['glass_b']}" stroke-width="1.5"/>
<g clip-path="url(#gc)"><rect x="60" y="56" width="300" height="288" fill="url(#sh)" class="shine motion" transform="skewX(-20)"/></g>
<text x="100" y="112" class="hi in">HELLO, I’M</text>
<text x="96" y="186" class="name in" fill="url(#nm)" style="animation-delay:.12s">{NAME}</text>
<g fill="url(#rl)">{roles(100, 236)}</g>
<g class="in" style="animation-delay:.35s">{''.join(chips)}</g></g>"""
    return svg(W, H, body, hero_title(), ("syne", "outfit-semi"))


def hero_brutal(t, S):
    ticker = "  •  ".join(["FULL-STACK", "EDGE AI", "TINYML", "SECURITY", "60+ PROJECTS", "NUST ’27", "NEXT.JS", "PYTHON", "GO", "ESP32"]) + "  •  "
    tw = text_w(ticker, "spacemono-bold", 20)
    star = " ".join(f"{(1060 + (66 if i % 2 == 0 else 50) * math.cos(math.pi * i / 10 - math.pi / 2)):.1f},{(120 + (66 if i % 2 == 0 else 50) * math.sin(math.pi * i / 10 - math.pi / 2)):.1f}" for i in range(20))
    sh, bd = t["shadow"], t["line"]
    body = f"""<defs><clipPath id="c"><rect width="{W}" height="{H}"/></clipPath>
<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.6" fill="{t['dot']}"/></pattern></defs>
<style>
.name{{font:104px {fam('archivo')};fill:{t['text']};letter-spacing:-2px}}
.role{{font:24px {fam('spacemono-bold')};fill:{t['ink_on_box']}}}
.st{{font:19px {fam('archivo')};fill:#111}}
.tick{{font:20px {fam('spacemono-bold')};fill:{t['tick']}}}
.mq{{animation:mq 26s linear infinite}}@keyframes mq{{to{{transform:translateX(-{tw:.0f}px)}}}}
.spin{{animation:spin 18s linear infinite;transform-box:fill-box;transform-origin:center}}@keyframes spin{{to{{transform:rotate(360deg)}}}}
.wob{{animation:wob 3s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}@keyframes wob{{0%,100%{{transform:rotate(-8deg)}}50%{{transform:rotate(-3deg)}}}}
.wob2{{animation:wob2 3.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}@keyframes wob2{{0%,100%{{transform:rotate(7deg)}}50%{{transform:rotate(2deg)}}}}
.slam{{animation:slam .6s cubic-bezier(.3,1.6,.5,1) both}}@keyframes slam{{from{{opacity:0;transform:translate(-40px,0)}}}}
.pop{{animation:pop .5s cubic-bezier(.3,1.8,.5,1) both;transform-box:fill-box;transform-origin:center}}@keyframes pop{{from{{transform:scale(0)}}}}
{ROLE_CSS}</style>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{t['bg0']}"/><rect width="{W}" height="{H}" fill="url(#dots)"/>
<g class="slam"><text x="54" y="124" class="name">ABD UR</text></g>
<g class="slam" style="animation-delay:.12s">
<rect x="58" y="150" width="560" height="104" fill="{sh}" transform="translate(10 10)"/>
<rect x="58" y="150" width="560" height="104" fill="{t['a1']}" stroke="{bd}" stroke-width="5"/>
<text x="72" y="238" class="name" style="fill:#111">REHMAN</text></g>
<g class="slam" style="animation-delay:.24s">
<rect x="58" y="276" width="440" height="46" fill="{sh}" transform="translate(7 7)"/>
<rect x="58" y="276" width="440" height="46" fill="{t['box']}" stroke="{bd}" stroke-width="4"/>
{roles(76, 307, prefix="→ ")}</g>
<g class="pop" style="animation-delay:.4s"><g class="spin"><polygon points="{star}" fill="{t['a1']}" stroke="{bd}" stroke-width="4"/></g>
<text x="1060" y="116" text-anchor="middle" class="st">60+</text><text x="1060" y="140" text-anchor="middle" class="st" style="font-size:14px">SHIPPED</text></g>
<g class="pop" style="animation-delay:.5s"><g class="wob"><rect x="780" y="70" width="170" height="64" fill="{sh}" transform="translate(6 6)"/><rect x="780" y="70" width="170" height="64" fill="{t['a2']}" stroke="{bd}" stroke-width="4"/>
<text x="865" y="112" text-anchor="middle" class="st" style="font-size:24px">NUST ’27</text></g></g>
<g class="pop" style="animation-delay:.6s"><g class="wob2"><rect x="820" y="180" width="200" height="64" fill="{sh}" transform="translate(6 6)"/><rect x="820" y="180" width="200" height="64" fill="{t['a3']}" stroke="{bd}" stroke-width="4"/>
<text x="920" y="222" text-anchor="middle" class="st" style="font-size:24px">EDGE AI</text></g></g>
<g class="pop" style="animation-delay:.7s"><circle cx="1110" cy="256" r="46" fill="{sh}" transform="translate(5 5)"/><circle cx="1110" cy="256" r="46" fill="{t['box']}" stroke="{bd}" stroke-width="4"/>
<text x="1110" y="264" text-anchor="middle" class="st" style="font-size:24px;fill:{t['ink_on_box']}">PK</text></g>
<g transform="rotate(-2 600 370)"><rect x="-20" y="338" width="{W + 40}" height="52" fill="{t['strip']}" stroke="{bd}" stroke-width="4"/>
<g class="mq"><text x="0" y="372" class="tick">{esc(ticker * 4)}</text></g></g></g>
<rect x="2.5" y="2.5" width="{W - 5}" height="{H - 5}" fill="none" stroke="{bd}" stroke-width="5"/>"""
    return svg(W, H, body, hero_title(), ("archivo", "spacemono-bold"))


# =========================================================================== styles

STYLES = {
    "neural": dict(
        label="Neural", blurb="Gradient name, live neural network, dot grid. Clean and techy.",
        hero=hero_neural, fonts=dict(title="grotesk", body="grotesk", mono="jbmono", monob="jbmono-bold"),
        card=dict(radius=16, fx="glow", border="run", shadow=None), term=dict(radius=14, chrome="mac"),
        dark=dict(bg0="#07090d", bg1="#0c1a16", panel="#0d1117", panel2="#111821", border="#1f2a33", text="#e6edf3", muted="#8b949e", faint="#30363d", dot="#1b2a26", a1="#3ecf8e", a2="#22d3ee", a3="#a78bfa", warn="#f7b955"),
        light=dict(bg0="#ffffff", bg1="#ecfbf4", panel="#ffffff", panel2="#f6f8fa", border="#d0d7de", text="#1f2328", muted="#59636e", faint="#d8dee4", dot="#d5ece2", a1="#0f9f63", a2="#0891b2", a3="#7c3aed", warn="#b7791f"),
    ),
    "synthwave": dict(
        label="Synthwave", blurb="80s sunset, moving perspective grid, chrome neon type (Monoton + Audiowide).",
        hero=hero_synthwave, fonts=dict(title="audiowide", body="jbmono", mono="jbmono", monob="jbmono-bold"),
        card=dict(radius=8, fx="grid", border="neon", shadow=None), term=dict(radius=10, chrome="mac"),
        dark=dict(bg0="#0b0221", bg1="#2d0a4e", horizon="#6b1665", floor0="#1a0433", floor1="#0b0221", grid="#ff2bd6", mount="#14032b", star="#ffffff",
                  c0="#ffffff", c1="#ffd6f5", c2="#ff4fd8", c3="#7a5cff", glow=".9",
                  panel="#120428", panel2="#1d0838", border="#3b1466", text="#f5e9ff", muted="#b79ad6", faint="#3b1466", dot="#2a0f4d", a1="#ff2bd6", a2="#00f0ff", a3="#ffd319", warn="#ffd319"),
        light=dict(bg0="#fde7ff", bg1="#ffd5ec", horizon="#ffb3d9", floor0="#fff0fb", floor1="#ffe0f4", grid="#e0249f", mount="#f6c3ea", star="#b04ad8",
                   c0="#7a00ff", c1="#c400b8", c2="#ff2bd6", c3="#ff7e5f", glow=".35",
                   panel="#fff7fd", panel2="#ffeefa", border="#f2bde3", text="#2a0a3d", muted="#7a4c8f", faint="#f2bde3", dot="#f7d4ee", a1="#d6008f", a2="#0077a8", a3="#b7791f", warn="#b45309"),
    ),
    "crt": dict(
        label="CRT terminal", blurb="Phosphor-green boot sequence, typed name, scanlines and flicker (VT323).",
        hero=hero_crt, fonts=dict(title="vt323", body="vt323", mono="vt323", monob="vt323"),
        card=dict(radius=6, fx="scan", border="phosphor", shadow=None, scale=1.35), term=dict(radius=10, chrome="crt", scale=1.35),
        dark=dict(bg0="#010803", bg1="#05200d", scan="#000000aa", bloom="1.6", ok="#7dffa4",
                  panel="#031208", panel2="#062010", border="#0f3d1c", text="#b6ffc9", muted="#3fa35c", faint="#0f3d1c", dot="#0b2a14", a1="#33ff66", a2="#33ff66", a3="#ffd23f", warn="#ffd23f"),
        light=dict(bg0="#e6e0cf", bg1="#f6f2e6", scan="#00000010", bloom="0", ok="#1d7a3a",
                   panel="#f6f2e6", panel2="#ece6d4", border="#c9c0a5", text="#1d2b1f", muted="#5e7a62", faint="#d6cfb8", dot="#e0d8c2", a1="#1b6b33", a2="#1b6b33", a3="#9a5b00", warn="#9a5b00"),
    ),
    "editorial": dict(
        label="Editorial", blurb="Magazine masthead, big serif name, italic standfirst, scrolling ticker (Instrument Serif + IBM Plex Mono).",
        hero=hero_editorial, fonts=dict(title="iserif", body="iserif", mono="plex", monob="plex-semi"),
        card=dict(radius=0, fx="none", border="rule", shadow=None, body_size=18), term=dict(radius=0, chrome="rule"),
        dark=dict(bg0="#121110", bg1="#121110", panel="#121110", panel2="#1c1a18", border="#3a3632", text="#efe9df", muted="#9c958a", faint="#3a3632", dot="#2a2724", a1="#ff6b4a", a2="#ff6b4a", a3="#e8c468", warn="#ff6b4a"),
        light=dict(bg0="#f4efe6", bg1="#f4efe6", panel="#f4efe6", panel2="#ebe4d8", border="#cfc6b6", text="#141414", muted="#6b645a", faint="#cfc6b6", dot="#e2dacb", a1="#d63c1f", a2="#d63c1f", a3="#8a6d1d", warn="#d63c1f"),
    ),
    "blueprint": dict(
        label="Blueprint", blurb="Engineering drawing: grid paper, ESP32 chip with live signal traces, dimension lines (Chakra Petch + Share Tech Mono).",
        hero=hero_blueprint, fonts=dict(title="chakra", body="sharetech", mono="sharetech", monob="sharetech"),
        card=dict(radius=4, fx="grid", border="dashed", shadow=None), term=dict(radius=4, chrome="bar"),
        dark=dict(bg0="#0b2a5b", bg1="#0b2a5b", grid="#ffffff12", grid2="#ffffff26",
                  panel="#0b2a5b", panel2="#0f3470", border="#4f7bc0", text="#e8f1ff", muted="#93b4e6", faint="#2d5598", dot="#ffffff14", a1="#8ec5ff", a2="#5ff5d0", a3="#ffd166", warn="#ffd166"),
        light=dict(bg0="#f3f7fc", bg1="#f3f7fc", grid="#1d4f9115", grid2="#1d4f9130",
                   panel="#f3f7fc", panel2="#e4edf8", border="#8eaad3", text="#123a73", muted="#4a6a9a", faint="#c5d5ec", dot="#1d4f9118", a1="#1d5fbf", a2="#0a8a6a", a3="#a86a00", warn="#a86a00"),
    ),
    "aurora": dict(
        label="Aurora glass", blurb="Blurred aurora blobs, frosted glass panel, orbiting particles (Syne + Outfit).",
        hero=hero_aurora, fonts=dict(title="syne", body="outfit", mono="jbmono", monob="jbmono-bold"),
        card=dict(radius=24, fx="blob", border="glass", shadow=None), term=dict(radius=24, chrome="mac"),
        dark=dict(bg0="#05060f", bg1="#0a0b1a", blob=".55", glass="#ffffff10", glass_b="#ffffff2e", shine=".12", n0="#ffffff", n1="#c4b5fd",
                  panel="#0b0c1c", panel2="#ffffff0d", border="#ffffff22", text="#f4f4ff", muted="#a5a7c7", faint="#ffffff1a", dot="#ffffff10", a1="#a78bfa", a2="#22d3ee", a3="#f472b6", warn="#fbbf24"),
        light=dict(bg0="#f7f6ff", bg1="#f7f6ff", blob=".35", glass="#ffffff8c", glass_b="#ffffff", shine=".6", n0="#1b1b3a", n1="#6d28d9",
                   panel="#ffffff", panel2="#f2f0ff", border="#e3e0f5", text="#1b1b3a", muted="#5d5f80", faint="#e3e0f5", dot="#e9e6fb", a1="#6d28d9", a2="#0891b2", a3="#db2777", warn="#b45309"),
    ),
    "brutal": dict(
        label="Neo-brutalist", blurb="Thick borders, hard shadows, bouncy stickers and a tilted marquee (Archivo Black + Space Mono).",
        hero=hero_brutal, fonts=dict(title="archivo", body="spacemono", mono="spacemono", monob="spacemono-bold"),
        card=dict(radius=0, fx="none", border="thick", shadow="hard"), term=dict(radius=0, chrome="brutal"),
        dark=dict(bg0="#141414", bg1="#141414", line="#f5f5f5", shadow="#ffde59", box="#1f1f1f", ink_on_box="#f5f5f5", strip="#ffde59", tick="#111111", soil="#3b3122", leaf="#3ddc84",
                  panel="#1f1f1f", panel2="#2a2a2a", border="#f5f5f5", text="#f5f5f5", muted="#bdbdbd", faint="#3a3a3a", dot="#2a2a2a", a1="#ffde59", a2="#ff6ad5", a3="#4d9dff", warn="#ffde59"),
        light=dict(bg0="#fff4d6", bg1="#fff4d6", line="#111111", shadow="#111111", box="#ffffff", ink_on_box="#111111", strip="#111111", tick="#ffde59", soil="#e9cf98", leaf="#2fbf71", key="#111111",
                   panel="#ffffff", panel2="#fff4d6", border="#111111", text="#111111", muted="#444444", faint="#dddddd", dot="#f0dfae", a1="#ffde59", a2="#ff6ad5", a3="#4d9dff", warn="#c2410c"),
    ),
}



# =========================================================================== terminal card

LOGO = {"A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
        "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"]}


def logo(x0, y0, px, fill):
    cells = []
    for li, ch in enumerate("AR"):
        for r, row in enumerate(LOGO[ch]):
            for c, v in enumerate(row):
                if v == "1":
                    cells.append(f'<rect x="{x0 + (li * 6 + c) * px}" y="{y0 + r * px}" width="{px - 2}" height="{px - 2}" rx="{px * .12:.1f}" fill="{fill}" class="px" style="animation-delay:{(r + c + li * 5) * .04:.2f}s"/>')
    return "".join(cells)


def age(since: dt.datetime) -> str:
    today = dt.date.today()
    d = since.date()
    years = today.year - d.year - ((today.month, today.day) < (d.month, d.day))
    months = (today.year - d.year) * 12 + today.month - d.month - (today.day < d.day) - years * 12
    anchor_m = d.month + years * 12 + months
    ay, am = d.year + (anchor_m - 1) // 12, (anchor_m - 1) % 12 + 1
    try:
        anchor = dt.date(ay, am, d.day)
    except ValueError:
        anchor = dt.date(ay, am, 28)
    days = (today - anchor).days
    p = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return f"{p(years, 'year')}, {p(months, 'month')}, {p(days, 'day')}"


def chrome(S, t, Wd, Hd, title):
    kind, r = S["term"]["chrome"], S["term"]["radius"]
    f = S["fonts"]
    if kind == "mac":
        return (f'<path d="M.5 {r + .5}a{r} {r} 0 0 1 {r} -{r}h{Wd - 2 * r - 1}a{r} {r} 0 0 1 {r} {r}v{36 - r}h-{Wd - 1}z" fill="{t["panel2"]}"/>'
                f'<line x1="0" y1="36" x2="{Wd}" y2="36" stroke="{t["border"]}"/>'
                f'<circle cx="22" cy="18" r="6" fill="#ff5f57"/><circle cx="42" cy="18" r="6" fill="#febc2e"/><circle cx="62" cy="18" r="6" fill="#28c840"/>'
                f'<text x="{Wd / 2}" y="23" text-anchor="middle" class="cap">{esc(title)}</text>')
    if kind == "bar":
        return (f'<rect x="1" y="1" width="{Wd - 2}" height="35" fill="{t["panel2"]}"/><line x1="0" y1="36" x2="{Wd}" y2="36" stroke="{t["border"]}" stroke-dasharray="6 4"/>'
                f'<text x="20" y="23" class="cap">FIG. 02 — {esc(title.upper())}</text><text x="{Wd - 20}" y="23" text-anchor="end" class="cap">REV {dt.date.today():%y.%m}</text>')
    if kind == "rule":
        return (f'<line x1="30" x2="{Wd - 30}" y1="38" y2="38" stroke="{t["text"]}" stroke-width="2.5"/><line x1="30" x2="{Wd - 30}" y1="44" y2="44" stroke="{t["text"]}" stroke-width=".8"/>'
                f'<text x="30" y="26" class="cap">THE PROFILE</text><text x="{Wd - 30}" y="26" text-anchor="end" class="cap">UPDATED {dt.date.today():%d %b %Y}</text>')
    if kind == "brutal":
        return (f'<rect x="3" y="3" width="{Wd - 6 - 10}" height="36" fill="{t["a1"]}" stroke="{t["border"]}" stroke-width="4"/>'
                "".join(f'<rect x="{18 + i * 16}" y="15" width="10" height="10" fill="#111"/>' for i in range(3)) + f'<text x="72" y="27" class="cap" style="fill:#111;font-weight:700">{esc(title.upper())}</text>')
    # crt
    return f'<text x="24" y="28" class="cap">{esc(title)}</text><line x1="20" x2="{Wd - 20}" y1="38" y2="38" stroke="{t["border"]}"/>'


def terminal(S, t, s):
    f = S["fonts"]
    mono = f["mono"]
    scale = S["term"].get("scale", 1)
    cw = 9.0                       # target char width in px
    fs = cw / adv(mono)            # font size that gives that width
    LH = 22 * min(scale, 1.15)
    shadow = S["card"]["shadow"] == "hard"
    Wd = 985 - (10 if shadow else 0)
    sections = [
        ("title",), ("rule",),
        ("kv", "Role", "SE student @ NUST · class of 2027"), ("kv", "Location", "Pakistan"),
        ("kv", "Experience", "2+ yrs · 60+ web projects for businesses"), ("kv", "Focus", "Full-Stack · Edge AI / TinyML · Security"),
        ("gap",),
        ("kv", "Languages.Code", "TypeScript, Python, Go, Java, PHP"), ("kv", "Stack.Web", "Next.js, React, Node.js, Tailwind, Three.js"),
        ("kv", "Stack.Data", "Postgres, Supabase, SQLite, MongoDB"), ("kv", "Stack.Hardware", "ESP32, LoRa, MQTT, TensorFlow Lite Micro"),
        ("gap",),
        ("kv", "Research", "fair-genD deepfakes · 97% acc · 0.98 AUROC"), ("kv", "Built", "Private blockchain, Hyperledger Fabric"),
        ("kv", "Certified", "Machine Learning (Andrew Ng, Coursera)"), ("kv", "Offline", "Football · Snooker · Urdu fiction"),
        ("gap",), ("head", "GitHub Stats"),
        ("stats", [("Repos", s["repo_count"]), ("Live apps", s["live"]), ("Followers", s["followers"])]),
        ("stats", [("Contributions", s["all_time"]), ("This year", s["last_year"]), ("Commits", s["commits"] if s["commits"] is not None else "n/a")]),
        ("kv", "Uptime", age(s["created"])),
    ]
    x0, y = 390, 72
    rows, i = [], 0
    for sec in sections:
        k = sec[0]
        d = f'style="animation-delay:{.25 + i * .06:.2f}s"'
        if k == "gap":
            y += LH * .5
            continue
        if k == "title":
            rows.append(f'<text x="{x0}" y="{y}" class="ln" {d}><tspan class="k">abdur</tspan><tspan class="m">@</tspan><tspan class="k">nust</tspan></text>')
        elif k == "rule":
            rows.append(f'<line x1="{x0}" x2="{x0 + 54 * cw}" y1="{y - 5}" y2="{y - 5}" stroke="{t["muted"]}" class="ln" {d}/>')
        elif k == "head":
            hx = x0 + (len(sec[1]) + 3) * cw
            rows.append(f'<g class="ln" {d}><line x1="{x0}" x2="{x0 + cw * 1.2:.0f}" y1="{y - 5}" y2="{y - 5}" stroke="{t["muted"]}"/><text x="{x0 + cw * 2}" y="{y}" class="h">{sec[1]}</text><line x1="{hx:.0f}" x2="{x0 + 54 * cw}" y1="{y - 5}" y2="{y - 5}" stroke="{t["muted"]}"/></g>')
        elif k == "kv":
            rows.append(f'<text x="{x0}" y="{y}" class="ln" {d}><tspan class="k">{esc(sec[1])}</tspan><tspan class="m">:{"." * max(2, 18 - len(sec[1]))} </tspan><tspan class="v">{esc(sec[2])}</tspan></text>')
        elif k == "stats":
            sp, col = [], 0
            for label, val in sec[1]:
                vs = f"{val:,}" if isinstance(val, int) else str(val)
                sp.append(f'<tspan x="{x0 + col}" class="k">{label}</tspan><tspan class="m">: </tspan><tspan class="n">{vs}</tspan>')
                col += 200
            rows.append(f'<text x="{x0}" y="{y}" class="ln" {d}>{"".join(sp)}</text>')
        y += LH
        i += 1
    y += 10
    bar_w, bx = Wd - x0 - 40, x0
    langs = s["langs"]
    total = sum(v for _, v, _ in langs) or 1
    bars, legend, lx, ly = [], [], x0, y + 32
    lfs = fs * 13 / 15
    for name, v, col in langs:
        w = bar_w * v / total
        bars.append(f'<rect x="{bx:.1f}" y="{y}" width="{max(w - 2, 1):.1f}" height="10" fill="{col}"/>')
        bx += w
        label = f"{name} {100 * v / total:.1f}%"
        lw = len(label) * lfs * adv(mono)
        if lx + lw + 24 > Wd - 30:
            lx, ly = x0, ly + 22
        legend.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{col}"/><text x="{lx + 15}" y="{ly}" class="lg">{esc(label)}</text>')
        lx += lw + 34
    Hd = int(ly + 34)
    r = S["term"]["radius"]
    bg = card_bg(S, t, Wd, Hd, r, "t")
    frame = card_frame(S, t, Wd, Hd, r, Wd + Hd)
    body = f"""<defs>
<linearGradient id="tlg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['a1']}"/><stop offset=".55" stop-color="{t['a2']}"/><stop offset="1" stop-color="{t['a3']}"/></linearGradient>
<clipPath id="bar"><rect x="{x0}" y="{y}" width="{bar_w}" height="10" rx="5"/></clipPath>{bg[0]}</defs>
<style>
text{{font-family:{fam(mono)};font-size:{fs:.1f}px}}
.ln{{animation:in .35s ease-out both}}
.k{{fill:{t.get('key', t['a1'])};font-family:{fam(f['monob'])}}}.v{{fill:{t['text']}}}.m{{fill:{t['muted']}}}
.n{{fill:{t['warn']};font-family:{fam(f['monob'])}}}.h{{fill:{t['text']};font-family:{fam(f['monob'])}}}
.lg{{font-size:{lfs:.1f}px;fill:{t['muted']}}}.cap{{font-size:{lfs:.1f}px;fill:{t['muted']}}}
.px{{animation:px .4s ease-out both}}.cursor{{animation:blink 1s steps(1) infinite}}
@keyframes in{{from{{opacity:0;transform:translateX(-6px)}}}}@keyframes px{{from{{opacity:0}}}}@keyframes blink{{50%{{opacity:0}}}}
{bg[2]}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
{shadow_rect(S, t, Wd, Hd, r)}
<rect x="1" y="1" width="{Wd - 2}" height="{Hd - 2}" rx="{r}" fill="{t['panel']}"/>{bg[1]}{frame}
{chrome(S, t, Wd, Hd, "abdur@nust: ~ — neofetch")}
{logo(40, 120, 26, "url(#tlg)")}
<text x="40" y="{120 + 7 * 26 + 40}" class="cap">stats refresh daily via GitHub Actions</text>
<text x="40" y="{120 + 7 * 26 + 62}" class="cap">last run {dt.date.today().isoformat()}<tspan class="cursor"> ▌</tspan></text>
{''.join(rows)}
<g clip-path="url(#bar)" class="ln" style="animation-delay:{.25 + i * .06:.2f}s">{''.join(bars)}</g>
<g class="ln" style="animation-delay:{.3 + i * .06:.2f}s">{''.join(legend)}</g>"""
    Wsvg = 985
    return svg(Wsvg, Hd + (10 if shadow else 0), body, "neofetch-style summary of Abd Ur Rehman with live GitHub stats",
               tuple(dict.fromkeys([mono, f["monob"]])))


# =========================================================================== project cards


def shadow_rect(S, t, Wd, Hd, r):
    if S["card"]["shadow"] != "hard":
        return ""
    return f'<rect x="10" y="10" width="{Wd - 2}" height="{Hd - 2}" rx="{r}" fill="{t.get("shadow", t["text"])}"/>'


def card_bg(S, t, Wd, Hd, r, uid):
    """(defs, elements, css) for the card background effect."""
    fx = S["card"]["fx"]
    clip = f'<clipPath id="{uid}c"><rect x="1" y="1" width="{Wd - 2}" height="{Hd - 2}" rx="{r}"/></clipPath>'
    if fx == "glow":
        return (clip + f'<radialGradient id="{uid}g" cx="1" cy="0" r="1"><stop offset="0" stop-color="{t["a1"]}" stop-opacity=".16"/><stop offset=".6" stop-color="{t["a1"]}" stop-opacity="0"/></radialGradient>',
                f'<rect x="1" y="1" width="{Wd - 2}" height="{Hd - 2}" rx="{r}" fill="url(#{uid}g)"/>', "")
    if fx == "grid":
        return (clip + f'<pattern id="{uid}p" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{t["dot"]}" stroke-width="1"/></pattern>',
                f'<rect x="1" y="1" width="{Wd - 2}" height="{Hd - 2}" rx="{r}" fill="url(#{uid}p)"/>', "")
    if fx == "scan":
        return (clip + f'<pattern id="{uid}s" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="2" fill="{t["scan"]}"/></pattern>',
                f'<rect x="1" y="1" width="{Wd - 2}" height="{Hd - 2}" rx="{r}" fill="url(#{uid}s)" style="pointer-events:none"/>', "")
    if fx == "blob":
        return (clip + f'<filter id="{uid}b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>',
                f'<g clip-path="url(#{uid}c)"><g filter="url(#{uid}b)" opacity="{t.get("blob", .4)}"><circle cx="{Wd}" cy="0" r="{Hd * .55:.0f}" fill="{t["a1"]}" class="bA"/><circle cx="{Wd * .7:.0f}" cy="{Hd}" r="{Hd * .4:.0f}" fill="{t["a2"]}" class="bB"/></g></g>',
                ".bA{animation:bA 12s ease-in-out infinite alternate}.bB{animation:bA 15s ease-in-out infinite alternate-reverse}@keyframes bA{to{transform:translate(-60px,30px)}}")
    return (clip, "", "")


def card_frame(S, t, Wd, Hd, r, per):
    b = S["card"]["border"]
    base = f'<rect x="1" y="1" width="{Wd - 2}" height="{Hd - 2}" rx="{r}" fill="none" '
    if b == "run":
        return (base + f'stroke="{t["border"]}" stroke-width="1.5"/>'
                + f'<linearGradient id="rg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["a1"]}"/><stop offset=".5" stop-color="{t["a2"]}"/><stop offset="1" stop-color="{t["a3"]}"/></linearGradient>'
                + base + f'stroke="url(#rg)" stroke-width="2" stroke-dasharray="{per * .18:.0f} {per * .82:.0f}" class="run"/>'
                + f'<style>.run{{animation:run 6s linear infinite}}@keyframes run{{to{{stroke-dashoffset:-{per}}}}}</style>')
    if b == "neon":
        return (f'<filter id="ng" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="3.5"/></filter>'
                + base + f'stroke="{t["a1"]}" stroke-width="3" filter="url(#ng)" class="nf"/>' + base + f'stroke="{t["a1"]}" stroke-width="1.5"/>'
                + '<style>.nf{animation:nf 3s ease-in-out infinite}@keyframes nf{50%{opacity:.45}}</style>')
    if b == "phosphor":
        return base + f'stroke="{t["a1"]}" stroke-width="2" stroke-opacity=".7"/>'
    if b == "dashed":
        ticks = "".join(f'<path d="M{x} {y}h{dx}M{x} {y}v{dy}" stroke="{t["text"]}" stroke-width="2"/>' for x, y, dx, dy in [(8, 8, 14, 14), (Wd - 8, 8, -14, 14), (8, Hd - 8, 14, -14), (Wd - 8, Hd - 8, -14, -14)])
        return base + f'stroke="{t["border"]}" stroke-width="1.2"/><rect x="14" y="14" width="{Wd - 28}" height="{Hd - 28}" fill="none" stroke="{t["border"]}" stroke-dasharray="5 5" stroke-opacity=".6"/>' + ticks
    if b == "rule":
        return f'<line x1="0" x2="{Wd}" y1="2" y2="2" stroke="{t["text"]}" stroke-width="4"/><line x1="0" x2="{Wd}" y1="{Hd - 1}" y2="{Hd - 1}" stroke="{t["border"]}"/>'
    if b == "glass":
        return base + f'stroke="{t["border"]}" stroke-width="1.5"/>'
    if b == "thick":
        return f'<rect x="2.5" y="2.5" width="{Wd - 5}" height="{Hd - 5}" rx="{r}" fill="none" stroke="{t["border"]}" stroke-width="5"/>'
    return base + f'stroke="{t["border"]}"/>'


def card(S, t, p):
    f = S["fonts"]
    c = S["card"]
    scale = c.get("scale", 1)
    shadow = c["shadow"] == "hard"
    Wd, Hd = (470, 240) if shadow else (480, 250)
    r = c["radius"]
    body_size = c.get("body_size", 14.5) * (scale if f["body"] == "vt323" else 1)
    while True:  # shrink until the description fits in 3 lines
        lines = wrap_px(p["desc"], f["body"], body_size, Wd - 64)
        if len(lines) <= 3 or body_size < 10:
            break
        body_size -= .5
    lh = body_size * 1.42
    desc = "".join(f'<text x="28" y="{104 + i * lh:.0f}" class="desc">{esc(l)}</text>' for i, l in enumerate(lines))
    chip_fs = 11.5 * scale
    chips, cx = [], 28
    for tech in p["tech"]:
        w = 18 + len(tech) * chip_fs * adv(f["mono"])
        rr = 0 if r == 0 else (4 if r < 10 else 12)
        chips.append(f'<g transform="translate({cx:.0f},{Hd - 46})"><rect width="{w:.0f}" height="24" rx="{rr}" fill="{t["panel2"]}" stroke="{t["border"]}" stroke-width="{2 if shadow else 1}"/><text x="{w / 2:.0f}" y="16.5" text-anchor="middle" class="chip">{esc(tech)}</text></g>')
        cx += w + 8
    title = p["title"].upper() if f["title"] in ("archivo", "chakra", "audiowide") else p["title"]
    title_size = {"vt323": 34, "iserif": 34, "archivo": 22, "syne": 23, "audiowide": 20, "chakra": 24}.get(f["title"], 23)
    title_size = min(title_size, (Wd - 28 - 72) / text_w(title, f["title"], 1))
    kick_ls = 1.4 if scale == 1 else .5
    kick_w = text_w(p["kicker"], f["monob"], 11.5 * scale, kick_ls)
    bg = card_bg(S, t, Wd, Hd, r, "k")
    per = 2 * (Wd + Hd)
    body = f"""<defs>{bg[0]}</defs>
<style>
.t{{font:{title_size:.1f}px {fam(f['title'])};fill:{t['text']}}}
.kick{{font:{11.5 * scale:.1f}px {fam(f['monob'])};fill:{t['a1'] if f['title'] != 'archivo' else '#111'};letter-spacing:{kick_ls}px}}
.desc{{font:{body_size:.1f}px {fam(f['body'])};fill:{t['muted']}}}
.metric{{font:{13 * scale:.1f}px {fam(f['monob'])};fill:{t['warn']}}}
.chip{{font:{chip_fs:.1f}px {fam(f['mono'])};fill:{t['muted']}}}
.arrow{{animation:nudge 1.8s ease-in-out infinite}}@keyframes nudge{{50%{{transform:translateX(4px)}}}}
{bg[2]}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
{shadow_rect(S, t, Wd, Hd, r)}
<rect x="1" y="1" width="{Wd - 2}" height="{Hd - 2}" rx="{r}" fill="{t['panel']}"/>{bg[1]}{card_frame(S, t, Wd, Hd, r, per)}
{f'<rect x="20" y="22" width="{kick_w + 16:.0f}" height="24" fill="{t["a1"]}" stroke="{t["border"]}" stroke-width="2"/>' if f['title'] == 'archivo' else ''}
<text x="28" y="{39 if f['title'] == 'archivo' else 40}" class="kick">{esc(p['kicker'])}</text>
<text x="28" y="78" class="t">{esc(title)}</text>
<g class="arrow"><path d="M{Wd - 50} 62l8 8-8 8M{Wd - 58} 70h16" fill="none" stroke="{t['a1'] if f['title'] != 'archivo' else t['text']}" stroke-width="2.4" stroke-linecap="{'square' if r == 0 else 'round'}" stroke-linejoin="{'miter' if r == 0 else 'round'}"/></g>
{desc}
<text x="28" y="{Hd - 64}" class="metric">{glyph('▸', f['monob'], '→')} {esc(p['metric'])}</text>
{''.join(chips)}"""
    return svg(480, 250, body, f"{p['title']}: {p['desc']}", tuple(dict.fromkeys([f["title"], f["body"], f["mono"], f["monob"]])))
