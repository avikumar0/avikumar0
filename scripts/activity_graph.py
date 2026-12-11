"""Draw the last 60 days of GitHub contributions as light and dark SVG line charts.
Usage: GITHUB_TOKEN=... python activity_graph.py <username> <out_dir>"""
import json, os, sys, urllib.request
from datetime import date

DAYS = 60
W, H, PAD_L, PAD_R, PAD_T, PAD_B = 900, 260, 40, 20, 40, 34
THEMES = {
    "light": dict(bg="#ffffff", text="#57606a", grid="#d0d7de", line="#1f883d", title="#24292f"),
    "dark": dict(bg="#0d1117", text="#8b949e", grid="#30363d", line="#3fb950", title="#e6edf3"),
}

def fetch(user, token):
    q = 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    weeks = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]][-DAYS:]

def svg(days, t):
    counts = [c for _, c in days]
    top = max(max(counts), 1)
    cw, ch = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    x = lambda i: PAD_L + i * cw / (len(days) - 1)
    y = lambda c: PAD_T + ch - c * ch / top
    pts = " ".join(f"{x(i):.1f},{y(c):.1f}" for i, c in enumerate(counts))
    area = f"{PAD_L},{PAD_T + ch} {pts} {x(len(days) - 1):.1f},{PAD_T + ch}"
    grid = "".join(
        f'<line x1="{PAD_L}" x2="{W - PAD_R}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{t["grid"]}" stroke-dasharray="3 3"/>'
        f'<text x="{PAD_L - 8}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>'
        for v in sorted({0, top // 2, top}))
    labels = "".join(
        f'<text x="{x(i):.1f}" y="{H - 12}" text-anchor="{'end' if i == len(days) - 1 else 'middle'}">{date.fromisoformat(d).strftime("%d %b")}</text>'
        for i, (d, _) in enumerate(days) if i % 10 == 0 or i == len(days) - 1)
    dots = "".join(f'<circle cx="{x(i):.1f}" cy="{y(c):.1f}" r="2.5" fill="{t["line"]}"/>' for i, c in enumerate(counts))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="11" fill="{t["text"]}">'
            f'<title>Contributions in the last {DAYS} days: {sum(counts)}</title>'
            f'<rect width="100%" height="100%" rx="6" fill="{t["bg"]}"/>'
            f'<text x="{PAD_L}" y="24" font-size="14" font-weight="600" fill="{t["title"]}">'
            f'Contributions in the last {DAYS} days · {sum(counts)}</text>'
            f'{grid}<polygon points="{area}" fill="{t["line"]}" fill-opacity="0.15"/>'
            f'<polyline points="{pts}" fill="none" stroke="{t["line"]}" stroke-width="2" stroke-linejoin="round"/>'
            f'{dots}{labels}</svg>')

if __name__ == "__main__":
    user, out = sys.argv[1], sys.argv[2]
    days = fetch(user, os.environ["GITHUB_TOKEN"])
    assert len(days) == DAYS, f"expected {DAYS} days, got {len(days)}"
    os.makedirs(out, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(out, f"activity-graph-{name}.svg"), "w", encoding="utf-8") as f:
            f.write(svg(days, theme))
    print(f"{sum(c for _, c in days)} contributions over {DAYS} days")
