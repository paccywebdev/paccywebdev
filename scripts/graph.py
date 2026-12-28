"""Draws the contribution graph with a snake that eats it, in light and dark.

GitHub runs this once a day (.github/workflows/graph.yml). Only the Python standard library is needed.
"""
import json
import os
import urllib.request

COLOURS = {
    "dark": {"card": "#15180f", "line": "#2c3122", "levels": ["#22271a", "#4a5236", "#7e845f", "#b1b493", "#e6e8d2"], "snake": "#ff8a5c"},
    "light": {"card": "#f7f7f0", "line": "#dfe0d0", "levels": ["#e9eadd", "#c9ccac", "#9fa37c", "#737950", "#434925"], "snake": "#e0622f"},
}
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
STEP, CELL, LEFT, TOP, SECONDS, LENGTH = 15, 12, 23, 24, 40, 5


def fetch(user, token):
    query = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{weekday contributionLevel}}}}}}"
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": user},
    )
    with urllib.request.urlopen(request, timeout=30) as answer:
        data = json.load(answer)
    return read(data)


def read(data):
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {(x, day["weekday"]): LEVELS[day["contributionLevel"]] for x, week in enumerate(weeks) for day in week["contributionDays"]}


def draw(cells, theme):
    c = COLOURS[theme]
    columns = max(x for x, _ in cells) + 1
    width, height = LEFT * 2 + columns * STEP - (STEP - CELL), TOP * 2 + 7 * STEP - (STEP - CELL)
    # the snake goes down one column and up the next
    path = [(x, y if x % 2 == 0 else 6 - y) for x in range(columns) for y in range(7)]
    total = len(path) + LENGTH + 8
    rest = "".join(
        f'<rect x="{LEFT + x * STEP}" y="{TOP + y * STEP}" width="{CELL}" height="{CELL}" rx="2.5"/>' for x, y in cells
    )
    out = [f'<g fill="{c["levels"][0]}">{rest}</g>']
    for i, (x, y) in enumerate(path):
        level = cells.get((x, y), 0)
        if level:
            t = max(i / total, 0.0005)
            out.append(
                f'<rect x="{LEFT + x * STEP}" y="{TOP + y * STEP}" width="{CELL}" height="{CELL}" rx="2.5" fill="{c["levels"][level]}">'
                f'<animate attributeName="opacity" dur="{SECONDS}s" repeatCount="indefinite" values="1;1;0;0;1" '
                f'keyTimes="0;{t:.4f};{min(t + 0.004, 0.975):.4f};.98;1"/></rect>'
            )
    line = "M" + "L".join(f"{LEFT + x * STEP + CELL / 2:g} {TOP + y * STEP + CELL / 2:g}" for x, y in path)
    distance = (len(path) - 1) * STEP
    body = LENGTH * STEP
    out.append(
        f'<path d="{line}" fill="none" stroke="{c["snake"]}" stroke-width="{CELL - 1}" stroke-linejoin="round" '
        f'stroke-dasharray="{body} {distance + body * 2}" stroke-dashoffset="{body}">'
        f'<animate attributeName="stroke-dashoffset" dur="{SECONDS}s" repeatCount="indefinite" '
        f'values="{body};{-distance};{-distance}" keyTimes="0;{(len(path) + LENGTH) / total:.4f};1"/></path>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">'
        f"<title>Contributions in the last year</title>"
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="14" fill="{c["card"]}" stroke="{c["line"]}"/>'
        + "".join(out) + "</svg>\n"
    )


if __name__ == "__main__":
    calendar = fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
    for name in COLOURS:
        with open(os.path.join(folder, f"graph-{name}.svg"), "w", encoding="utf-8") as file:
            file.write(draw(calendar, name))
