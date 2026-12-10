"""Refresh the profile charts with public GitHub data. Run with Python 3.10+."""
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
from html.parser import HTMLParser
from math import cos, pi, sin
from pathlib import Path
from urllib.request import Request, urlopen

OWNER = "Nasif17"
ART = Path(__file__).resolve().parents[1] / "profile-art"
PROJECTS = {
    "UPMS": "University payroll",
    "RESEARCH-Real-State": "Housing prices",
    "AgriFish-Digital-Fisheries-Agriculture-Platform-main": "AgriFish",
}
MINT, VIOLET, AMBER = "#a7f9ce", "#c5b0ff", "#ffc58a"
MUTED, DIM, PAPER = "#aabdc6", "#374852", "#f1f3e9"
COLORS = {
    "Python": "#8bc9ff", "Jupyter Notebook": "#ffc58a", "C++": "#e7a5ca",
    "JavaScript": "#efd97e", "TypeScript": "#93b7ff", "HTML": "#ffab91",
    "CSS": VIOLET, "PHP": "#aebcff", "Blade": "#ffb89c", "Other": "#81949e",
}


def get(url):
    request = Request(url, headers={"User-Agent": "Nasif17-profile-charts", "Accept-Language": "en-US"})
    with urlopen(request, timeout=30) as response:
        return response.read()


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.tip = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs:
            self.cells[attrs["id"]] = datetime.fromisoformat(attrs["data-date"]).date()
        if tag == "tool-tip":
            self.tip = attrs.get("for")

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tip = None

    def handle_data(self, data):
        match = re.match(r"(No|[\d,]+) contributions? on ", data.strip(), re.I)
        if self.tip and match:
            n = match[1].replace(",", "")
            self.counts[self.tip] = 0 if n.lower() == "no" else int(n)


def calendar_data():
    calendar = Calendar()
    calendar.feed(get(f"https://github.com/users/{OWNER}/contributions").decode())
    daily = {day: calendar.counts[key] for key, day in calendar.cells.items()}
    today = datetime.now(timezone.utc).date()
    end = min(today, max(daily))
    # Eleven earlier months plus the current, possibly incomplete month.
    month_index = end.year * 12 + end.month - 1 - 11
    start = end.replace(year=month_index // 12, month=month_index % 12 + 1, day=1)
    monthly = Counter()
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        monthly[day.replace(day=1)] += daily[day]
    return end, monthly


def project_languages():
    languages = {}
    page = 1
    while True:
        repos = json.loads(get(f"https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&page={page}"))
        for repo in repos:
            if repo["fork"] or repo["name"].lower() == OWNER.lower():
                continue
            sizes = json.loads(get(repo["languages_url"]))
            languages[repo["name"]] = {name: size for name, size in sizes.items() if size > 0}
        if len(repos) < 100:
            return languages
        page += 1


def label(x, y, value, size=14, color=MUTED, anchor="start", weight=400, mono=False):
    font = "Consolas,monospace" if mono else "Arial,Helvetica,sans-serif"
    return (f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" text-anchor="{anchor}" '
            f'font-family="{font}" font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>')


def card(width, height, title, description, body):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
        f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="14" fill="#101a24" stroke="{DIM}"/>',
        label(24, 42, title, 27, PAPER, weight=700), *body, "</svg>", "",
    ])


def orbit(end, months):
    title = "Contribution orbit"
    total, peak = sum(months.values()), max(months.values())
    through = end.strftime("%d %b %Y").lstrip("0")
    body = [label(24, 68, f"Monthly contributions through {through}", 15),
            """<style>
  @keyframes orbit { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: no-preference) {
    .cursor { animation: orbit 18s linear infinite; }
  }
</style>"""]
    cx, cy = 220, 218
    for r in (54, 75, 96):
        body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{DIM}" stroke-dasharray="2 5"/>')
    body.append(f'<g transform="translate({cx} {cy})"><g class="cursor">'
                f'<path d="M-12 -43.4 A45 45 0 0 1 0 -45" fill="none" stroke="{VIOLET}"/>'
                f'<circle cy="-45" r="2.7" fill="{VIOLET}"/></g></g>')
    for index, (month, count) in enumerate(sorted(months.items())):
        angle = index * pi / 6 - pi / 2

        def point(radius):
            return cx + radius * cos(angle), cy + radius * sin(angle)

        x, y = point(54)
        outer_x, outer_y = point(96)
        body.append(f'<path d="M{x:.2f} {y:.2f}L{outer_x:.2f} {outer_y:.2f}" stroke="{DIM}" stroke-width="9" stroke-linecap="round"/>')
        if count:
            tip_x, tip_y = point(54 + 42 * count / peak)
            body.append(f'<path d="M{x:.2f} {y:.2f}L{tip_x:.2f} {tip_y:.2f}" stroke="{MINT}" stroke-width="9" stroke-linecap="round"/>')
        lx, ly = point(121)
        body.extend([label(lx, ly - 1, month.strftime("%b").upper(), 13, MUTED, "middle", mono=True),
                     label(lx, ly + 15, count, 16, PAPER, "middle", 700)])
    body.extend([label(cx, cy + 3, total, 32, MINT, "middle", 700),
                 label(cx, cy + 21, "TOTAL", 11, MUTED, "middle", mono=True)])
    first = min(months)
    body.append(label(24, 369, f"{first:%b %Y} – {end:%b %Y}  ·  GitHub profile calendar", 13))
    breakdown = ", ".join(f"{d:%b %Y} {n}" for d, n in sorted(months.items()))
    return card(440, 390, title, f"{total} contributions through {through}. {breakdown}.", body)


def footprint(end, languages):
    counts = Counter(lang for sizes in languages.values() for lang in sizes)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:6]
    title = "Language footprint"
    body = [label(24, 68, "Number of projects containing each language", 15)]
    max_count = max((n for _, n in ranked), default=1)
    step = min(15, 185 / max_count)
    for index, (name, count) in enumerate(ranked):
        y = 113 + 39 * index
        color = COLORS.get(name, MINT)
        body.append(label(24, y + 5, name, 16, PAPER))
        for i in range(max_count):
            dot = color if i < count else DIM
            body.append(f'<circle cx="{191+i*step:.2f}" cy="{y}" r="{min(step*.34, 4.7):.2f}" fill="{dot}"/>')
        body.append(label(414, y + 5, count, 17, color, "end", 700, mono=True))
    if not ranked:
        body.append(label(24, 113, "No languages reported by GitHub."))
    body.extend([label(24, 345, f"{len(languages)} public, non-fork projects · profile repo excluded", 14),
                 label(24, 369, f"GitHub Linguist  ·  {end:%d %b %Y}", 13)])
    detail = ", ".join(f"{name} in {n}" for name, n in ranked)
    return card(440, 390, title, f"Six most common languages across {len(languages)} projects. {detail}.", body)


def percent(n, total):
    value = 100 * n / total
    return "<0.1%" if value < .1 else f"{value:.1f}%"


def stacks(end, languages):
    title = "Inside the projects"
    body = [label(24, 68, "Language share by classified source bytes", 15)]
    details = []
    for index, (repo, name) in enumerate(PROJECTS.items()):
        sizes = sorted(languages[repo].items(), key=lambda item: (-item[1], item[0]))
        total = sum(n for _, n in sizes)
        y = 105 + index * 105
        body.append(label(24, y, name, 20, PAPER, weight=700))
        if not total:
            body.append(label(24, y + 27, "No classified source bytes."))
            details.append(f"{name}: no classified bytes.")
            continue
        groups = sizes[:3]
        if len(sizes) > 3:
            groups.append(("Other", sum(n for _, n in sizes[3:])))
        x = 24
        for i, (lang, n) in enumerate(groups):
            width = 392 * n / total
            color = COLORS.get(lang, MINT)
            body.append(f'<rect x="{x:.3f}" y="{y+11}" width="{width:.3f}" height="12" fill="{color}"/>')
            x += width
            # Two columns keep the labels legible when the README scales down.
            lx, ly = 24 + (i % 2) * 202, y + 44 + (i // 2) * 19
            body.append(f'<circle cx="{lx+4}" cy="{ly-4}" r="4" fill="{color}"/>')
            body.append(label(lx + 14, ly, f"{lang}  {percent(n, total)}", 15, PAPER))
        details.append(name + ": " + ", ".join(f"{lang} {percent(n, total)}" for lang, n in groups) + ".")
    body.append(label(24, 406, f"GitHub Linguist  ·  {end:%d %b %Y}", 13))
    return card(440, 424, title, " ".join(details), body)


if __name__ == "__main__":
    end, months = calendar_data()
    languages = project_languages()
    retrieved = datetime.now(timezone.utc).date()
    charts = {
        "contribution-orbit.svg": orbit(end, months),
        "language-footprint.svg": footprint(retrieved, languages),
        "project-languages.svg": stacks(retrieved, languages),
    }
    for filename, svg in charts.items():
        (ART / filename).write_bytes(svg.encode("utf-8"))
    print(f"Rendered {len(charts)} charts from {len(languages)} projects and {sum(months.values())} contributions.")
