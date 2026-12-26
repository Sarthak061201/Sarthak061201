"""Render the public calendar as one self-contained GitHub profile SVG."""
from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
import re

USER = "Sarthak061201"
OUTPUT = Path(__file__).resolve().parents[2] / "assets/activity.svg"
DAY = timedelta(days=1)


def calendar(html):
    # Only read publicly visible counts. Fail closed on an unexpected layout.
    cells = re.findall(r'<td\b([^>]*\bdata-date="[^"]+"[^>]*)>', html)
    labels = dict(re.findall(
        r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>\s*(No|[0-9,]+) contributions?\b', html))
    counts = {}
    for cell in cells:
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', cell))
        n = labels[attrs["id"]]
        counts[date.fromisoformat(attrs["data-date"])] = 0 if n == "No" else int(n.replace(",", ""))
    if len(counts) < 365 or max(counts) - min(counts) != (len(counts) - 1) * DAY:
        raise ValueError("Incomplete public GitHub calendar. Keeping previous SVG.")
    return sorted(counts.items())[-365:]


def streaks(numbers):
    best = run = 0
    for n in numbers:
        run = run + 1 if n else 0
        best = max(best, run)
    return run, best


def render(days):
    values = [n for _, n in days]
    current, best = streaks(values)
    weekly = [sum(values[i:i+7]) for i in range(len(days)-91, len(days), 7)]
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="568" viewBox="0 0 1000 568">
<title>GitHub contribution history for Sarthak Ramraje</title>
<defs>
 <linearGradient id="bg" x2="1" y2=".6"><stop stop-color="#070f20"/><stop offset="1" stop-color="#0c1942"/></linearGradient>
 <linearGradient id="bar" x2="0" y2="1"><stop stop-color="#78ecff"/><stop offset="1" stop-color="#5170fa"/></linearGradient>
</defs>
<rect width="1000" height="568" rx="22" fill="url(#bg)"/>
<g font-family="Arial,sans-serif" fill="#edf6ff">''']
    add = svg.append

    def text(x, y, label, size=18, color="#adcaea", anchor="start", weight=400):
        add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{label}</text>')

    end = days[-1][0]
    text(46, 41, "LAST 365 DAYS", 16, "#80eaff", weight=700)
    text(954, 41, end.strftime("Through %d %b %Y"), 17, anchor="end")
    for i, (n, label) in enumerate([(sum(values), "Contributions"), (sum(bool(n) for n in values), "Active days"),
                                     (current, "Current streak"), (best, "Best streak")]):
        x = 46 + i * 237
        if i:
            add(f'<path d="M{x-34} 64v65" stroke="#294162"/>')
        text(x, 98, f"{n:,}" + (" day" + ("s" if n != 1 else "") if i >= 2 else ""), 36, "#f1f7ff", weight=700)
        text(x, 128, label, 19)
    add('<path d="M46 158H954" stroke="#294162"/>')
    text(46, 194, "Weekly contributions", 21, "#e1eeff", weight=700)
    text(954, 194, "Last 13 weeks", 17, anchor="end")
    for i, total in enumerate(weekly):
        x = 80 + i*70
        h = round(76 * total / max(1, max(weekly)))
        fill = 'url(#bar)' if total else '#233a61'
        add(f'<rect x="{x-22}" y="{316-max(3,h)}" width="44" height="{max(3,h)}" rx="4" fill="{fill}"/>')
        text(x, 305-h, total, 17, "#b0daff", "middle")
    text(46, 341, days[-91][0].strftime("%d %b"), 16)
    text(954, 341, end.strftime("%d %b"), 16, anchor="end")
    text(46, 392, "Daily contributions", 21, "#e1eeff", weight=700)
    palette = ["#1b2e50", "#375bd4", "#498fff", "#53cdfe", "#86fff6"]
    text(777, 392, "Less", 16)
    text(954, 392, "More", 16, anchor="end")
    for k, colour in enumerate(palette):
        add(f'<rect x="{823+k*17}" y="380" width="13" height="13" rx="3" fill="{colour}"/>')

    # Match the Sunday-first GitHub grid. Its first and last weeks may be partial.
    offset = (days[0][0].weekday()+1) % 7
    record, when = max((n, d) for d, n in days)
    label = f"Daily high: {record:,} contribution{'s' if record != 1 else ''}"
    if record:
        label += when.strftime(" · %d %b %Y")
    text(500, 392, label, 18, "#ffdb81", "middle", 700)
    peak = max(1, max(values))
    for i, (d, count) in enumerate(days):
        col, row = divmod(i+offset, 7)
        level = 0 if not count else 1+(4*count-1)//peak
        x, y = 51+17*col, 416+18*row
        add(f'<rect class="day" x="{x}" y="{y}" width="13" height="14" rx="3" fill="{palette[level]}"><title>{d.isoformat()} · {count} contribution{"s" if count != 1 else ""}</title></rect>')

    # Visit each active tile once, travelling one grid step at a time.
    route = [(-1, 3)]
    row = 3
    for col in range(53):
        rows = [r for r in range(7) if 0 <= 7*col+r-offset < len(values)
                and values[7*col+r-offset]]
        if not rows:
            rows = [(2, 2, 3, 4, 4, 3)[col % 6]]
        if abs(row-rows[-1]) < abs(row-rows[0]):
            rows.reverse()
        route.append((col, row))
        for target in rows:
            while row != target:
                row += 1 if target > row else -1
                route.append((col, row))
    meals = sorted(route.index(divmod(i+offset, 7)) for i,n in enumerate(values) if n)
    route.extend((col, row) for col in range(53, 69 + len(meals)))
    steps = len(route)-1
    tick = max(.075, 15/steps)
    duration = tick*steps
    frames = []
    for i, (col, row) in enumerate(route):
        x, y = 51+17*col, 416+18*row
        frames.append(f'{100*i/steps:.4f}%{{transform:translate({x}px,{y}px)}}')
    add('<style>@keyframes glide{' + ''.join(frames) + '}'
        '@media(prefers-reduced-motion:reduce){.snake,.eaten{display:none}}</style>')
    for i, n in enumerate(values):
        if n:
            col, row = divmod(i+offset, 7)
            hit = 100*route.index((col, row))/steps
            add(f'<style>@keyframes tile{i}{{0%,{hit:.4f}%{{opacity:0}}{hit+.05:.4f}%,96%{{opacity:1}}100%{{opacity:0}}}}</style>')
            add(f'<rect class="eaten" x="{51+17*col}" y="{416+18*row}" width="13" height="14" rx="3" fill="{palette[0]}" opacity="0" style="animation:tile{i} {duration}s linear {-10*tick:.5f}s infinite"/>')
    add('<clipPath id="grid"><rect x="49" y="414" width="901" height="126"/></clipPath><g class="snake" clip-path="url(#grid)">')
    colours = ['#ffdb81','#a4fffa','#6deaff','#49c9ff','#51a4ff','#798aff','#9181ed','#7866d1']
    # Reveal one new segment at the tail on each tile hit.
    start = 4
    for j in reversed(range(start + len(meals))):
        grow = ''
        if j >= start:
            at = 100 * meals[j-start] / steps
            add(f'<style>@keyframes grow{j}{{0%,{at-.01:.5f}%{{opacity:0}}{at:.5f}%,100%{{opacity:1}}}}</style>')
            grow = f',grow{j} {duration}s linear {-10*tick:.5f}s infinite'
        colour = colours[j] if j < len(colours) else colours[4+j%4]
        add(f'<g style="animation:glide {duration}s linear {(j-10-steps)*tick:.5f}s infinite{grow}">')
        add(f'<rect x="-1" y="-1" width="15" height="16" rx="5" fill="{colour}"/>')
        if j == 0:
            add('<path d="M9 2v3m0 3v3" stroke="#0c1942" stroke-width="2.5" stroke-linecap="round"/>')
        add('</g>')
    add('</g>')
    add('</g></svg>')
    return '\n'.join(svg)


if __name__ == "__main__":
    request = Request(f"https://github.com/users/{USER}/contributions",
                      headers={"Accept-Language":"en-US", "User-Agent":"GitHub-profile-calendar/1.0"})
    with urlopen(request, timeout=30) as response:
        data = calendar(response.read().decode())
    OUTPUT.write_text(render(data), encoding="utf-8")
