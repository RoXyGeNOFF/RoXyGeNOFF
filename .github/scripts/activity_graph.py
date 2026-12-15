"""Рисует SVG-график вкладов за последние 31 день (замена github-readme-activity-graph).

Запуск: GITHUB_TOKEN=... GRAPH_USER=... python activity_graph.py assets/activity-graph.svg
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

DAYS = 31
W, H = 1000, 300
PAD_L, PAD_R, PAD_T, PAD_B = 50, 20, 50, 45
BG, LINE, POINT, TEXT, GRID = "#0D1117", "#3FB950", "#C9D1D9", "#8B949E", "#21262D"

QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login, token):
    to = datetime.now(timezone.utc)
    frm = to - timedelta(days=DAYS - 1)
    body = json.dumps({"query": QUERY, "variables": {
        "login": login, "from": frm.strftime("%Y-%m-%dT00:00:00Z"), "to": to.strftime("%Y-%m-%dT23:59:59Z")}})
    req = urllib.request.Request("https://api.github.com/graphql", body.encode(),
                                 {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in data:
        sys.exit(f"GitHub API: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    return days[-DAYS:]


def render(days):
    vals = [d["contributionCount"] for d in days]
    top = max(max(vals), 4)
    top = top + (-top) % 4  # ровная шкала из 4 делений
    pw, ph = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    x = lambda i: PAD_L + pw * i / (len(vals) - 1)
    y = lambda v: PAD_T + ph * (1 - v / top)
    pts = [(x(i), y(v)) for i, v in enumerate(vals)]
    line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    area = f"{PAD_L},{PAD_T + ph} {line} {PAD_L + pw},{PAD_T + ph}"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
           f'<rect width="{W}" height="{H}" rx="6" fill="{BG}"/>',
           f'<text x="{W / 2}" y="30" fill="{LINE}" font-size="18" text-anchor="middle">Contribution Graph</text>']
    for k in range(5):
        v = top * k / 4
        out.append(f'<line x1="{PAD_L}" x2="{PAD_L + pw}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{GRID}"/>')
        out.append(f'<text x="{PAD_L - 10}" y="{y(v) + 4:.1f}" fill="{TEXT}" font-size="11" text-anchor="end">{v:g}</text>')
    for i, d in enumerate(days):
        if i % 3 == 0 or i == len(days) - 1:
            out.append(f'<text x="{x(i):.1f}" y="{H - 20}" fill="{TEXT}" font-size="11" text-anchor="middle">{int(d["date"][8:])}</text>')
    out.append(f'<text x="{W / 2}" y="{H - 4}" fill="{TEXT}" font-size="11" text-anchor="middle">'
               f'{days[0]["date"]} — {days[-1]["date"]} · {sum(vals)} contributions</text>')
    out.append(f'<polygon points="{area}" fill="{LINE}" fill-opacity="0.18"/>')
    out.append(f'<polyline points="{line}" fill="none" stroke="{LINE}" stroke-width="2.5" stroke-linejoin="round"/>')
    for (px, py), d in zip(pts, days):
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="{POINT}"><title>{d["date"]}: {d["contributionCount"]}</title></circle>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "assets/activity-graph.svg"
    days = fetch(os.environ["GRAPH_USER"], os.environ["GITHUB_TOKEN"])
    with open(path, "w") as f:
        f.write(render(days))
    print(f"{path}: {len(days)} дней, {sum(d['contributionCount'] for d in days)} вкладов")
