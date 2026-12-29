"""Builds every generated asset of the profile README.

Runs with the standard library only. With GITHUB_TOKEN set it uses the GraphQL
API; without it, it falls back to the public REST API and the public
contributions page (fine for a local run, rate limited to 60 calls/hour).

    python scripts/build.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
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

# The look of the whole profile. One of: neural, synthwave, crt, editorial, blueprint, aurora, brutal
STYLE = os.environ.get("PROFILE_STYLE", "brutal")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402
import explainers  # noqa: E402

# Repos that never show up in "recently shipped".
HIDE = re.compile(r"(^lab|lab\d*$|lab\d|assign|^task\d|hello-world|demo$|^softwareconstruction|^softconstruct)", re.I)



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


def collect() -> dict:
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
    return dict(data=data, stats=stats)


def render_style(name: str, stats: dict, out: Path) -> None:
    S = render.STYLES[name]
    (out / "cards").mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        t = S[mode]
        (out / f"hero-{mode}.svg").write_text(S["hero"](t, S), encoding="utf-8")
        (out / f"terminal-{mode}.svg").write_text(render.terminal(S, t, stats), encoding="utf-8")
        for p in FEATURED:
            (out / "cards" / f"{p['slug']}-{mode}.svg").write_text(render.card(S, t, p), encoding="utf-8")
        if name == "brutal":  # explainers and section headers are drawn in this style
            (out / "explain").mkdir(exist_ok=True)
            (out / "sections").mkdir(exist_ok=True)
            for p in FEATURED:
                (out / "explain" / f"{p['slug']}-{mode}.svg").write_text(explainers.EXPLAINERS[p["slug"]](t, p), encoding="utf-8")
            for key, (title, sub) in explainers.SECTIONS.items():
                (out / "sections" / f"{key}-{mode}.svg").write_text(explainers.section(t, title, sub), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gallery", type=Path, help="render every style into this folder instead")
    args = ap.parse_args()
    got = collect()
    if args.gallery:
        for name in render.STYLES:
            render_style(name, got["stats"], args.gallery / name)
        print("rendered", ", ".join(render.STYLES))
        return
    render_style(STYLE, got["stats"], ASSETS)
    if README.exists():
        text = README.read_text(encoding="utf-8")
        README.write_text(replace_block(text, "recent", recent_section(got["data"]["repos"])), encoding="utf-8")
    print(json.dumps({k: v for k, v in got["stats"].items() if k not in ("created", "langs")}, default=str))


if __name__ == "__main__":
    main()
