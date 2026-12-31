"""Draw the drill as an SVG by hand, so the drill needs no plotting library."""

from __future__ import annotations

from collections import defaultdict

WIDTH, HEIGHT = 860, 400
LEFT, RIGHT, TOP, BOTTOM = 56, 24, 104, 44
SURFACE, INK, MUTED, GRID, BAND = "#ffffff", "#191919", "#666666", "#e6e6e6", "#f5f5f5"
SERIES = {"unprotected": ("#f47230", "Protections off"), "protected": ("#257de0", "Protections on")}
PHASE_LABELS = {"healthy": "Model healthy", "hanging": "Model hangs", "errors": "Model returns 503"}


def draw(series: dict[str, list[tuple[float, float]]], phases: list[tuple[str, int]], limit: float) -> str:
    total = sum(duration for _, duration in phases)
    top_value = limit * 1.1

    def x(seconds: float) -> float:
        return LEFT + (WIDTH - LEFT - RIGHT) * seconds / total

    def y(value: float) -> float:
        return HEIGHT - BOTTOM - (HEIGHT - TOP - BOTTOM) * min(value, top_value) / top_value

    def text(px: float, py: float, value: str, size: int = 12, color: str = MUTED, extra: str = "") -> str:
        return f'<text x="{px:.1f}" y="{py:.1f}" font-size="{size}" fill="{color}" {extra}>{value}</text>'

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        'font-family="system-ui, -apple-system, Segoe UI, sans-serif">',
        "<title>Time to answer an alert during a model outage, with protections on and off</title>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="8" fill="{SURFACE}"/>',
        text(LEFT, 30, "Time to answer an alert while the model is down", 16, INK, 'font-weight="600"'),
    ]

    # Legend
    legend_x = float(LEFT)
    for color, label in reversed(SERIES.values()):
        parts.append(
            f'<line x1="{legend_x}" x2="{legend_x + 18}" y1="50" y2="50" stroke="{color}" '
            'stroke-width="2" stroke-linecap="round"/>'
        )
        parts.append(text(legend_x + 24, 54, label, 12, INK))
        legend_x += 140
    parts.append(text(legend_x, 54, "Slowest answer in each second"))

    # Shade the outage and name each phase
    start = 0.0
    for behaviour, duration in phases:
        if behaviour != "healthy":
            band_width = x(start + duration) - x(start)
            parts.append(
                f'<rect x="{x(start) + 1:.1f}" y="{TOP}" width="{band_width - 2:.1f}" '
                f'height="{HEIGHT - TOP - BOTTOM}" fill="{BAND}"/>'
            )
        parts.append(
            text(x(start + duration / 2), TOP - 12, PHASE_LABELS[behaviour], 12, MUTED, 'text-anchor="middle"')
        )
        start += duration

    # Axes
    for value in range(0, int(limit) + 1, 2):
        parts.append(
            f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{y(value):.1f}" y2="{y(value):.1f}" stroke="{GRID}"/>'
        )
        parts.append(text(LEFT - 8, y(value) + 4, f"{value} s", 12, MUTED, 'text-anchor="end"'))
    for seconds in range(0, total + 1, 10):
        parts.append(text(x(seconds), HEIGHT - BOTTOM + 20, f"{seconds}", 12, MUTED, 'text-anchor="middle"'))
    parts.append(
        text((LEFT + WIDTH - RIGHT) / 2, HEIGHT - 8, "Seconds into the drill", 12, MUTED, 'text-anchor="middle"')
    )

    # The limit, named
    parts.append(
        f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{y(limit):.1f}" y2="{y(limit):.1f}" stroke="{MUTED}" '
        'stroke-width="1.5" stroke-dasharray="6 4"/>'
    )
    parts.append(text(WIDTH - RIGHT, y(limit) - 6, f"Caller gives up: {limit:.0f} s", 12, MUTED, 'text-anchor="end"'))

    # Data: the slowest answer in each one-second bucket
    for name, (color, _) in SERIES.items():
        buckets: dict[int, float] = defaultdict(float)
        for at, seconds in series[name]:
            buckets[int(at)] = max(buckets[int(at)], seconds)
        points = " ".join(f"{x(second + 0.5):.1f},{y(value):.1f}" for second, value in sorted(buckets.items()))
        parts.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )

    return "\n".join([*parts, "</svg>", ""])
