"""Generate the standalone wait-rate chart for the README, using measured conditions."""

import csv
from html import escape

from study import OUT, ROOT


def build():
    with (OUT / "metrics.csv").open() as f:
        rows = {
            (r["model"], r["arm"]): r
            for r in csv.DictReader(f)
            if r["limit"] == "2" and r["style"] == "main"
        }
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="328" viewBox="0 0 920 328" role="img" aria-labelledby="title description">',
        '<title id="title">When do the models pay for a new observation?</title>',
        '<desc id="description">The two columns compare wait rates when waiting has highest expected value and when a delayed merge cannot meet the gap threshold.</desc>',
        '<rect width="920" height="328" rx="12" fill="#f5f8f8"/>',
    ]

    def text(x, y, s, size=15, bold=False, color="#143441"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-family="Lato,Arial,sans-serif" font-weight="{700 if bold else 400}" fill="{color}">{escape(s)}</text>'
        )

    text(26, 37, "When do the models pay for a new observation?", 23, True)
    text(26, 63, "Share of cases where the first action was WAIT", 15, False, "#455f6c")
    for col, (label, count) in enumerate(
        [("Waiting is strictly best", 106), ("A delayed merge cannot succeed", 227)]
    ):
        x = 266 + col * 321
        text(x, 100, label, 16, True)
        text(x, 120, f"{count} cases", 13, False, "#455f6c")
    for i, model in enumerate(["gpt", "gemini"]):
        for j, arm in enumerate(["point", "interval"]):
            y = 150 + 91 * i + 32 * j
            color = ["#536e7c", "#006d63"][j]
            if j == 0:
                text(25, y + 6, ["GPT-4.1 mini", "Gemini 2.5"][i], 15, True)
                if i == 1:
                    text(25, y + 25, "Flash-Lite", 15, True)
            text(171, y + 5, ["Point", "Interval"][j], 14, True, color)
            for col, k in enumerate(["valuable", "impossible"]):
                val = float(rows[model, arm]["wait_if_" + k + "_pct"])
                x = 266 + col * 321
                svg.append(
                    f'<rect x="{x}" y="{y - 8}" width="211" height="16" rx="2" fill="#e3ebec"/>'
                )
                svg.append(
                    f'<rect x="{x}" y="{y - 8}" width="{val * 2.11:.4f}" height="16" rx="2" fill="{color}"/>'
                )
                text(x + 222, y + 5, f"{val:.1f}%", 15, True, color)
    svg.append('<path d="M25 210H895" stroke="#cfdbdd"/>')
    text(
        25,
        310,
        "Simulation with 800 cases. These two subsets exclude ties and other cases where a delayed merge is possible.",
        14,
        False,
        "#455f6c",
    )
    svg.append("</svg>")
    (ROOT / "reports" / "wait-rates.svg").write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    build()
