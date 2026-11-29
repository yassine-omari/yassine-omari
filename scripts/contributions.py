"""Renders the last 12 months of GitHub contributions as an animated "playback" SVG.

Usage: python3 scripts/contributions.py <user> <out.svg>
Token: $GITHUB_TOKEN, or `gh auth token` when run locally. No third-party deps.
"""
import json
import math
import os
import subprocess
import sys
import urllib.request
from datetime import date

USER, OUT = sys.argv[1], sys.argv[2]

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
weeks{contributionDays{date contributionCount contributionLevel weekday}}}}}}"""


def fetch():
    token = os.environ.get("GITHUB_TOKEN") or subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


BG, BORDER, MUTED, DIM, EMPTY = "#09090b", "#27272a", "#a1a1aa", "#52525b", "#18181b"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
LEVEL = {"NONE": 0, "FIRST_QUARTILE": .4, "SECOND_QUARTILE": .6, "THIRD_QUARTILE": .8, "FOURTH_QUARTILE": 1}
CYAN, VIOLET = (34, 211, 238), (167, 139, 250)
W, H, STEP, CELL = 840, 280, 14, 11
LOOP, SWEEP = 10.0, 6.0  # seconds: full loop, playhead travel


def hue(t):
    r, g, b = (round(a + (b - a) * t) for a, b in zip(CYAN, VIOLET))
    return f"#{r:02x}{g:02x}{b:02x}"


def render(weeks):
    n = len(weeks)
    x0 = (W - (n * STEP - 3)) / 2
    gy, wy, amp = 58, 206, 34  # grid top, wave center, wave half-height
    xs, xe = x0 - 8, x0 + n * STEP + 5  # playhead start / end
    totals = [sum(d["contributionCount"] for d in wk["contributionDays"]) for wk in weeks]
    peak = max(totals) or 1

    cells, bars = [], []
    for i, wk in enumerate(weeks):
        cx = x0 + i * STEP + CELL / 2
        delay = SWEEP * (cx - xs) / (xe - xs)
        color = hue(i / max(n - 1, 1))
        for d in wk["contributionDays"]:
            x, y = x0 + i * STEP, gy + d["weekday"] * STEP  # weekday: 0 = Sunday
            lvl = LEVEL.get(d["contributionLevel"], 0)
            cells.append(f'<rect x="{x:.1f}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{EMPTY}"/>')
            if lvl:
                cells.append(
                    f'<rect class="c" x="{x:.1f}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{color}" '
                    f'fill-opacity="{lvl}" style="animation-delay:{delay:.2f}s"/>'
                )
        t = totals[i]
        h = 3 if t == 0 else 6 + (2 * amp - 6) * math.sqrt(t / peak)
        osc = 0.45 + ((i * 37) % 9) / 20
        bars.append(
            f'<g class="b" style="transform-origin:{cx:.1f}px {wy}px;animation-delay:{delay:.2f}s">'
            f'<rect class="o" x="{cx - 2:.1f}" y="{wy - h / 2:.1f}" width="4" height="{h:.1f}" rx="2" '
            f'fill="{color if t else DIM}" style="transform-origin:{cx:.1f}px {wy}px;animation-duration:{osc:.2f}s"/></g>'
        )

    first_day = date.fromisoformat(weeks[0]["contributionDays"][0]["date"])
    last_day = date.fromisoformat(weeks[-1]["contributionDays"][-1]["date"])
    span = f"{first_day:%b %Y} — {last_day:%b %Y}".lower()
    end = 100 * SWEEP / LOOP

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub contributions over the last 12 months, animated">
<style>
  .mono {{ font-family: {MONO}; font-size: 12px; letter-spacing: .5px; }}
  .c {{ opacity: .1; transform: scale(.5); transform-box: fill-box; transform-origin: center; animation: lit {LOOP}s ease-out infinite; }}
  @keyframes lit {{ 0% {{ opacity: .1; transform: scale(.5); }} 2% {{ opacity: 1; transform: scale(1.45); }} 6% {{ transform: scale(1); }} 68% {{ opacity: 1; transform: scale(1); }} 80%,100% {{ opacity: .1; transform: scale(.5); }} }}
  .b {{ transform: scaleY(0); animation: rise {LOOP}s ease-out infinite; }}
  @keyframes rise {{ 0% {{ transform: scaleY(0); }} 3% {{ transform: scaleY(1.3); }} 7%,68% {{ transform: scaleY(1); }} 80%,100% {{ transform: scaleY(0); }} }}
  .o {{ animation: osc .6s ease-in-out infinite alternate; }}
  @keyframes osc {{ to {{ transform: scaleY(.45); }} }}
  .ph {{ opacity: 0; animation: sweep {LOOP}s linear infinite; }}
  @keyframes sweep {{ 0% {{ transform: translateX(0); opacity: 0; }} 2% {{ opacity: 1; }} {end:.0f}% {{ transform: translateX({xe - xs:.1f}px); opacity: 1; }} {end + 4:.0f}%,100% {{ transform: translateX({xe - xs:.1f}px); opacity: 0; }} }}
  .dot {{ animation: blink 1.6s ease-in-out infinite; }}
  @keyframes blink {{ 50% {{ opacity: .25; }} }}
  @media (prefers-reduced-motion: reduce) {{ .c, .b {{ opacity: 1; transform: none; animation: none; }} .o, .ph, .dot {{ animation: none; }} }}
</style>
<defs>
  <pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#18181b"/></pattern>
  <linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="#22d3ee" stop-opacity="0"/><stop offset="1" stop-color="#22d3ee" stop-opacity=".22"/></linearGradient>
</defs>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" fill="{BG}" stroke="{BORDER}"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="url(#grid)"/>
<text x="{x0:.1f}" y="38" class="mono" fill="{DIM}">contributions</text>
<text x="{W - x0:.1f}" y="38" class="mono" fill="{DIM}" text-anchor="end">{span}</text>
{''.join(cells)}
{''.join(bars)}
<g class="ph"><rect x="{xs - 60:.1f}" y="48" width="60" height="196" fill="url(#beam)"/><rect x="{xs - 1:.1f}" y="48" width="2" height="196" rx="1" fill="#e0f2fe"/></g>
<circle cx="{x0 + 4:.1f}" cy="258" r="3.5" fill="#22d3ee" class="dot"/>
<text x="{x0 + 14:.1f}" y="262" class="mono" fill="{DIM}">playing back the last 12 months</text>
</svg>
"""


os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
with open(OUT, "w") as f:
    f.write(render(fetch()))
print("wrote", OUT)
