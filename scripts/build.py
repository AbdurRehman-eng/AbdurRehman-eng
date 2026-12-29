"""Builds every generated asset of the profile README.

Runs with the standard library only. With GITHUB_TOKEN set it uses the GraphQL
API; without it, it falls back to the public REST API and the public
contributions page (fine for a local run, rate limited to 60 calls/hour).

    python scripts/build.py
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import textwrap
import urllib.request
from pathlib import Path

USER = os.environ.get("USER_NAME", "AbdurRehman-eng")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("ACCESS_TOKEN")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README = ROOT / "README.md"

# Repos that never show up in "recently shipped".
HIDE = re.compile(r"(^lab|lab\d*$|lab\d|assign|^task\d|hello-world|demo$|^softwareconstruction|^softconstruct)", re.I)

MONO = "ui-monospace,SFMono-Regular,'JetBrains Mono','Cascadia Code',Consolas,'Liberation Mono',Menlo,monospace"
SANS = "'Segoe UI',-apple-system,BlinkMacSystemFont,'Inter','Helvetica Neue',Arial,sans-serif"

THEMES = {
    "dark": dict(
        bg0="#07090d", bg1="#0c1a16", panel="#0d1117", panel2="#111821", border="#1f2a33",
        text="#e6edf3", muted="#8b949e", faint="#30363d", dot="#1b2a26",
        a1="#3ecf8e", a2="#22d3ee", a3="#a78bfa", warn="#f7b955", key="#3ecf8e", val="#c9d1d9",
    ),
    "light": dict(
        bg0="#ffffff", bg1="#ecfbf4", panel="#ffffff", panel2="#f6f8fa", border="#d0d7de",
        text="#1f2328", muted="#59636e", faint="#d8dee4", dot="#d5ece2",
        a1="#0f9f63", a2="#0891b2", a3="#7c3aed", warn="#b7791f", key="#0f9f63", val="#24292f",
    ),
}

# --------------------------------------------------------------------------- data


def _get(url: str, data: bytes | None = None, accept="application/vnd.github+json"):
    headers = {"Accept": accept, "User-Agent": "profile-readme-builder"}
    if TOKEN:
        headers["Authorization"] = f"bearer {TOKEN}"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode()
    return json.loads(body) if accept.endswith("json") else body


def gql(query: str, **variables):
    out = _get("https://api.github.com/graphql", json.dumps({"query": query, "variables": variables}).encode())
    if out.get("errors"):
        raise RuntimeError(out["errors"])
    return out["data"]


def fetch_graphql() -> dict:
    q = """
    query($login:String!){ user(login:$login){
      createdAt followers{totalCount}
      repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,REPOSITORY]){totalCount}
      repositories(ownerAffiliations:OWNER, privacy:PUBLIC, first:100, orderBy:{field:PUSHED_AT,direction:DESC}){
        totalCount
        nodes{ name description url homepageUrl isFork pushedAt stargazerCount
               primaryLanguage{name color}
               languages(first:12, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{name color} } } }
      }
      contributionsCollection{ contributionCalendar{ totalContributions } }
    }}"""
    u = gql(q, login=USER)["user"]
    created = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    all_time, commits = 0, 0
    yq = """query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
      contributionsCollection(from:$from,to:$to){ totalCommitContributions restrictedContributionsCount
        contributionCalendar{ totalContributions } } } }"""
    for year in range(created.year, dt.date.today().year + 1):
        c = gql(yq, login=USER, **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"})
        cc = c["user"]["contributionsCollection"]
        all_time += cc["contributionCalendar"]["totalContributions"]
        commits += cc["totalCommitContributions"] + cc["restrictedContributionsCount"]
    repos = []
    for n in u["repositories"]["nodes"]:
        repos.append(dict(
            name=n["name"], description=n["description"], url=n["url"], homepage=n["homepageUrl"],
            fork=n["isFork"], pushed=n["pushedAt"], stars=n["stargazerCount"],
            language=(n["primaryLanguage"] or {}).get("name"),
            languages={e["node"]["name"]: e["size"] for e in n["languages"]["edges"]},
            colors={e["node"]["name"]: e["node"]["color"] for e in n["languages"]["edges"]},
        ))
    return dict(
        created=created, followers=u["followers"]["totalCount"], repos=repos,
        contributed=u["repositoriesContributedTo"]["totalCount"],
        last_year=u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        all_time=all_time, commits=commits,
    )


def _contributions(params: str = "") -> int:
    page = _get(f"https://github.com/users/{USER}/contributions{params}", accept="text/html")
    m = re.search(r"([\d,]+)\s+contributions?\s+in", page)
    return int(m.group(1).replace(",", "")) if m else 0


def fetch_public() -> dict:
    cache = os.environ.get("PREVIEW_CACHE")  # dir with user.json + repos.json, for offline previews
    if cache:
        u = json.loads(Path(cache, "user.json").read_text(encoding="utf-8"))
        raw = json.loads(Path(cache, "repos.json").read_text(encoding="utf-8"))
    else:
        u = _get(f"https://api.github.com/users/{USER}")
        raw = _get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
    created = dt.datetime.fromisoformat(u["created_at"].replace("Z", "+00:00"))
    repos = []
    for r in raw:
        try:
            langs = {} if r["fork"] or cache else _get(r["languages_url"])
        except Exception:
            langs = {}
        if not langs and r["language"] and not r["fork"]:
            langs = {r["language"]: max(r["size"], 1) * 1024}  # rough estimate from repo size
        repos.append(dict(
            name=r["name"], description=r["description"], url=r["html_url"], homepage=r["homepage"],
            fork=r["fork"], pushed=r["pushed_at"], stars=r["stargazers_count"], language=r["language"],
            languages=langs, colors={},
        ))
    all_time = sum(_contributions(f"?from={y}-01-01&to={y}-12-31") for y in range(created.year, dt.date.today().year + 1))
    return dict(
        created=created, followers=u["followers"], repos=repos, contributed=None,
        last_year=_contributions(), all_time=all_time, commits=None,
    )


LANG_COLORS = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#3572A5", "Java": "#b07219",
    "Go": "#00ADD8", "PHP": "#4F5D95", "HTML": "#e34c26", "CSS": "#663399", "C++": "#f34b7d",
    "PLpgSQL": "#336790", "Shell": "#89e051", "C": "#555555", "Dockerfile": "#384d54",
}

# --------------------------------------------------------------------------- helpers


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def age(since: dt.datetime) -> str:
    today = dt.date.today()
    d = since.date()
    years = today.year - d.year - ((today.month, today.day) < (d.month, d.day))
    anchor = d.replace(year=d.year + years)
    months = (today.year - anchor.year) * 12 + today.month - anchor.month - (today.day < anchor.day)
    m_anchor_month = (anchor.month - 1 + months) % 12 + 1
    m_anchor_year = anchor.year + (anchor.month - 1 + months) // 12
    try:
        m_anchor = anchor.replace(year=m_anchor_year, month=m_anchor_month)
    except ValueError:
        m_anchor = anchor.replace(year=m_anchor_year, month=m_anchor_month, day=28)
    days = (today - m_anchor).days
    plural = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return f"{plural(years, 'year')}, {plural(months, 'month')}, {plural(days, 'day')}"


def ago(iso: str) -> str:
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    days = (dt.datetime.now(dt.timezone.utc) - t).days
    if days < 1:
        return "today"
    if days < 30:
        return f"{days}d ago"
    if days < 365:
        return f"{days // 30}mo ago"
    return f"{days // 365}y ago"


def svg_wrap(w: int, h: int, body: str, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(title)}">\n<title>{esc(title)}</title>\n{body}\n</svg>\n'
    )


# --------------------------------------------------------------------------- hero


def hero(t: dict) -> str:
    W, H = 1200, 400
    # neural net on the right: 4 layers, the shape of the irrigation forecaster (8-24-16-6), scaled down
    layers = [5, 7, 6, 3]
    xs = [770, 880, 990, 1100]
    nodes = []
    for li, (n, x) in enumerate(zip(layers, xs)):
        span = 250
        top = 200 - span / 2
        for i in range(n):
            y = top + (span * (i + 0.5) / n)
            nodes.append((li, x, y))
    edges, k = [], 0
    for li in range(len(layers) - 1):
        a = [p for p in nodes if p[0] == li]
        b = [p for p in nodes if p[0] == li + 1]
        for (_, x1, y1) in a:
            for (_, x2, y2) in b:
                k += 1
                dur = 1.6 + (k * 37 % 19) / 10
                hot = k % 4 == 0
                edges.append(
                    f'<line x1="{x1}" y1="{y1:.1f}" x2="{x2}" y2="{y2:.1f}" stroke="{t["a1"] if hot else t["faint"]}" '
                    f'stroke-width="{1.2 if hot else 0.8}" stroke-opacity="{0.9 if hot else 0.7}"'
                    + (f' stroke-dasharray="3 9" class="flow" style="animation-duration:{dur:.1f}s"' if hot else "")
                    + "/>"
                )
    circles = []
    for j, (li, x, y) in enumerate(nodes):
        col = [t["a2"], t["a1"], t["a1"], t["a3"]][li]
        circles.append(
            f'<circle cx="{x}" cy="{y:.1f}" r="7" fill="{t["panel"]}" stroke="{col}" stroke-width="2"/>'
            f'<circle cx="{x}" cy="{y:.1f}" r="3.2" fill="{col}" class="pulse" style="animation-delay:{(j * 0.23) % 2.4:.2f}s"/>'
        )
    roles = ["Full-Stack Engineer", "Edge AI &amp; TinyML Builder", "Security &amp; ML Enthusiast"]
    role_els = "".join(
        f'<text x="72" y="236" class="role r{i}">{r}</text>' for i, r in enumerate(roles)
    )
    chips, cx = [], 72
    for label in ["NUST · SE ’27", "Pakistan", "60+ projects shipped"]:
        w = 22 + len(label) * 8.2
        chips.append(
            f'<g transform="translate({cx:.0f},276)"><rect width="{w:.0f}" height="30" rx="15" fill="{t["panel2"]}" '
            f'stroke="{t["border"]}"/><text x="{w / 2:.0f}" y="20" text-anchor="middle" class="chip">{label}</text></g>'
        )
        cx += w + 10
    body = f"""
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['bg0']}"/><stop offset="1" stop-color="{t['bg1']}"/></linearGradient>
  <linearGradient id="name" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{t['a1']}"/><stop offset=".5" stop-color="{t['a2']}"/><stop offset="1" stop-color="{t['a3']}"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-0.4 0;0.4 0;-0.4 0" dur="8s" repeatCount="indefinite"/>
  </linearGradient>
  <radialGradient id="glow1"><stop offset="0" stop-color="{t['a1']}" stop-opacity=".28"/><stop offset="1" stop-color="{t['a1']}" stop-opacity="0"/></radialGradient>
  <radialGradient id="glow2"><stop offset="0" stop-color="{t['a3']}" stop-opacity=".22"/><stop offset="1" stop-color="{t['a3']}" stop-opacity="0"/></radialGradient>
  <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.2" fill="{t['dot']}"/></pattern>
  <linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['a1']}" stop-opacity="0"/><stop offset="1" stop-color="{t['a1']}" stop-opacity=".18"/></linearGradient>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
</defs>
<style>
  .hello{{font:600 18px {MONO};fill:{t['a1']}}}
  .name{{font:800 66px {SANS};letter-spacing:-1.5px}}
  .role{{font:600 26px {MONO};fill:{t['text']};opacity:0;animation:role 9s infinite}}
  .r1{{animation-delay:3s}} .r2{{animation-delay:6s}}
  .chip{{font:600 13px {MONO};fill:{t['muted']}}}
  .cursor{{animation:blink 1s steps(1) infinite}}
  .flow{{animation:flow 2s linear infinite}}
  .pulse{{animation:pulse 2.4s ease-in-out infinite}}
  .drift1{{animation:drift 14s ease-in-out infinite alternate}}
  .drift2{{animation:drift 18s ease-in-out infinite alternate-reverse}}
  .scan{{animation:scan 6s linear infinite}}
  .rise{{animation:rise .9s cubic-bezier(.2,.8,.2,1) both}}
  @keyframes role{{0%{{opacity:0;transform:translateY(10px)}}4%,30%{{opacity:1;transform:none}}34%,100%{{opacity:0;transform:translateY(-10px)}}}}
  @keyframes blink{{50%{{opacity:0}}}}
  @keyframes flow{{to{{stroke-dashoffset:-24}}}}
  @keyframes pulse{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
  @keyframes drift{{to{{transform:translate(60px,30px)}}}}
  @keyframes scan{{from{{transform:translateY(-120px)}}to{{transform:translateY({H}px)}}}}
  @keyframes rise{{from{{opacity:0;transform:translateY(14px)}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}} .r0{{opacity:1}} .scan{{display:none}}}}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  <rect width="{W}" height="{H}" fill="url(#dots)"/>
  <circle cx="300" cy="80" r="260" fill="url(#glow1)" class="drift1"/>
  <circle cx="980" cy="330" r="280" fill="url(#glow2)" class="drift2"/>
  <rect y="0" width="{W}" height="120" fill="url(#scan)" class="scan"/>
  <g>{''.join(edges)}</g>
  <g>{''.join(circles)}</g>
  <text x="770" y="356" class="chip" text-anchor="start">inputs</text>
  <text x="1100" y="356" class="chip" text-anchor="middle">forecast</text>
  <g class="rise"><text x="72" y="100" class="hello">&gt; whoami<tspan class="cursor">_</tspan></text></g>
  <g class="rise" style="animation-delay:.15s"><text x="68" y="172" class="name" fill="url(#name)">Abd Ur Rehman</text></g>
  <g class="rise" style="animation-delay:.3s">{role_els}</g>
  <g class="rise" style="animation-delay:.45s">{''.join(chips)}</g>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="none" stroke="{t['border']}"/>
"""
    return svg_wrap(W, H, body, "Abd Ur Rehman: Full-Stack Engineer, Edge AI and TinyML builder, security and ML enthusiast")


# --------------------------------------------------------------------------- terminal card

LOGO = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
}


def logo_lines() -> list[str]:
    rows = []
    for r in range(7):
        rows.append(" ".join("".join("██" if c == "1" else "  " for c in LOGO[ch][r]) for ch in "AR"))
    return rows


def terminal(t: dict, s: dict) -> str:
    W, LH = 985, 22
    langs = s["langs"]
    sections: list[tuple] = [
        ("title", f"abdur@nust"),
        ("rule", ""),
        ("kv", "Role", "SE student @ NUST · class of 2027"),
        ("kv", "Location", "Pakistan"),
        ("kv", "Experience", "2+ yrs · 60+ web projects for businesses"),
        ("kv", "Focus", "Full-Stack · Edge AI / TinyML · Security"),
        ("gap",),
        ("kv", "Languages.Code", "TypeScript, Python, Go, Java, PHP"),
        ("kv", "Stack.Web", "Next.js, React, Node.js, Tailwind, Three.js"),
        ("kv", "Stack.Data", "Postgres, Supabase, SQLite, MongoDB"),
        ("kv", "Stack.Hardware", "ESP32, LoRa, MQTT, TensorFlow Lite Micro"),
        ("gap",),
        ("kv", "Research", "fair-genD deepfakes · 97% acc · 0.98 AUROC"),
        ("kv", "Built", "Private blockchain, Hyperledger Fabric"),
        ("kv", "Certified", "Machine Learning (Andrew Ng, Coursera)"),
        ("kv", "Offline", "Football · Snooker · Urdu fiction"),
        ("gap",),
        ("head", "GitHub Stats"),
        ("stats", [("Repos", s["repo_count"]), ("Live apps", s["live"]), ("Followers", s["followers"])]),
        ("stats", [("Contributions", s["all_time"]), ("This year", s["last_year"]),
                   ("Commits", s["commits"] if s["commits"] is not None else "n/a")]),
        ("kv", "Uptime", age(s["created"])),
    ]
    x0, top = 390, 68
    rows, y, i = [], top, 0
    for sec in sections:
        kind = sec[0]
        delay = f'style="animation-delay:{0.25 + i * 0.06:.2f}s"'
        if kind == "gap":
            y += LH * 0.5
            continue
        if kind == "title":
            rows.append(f'<text x="{x0}" y="{y}" class="ln" {delay}><tspan class="k">abdur</tspan><tspan class="m">@</tspan><tspan class="k">nust</tspan></text>')
        elif kind == "rule":
            rows.append(f'<text x="{x0}" y="{y}" class="ln m" {delay}>{"─" * 54}</text>')
        elif kind == "head":
            rows.append(f'<text x="{x0}" y="{y}" class="ln" {delay}><tspan class="m">─ </tspan><tspan class="h">{sec[1]}</tspan><tspan class="m"> {"─" * (50 - len(sec[1]))}</tspan></text>')
        elif kind == "kv":
            key, val = sec[1], sec[2]
            dots = "." * max(2, 18 - len(key))
            rows.append(f'<text x="{x0}" y="{y}" class="ln" {delay}><tspan class="k">{esc(key)}</tspan><tspan class="d">:{dots} </tspan><tspan class="v">{esc(val)}</tspan></text>')
        elif kind == "stats":
            spans, col = [], 0
            for label, val in sec[1]:
                val_s = f"{val:,}" if isinstance(val, int) else str(val)
                spans.append(f'<tspan x="{x0 + col}" class="k">{label}</tspan><tspan class="d">: </tspan><tspan class="n">{val_s}</tspan>')
                col += 200
            rows.append(f'<text x="{x0}" y="{y}" class="ln" {delay}>{"".join(spans)}</text>')
        y += LH
        i += 1
    # language bar
    y += 10
    bar_w, bx = W - x0 - 40, x0
    total = sum(v for _, v, _ in langs) or 1
    bars, legend, lx, ly = [], [], x0, y + 32
    for name, v, col in langs:
        w = bar_w * v / total
        bars.append(f'<rect x="{bx:.1f}" y="{y}" width="{max(w - 2, 1):.1f}" height="10" fill="{col}"/>')
        bx += w
        label = f"{name} {100 * v / total:.1f}%"
        if lx + len(label) * 7.8 + 24 > W - 30:
            lx, ly = x0, ly + 22
        legend.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{col}"/><text x="{lx + 15}" y="{ly}" class="lg">{esc(label)}</text>')
        lx += len(label) * 7.8 + 34
    H = ly + 34
    logo = "".join(
        f'<text x="40" y="{150 + r * 26}" class="logo" xml:space="preserve">{esc(line)}</text>' for r, line in enumerate(logo_lines())
    )
    body = f"""
<defs>
  <linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['a1']}"/><stop offset=".55" stop-color="{t['a2']}"/><stop offset="1" stop-color="{t['a3']}"/></linearGradient>
  <clipPath id="bar"><rect x="{x0}" y="{y}" width="{bar_w}" height="10" rx="5"/></clipPath>
</defs>
<style>
  text{{font-family:{MONO};font-size:15px}}
  .ln{{animation:in .35s ease-out both}}
  .k{{fill:{t['key']};font-weight:700}} .v{{fill:{t['val']}}} .d{{fill:{t['muted']}}} .m{{fill:{t['muted']}}}
  .n{{fill:{t['warn']};font-weight:700}} .h{{fill:{t['text']};font-weight:700}}
  .logo{{font-size:22px;fill:url(#lg);letter-spacing:-1px}}
  .lg{{font-size:13px;fill:{t['muted']}}}
  .cap{{font-size:13px;fill:{t['muted']}}}
  .cursor{{animation:blink 1s steps(1) infinite}}
  @keyframes in{{from{{opacity:0;transform:translateX(-6px)}}}}
  @keyframes blink{{50%{{opacity:0}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="{t['panel']}" stroke="{t['border']}"/>
<path d="M.5 14.5a14 14 0 0 1 14-14h{W - 29}a14 14 0 0 1 14 14v21h-{W - 1}z" fill="{t['panel2']}"/>
<line x1="0" y1="36" x2="{W}" y2="36" stroke="{t['border']}"/>
<circle cx="22" cy="18" r="6" fill="#ff5f57"/><circle cx="42" cy="18" r="6" fill="#febc2e"/><circle cx="62" cy="18" r="6" fill="#28c840"/>
<text x="{W / 2}" y="23" text-anchor="middle" class="cap">abdur@nust: ~ — neofetch</text>
{logo}
<text x="40" y="{150 + 7 * 26 + 30}" class="cap">stats refresh daily via GitHub Actions</text>
<text x="40" y="{150 + 7 * 26 + 52}" class="cap">last run {dt.date.today().isoformat()}<tspan class="cursor"> ▌</tspan></text>
{''.join(rows)}
<g clip-path="url(#bar)" class="ln" style="animation-delay:{0.25 + i * 0.06:.2f}s">{''.join(bars)}</g>
<g class="ln" style="animation-delay:{0.3 + i * 0.06:.2f}s">{''.join(legend)}</g>
"""
    return svg_wrap(W, int(H), body, "neofetch-style summary of Abd Ur Rehman with live GitHub stats")


# --------------------------------------------------------------------------- project cards

FEATURED = [
    dict(
        slug="smart-irrigation", title="Predictive Smart Irrigation",
        kicker="EDGE AI · IoT · TEAM PROJECT",
        desc="Forecasts soil moisture 1–6 h ahead on an ESP32 and waters before the soil dries, over LoRa + MQTT, with a browser digital twin running the same INT8 model.",
        metric="0.72 KB INT8 model · RMSE 0.85%",
        tech=["ESP32", "TinyML", "LoRa", "MQTT", "Node-RED"],
        url="https://github.com/TaimoorAsad/Smart-Irrigation-IOT",
    ),
    dict(
        slug="wisdom-tree", title="Wisdom Tree Academy",
        kicker="DESKTOP · OFFLINE-FIRST",
        desc="School management and child diagnostic assessment suite. Runs fully offline on local SQLite and syncs to Supabase whenever the network comes back.",
        metric="Electron + React 19 · live web dashboard",
        tech=["Electron", "React 19", "SQLite", "Supabase"],
        url="https://github.com/AbdurRehman-eng/WisdomTreeAcademy-DesktopApp",
    ),
    dict(
        slug="lyricist", title="Lyricist",
        kicker="SEARCH ENGINE · FROM SCRATCH",
        desc="Lyrics search engine with its own inverted index, hybrid ranking, voice search and bigram spell correction, tuned to run on a 512 MB server.",
        metric="< 40 MB memory footprint",
        tech=["Python", "Flask", "SQLite", "React"],
        url="https://github.com/AbdurRehman-eng/Lyricist-backend",
    ),
    dict(
        slug="storemaker", title="StoreMaker",
        kicker="SAAS · E-COMMERCE BUILDER",
        desc="A store builder platform: merchants create and theme their own shops, with role-based access, templates, products and order processing.",
        metric="Go API + Next.js 15 frontend",
        tech=["Go", "Gin", "PostgreSQL", "Next.js"],
        url="https://github.com/AbdurRehman-eng/storemaker",
    ),
    dict(
        slug="3d-customizer", title="3D Product Customizer",
        kicker="WORDPRESS · WEBGL",
        desc="WordPress / WooCommerce plugin that lets shoppers recolor and restyle 3D product models in real time, then save a snapshot of their design.",
        metric="Real-time materials, lighting, screenshots",
        tech=["Three.js", "PHP", "WordPress", "WebGL"],
        url="https://github.com/AbdurRehman-eng/3D-customizer-plugin-for-wordpress",
    ),
    dict(
        slug="videocall", title="Videocall",
        kicker="REAL-TIME · ACCESSIBILITY",
        desc="Live video calling in the browser with real-time captions that can be translated on the fly, so people can talk across languages.",
        metric="Live captions + translation",
        tech=["Next.js", "TypeScript", "WebRTC"],
        url="https://github.com/AbdurRehman-eng/videocall",
    ),
]


def card(t: dict, p: dict) -> str:
    W, H = 480, 250
    lines = textwrap.wrap(p["desc"], 56)[:4]
    desc = "".join(f'<text x="28" y="{106 + i * 21}" class="desc">{esc(l)}</text>' for i, l in enumerate(lines))
    chips, cx = [], 28
    for tech in p["tech"]:
        w = 18 + len(tech) * 7.4
        chips.append(f'<g transform="translate({cx:.0f},{H - 46})"><rect width="{w:.0f}" height="24" rx="12" fill="{t["panel2"]}" stroke="{t["border"]}"/><text x="{w / 2:.0f}" y="16.5" text-anchor="middle" class="chip">{esc(tech)}</text></g>')
        cx += w + 8
    per = 2 * (W + H)
    body = f"""
<defs>
  <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['a1']}"/><stop offset=".5" stop-color="{t['a2']}"/><stop offset="1" stop-color="{t['a3']}"/></linearGradient>
  <radialGradient id="glow" cx="1" cy="0" r="1"><stop offset="0" stop-color="{t['a1']}" stop-opacity=".16"/><stop offset=".6" stop-color="{t['a1']}" stop-opacity="0"/></radialGradient>
</defs>
<style>
  .t{{font:800 23px {SANS};fill:{t['text']}}}
  .kick{{font:700 11.5px {MONO};fill:{t['a1']};letter-spacing:1.4px}}
  .desc{{font:400 14.5px {SANS};fill:{t['muted']}}}
  .metric{{font:700 13px {MONO};fill:{t['warn']}}}
  .chip{{font:600 11.5px {MONO};fill:{t['muted']}}}
  .run{{animation:run 6s linear infinite}}
  .arrow{{animation:nudge 1.8s ease-in-out infinite}}
  @keyframes run{{to{{stroke-dashoffset:-{per}}}}}
  @keyframes nudge{{50%{{transform:translateX(4px)}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t['panel']}"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#glow)"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="none" stroke="url(#g)" stroke-width="2"
      stroke-dasharray="{per * 0.18:.0f} {per * 0.82:.0f}" class="run"/>
<text x="28" y="40" class="kick">{esc(p['kicker'])}</text>
<text x="28" y="74" class="t">{esc(p['title'])}</text>
<g class="arrow"><path d="M{W - 50} 62l8 8-8 8M{W - 58} 70h16" fill="none" stroke="{t['a1']}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>
{desc}
<text x="28" y="{H - 64}" class="metric">▸ {esc(p['metric'])}</text>
{''.join(chips)}
"""
    return svg_wrap(W, H, body, f"{p['title']}: {p['desc']}")


# --------------------------------------------------------------------------- readme section


def recent_section(repos: list[dict]) -> str:
    rows = []
    for r in repos:
        if r["fork"] or r["name"] == USER or HIDE.search(r["name"]) or not r["description"]:
            continue
        desc = r["description"].strip().rstrip(".")
        if len(desc) > 90:
            desc = desc[:87].rsplit(" ", 1)[0] + "…"
        live = f" · [live]({r['homepage']})" if r.get("homepage") else ""
        lang = f"`{r['language']}` " if r["language"] else ""
        rows.append(f"- **[{r['name']}]({r['url']})** {lang}· {desc}{live} · <sub>{ago(r['pushed'])}</sub>")
        if len(rows) == 5:
            break
    return "\n".join(rows)


def replace_block(text: str, name: str, content: str) -> str:
    pat = re.compile(rf"(<!-- {name}:start -->).*?(<!-- {name}:end -->)", re.S)
    return pat.sub(lambda m: m.group(1) + "\n" + content + "\n" + m.group(2), text)


# --------------------------------------------------------------------------- main


def main() -> None:
    data = fetch_graphql() if TOKEN else fetch_public()
    own = [r for r in data["repos"] if not r["fork"]]
    totals: dict[str, int] = {}
    colors: dict[str, str] = {}
    for r in own:
        for lang, size in r["languages"].items():
            totals[lang] = totals.get(lang, 0) + size
        colors.update({k: v for k, v in r["colors"].items() if v})
    ranked = sorted(totals.items(), key=lambda kv: -kv[1])
    top = [(n, v, colors.get(n) or LANG_COLORS.get(n, "#8b949e")) for n, v in ranked[:6]]
    rest = sum(v for _, v in ranked[6:])
    if rest / max(sum(totals.values()), 1) >= 0.005:
        top.append(("Other", rest, "#6e7681"))
    stats = dict(
        repo_count=len(data["repos"]), stars=sum(r["stars"] for r in data["repos"]),
        live=sum(1 for r in own if r.get("homepage")),
        followers=data["followers"], all_time=data["all_time"], last_year=data["last_year"],
        commits=data["commits"], created=data["created"], langs=top,
    )
    (ASSETS / "cards").mkdir(parents=True, exist_ok=True)
    for mode, t in THEMES.items():
        (ASSETS / f"hero-{mode}.svg").write_text(hero(t), encoding="utf-8")
        (ASSETS / f"terminal-{mode}.svg").write_text(terminal(t, stats), encoding="utf-8")
        for p in FEATURED:
            (ASSETS / "cards" / f"{p['slug']}-{mode}.svg").write_text(card(t, p), encoding="utf-8")
    if README.exists():
        text = README.read_text(encoding="utf-8")
        README.write_text(replace_block(text, "recent", recent_section(data["repos"])), encoding="utf-8")
    print(json.dumps({k: v for k, v in stats.items() if k not in ("created", "langs")}, default=str))


if __name__ == "__main__":
    main()
