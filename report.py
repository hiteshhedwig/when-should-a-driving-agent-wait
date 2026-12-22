"""Build a short vector PDF with ReportLab and the Lato and DejaVu typefaces."""

import csv
import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from study import OUT, ROOT, clearance, track, values

FONTS = Path(os.environ.get("REPORT_FONTS", "/usr/share/fonts/truetype"))
for style, filename in [
    ("Body", "lato/Lato-Regular.ttf"),
    ("Bold", "lato/Lato-Bold.ttf"),
    ("Black", "lato/Lato-Heavy.ttf"),
    ("Serif", "dejavu/DejaVuSerif.ttf"),
]:
    pdfmetrics.registerFont(TTFont(style, str(FONTS / filename)))

W, H = A4
L = 43
R = W - L
WIDTH = R - L
INK = "#112F3D"
DIM = "#455F6C"
TEAL = "#006D63"
LIGHT = "#DDF1EC"
RUST = "#A14723"
LINE = "#CDDADC"
BG = "#F0F5F5"
WHITE = "#FFFFFF"


def read(name):
    with (OUT / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def n(value, dp=3, sign=False):
    return format(float(value), ("+" if sign else "") + "." + str(dp) + "f").replace("-", "−")


def rng(r):
    return "[" + n(r["lo"]) + ", " + n(r["hi"]) + "]"


def single(data, **kw):
    found = [r for r in data if all(r[k] == str(v) for k, v in kw.items())]
    if len(found) != 1:
        raise ValueError(kw)
    return found[0]


class Brief:
    def __init__(self, path):
        self.c = Canvas(str(path), pagesize=A4, invariant=1)
        self.c.setTitle("When should a driving agent wait?")
        self.c.setAuthor("Independent research project")
        self.c.setSubject("Controlled lane-change decisions under stale observations")

    def text(self, x, y, txt, size=10, style="Body", color=INK, align="left", width=None):
        txt = str(txt)
        length = pdfmetrics.stringWidth(txt, style, size)
        if width is not None and length > width + 0.1:
            raise ValueError(f"Overflow by {length - width:.2f} in {txt}")
        self.c.setFont(style, size)
        self.c.setFillColor(HexColor(color))
        if align == "right":
            x -= length
        if align == "center":
            x -= length / 2
        if x < 0 or x + length > W or y < 0 or y > H:
            raise ValueError("Page bounds " + txt)
        self.c.drawString(x, H - y, txt)

    def para(self, y, txt, x=L, w=WIDTH, size=10.8, lead=15, style="Body", color=INK, stop=None):
        for line in simpleSplit(txt, style, size, w):
            self.text(x, y, line, size, style, color, width=w)
            if stop and y > stop:
                raise ValueError(f"Paragraph ends after {stop} at {y} with " + line)
            y += lead
        return y

    def line(self, x, y, x2, y2, color=LINE, width=0.65):
        self.c.setLineWidth(width)
        self.c.setStrokeColor(HexColor(color))
        self.c.line(x, H - y, x2, H - y2)

    def box(self, x, y, w, h, color=BG, r=0):
        self.c.setFillColor(HexColor(color))
        self.c.roundRect(x, H - y - h, w, h, r, fill=1, stroke=0)

    def dot(self, x, y, r=3, color=TEAL):
        self.c.setFillColor(HexColor(color))
        self.c.circle(x, H - y, r, fill=1, stroke=0)

    def title(self, section, number, title):
        self.box(L, 32, 19, 3, TEAL)
        self.text(L + 26, 37, "STALE OBSERVATIONS     /     RESEARCH NOTE", 8.5, "Black", TEAL)
        self.text(R, 37, section.upper(), 8.5, "Bold", DIM, "right")
        self.line(L, 49, R, 49)
        self.text(L, 86, title, 24, "Serif", INK, width=WIDTH)
        self.line(L, H - 47, R, H - 47)
        self.text(
            L,
            H - 30,
            "Lane-change decisions under uncertainty     /     December 2026",
            8.5,
            "Bold",
            DIM,
        )
        self.text(R, H - 30, f"{number}   /   3", 8.5, "Black", TEAL, "right")

    def section(self, y, name):
        self.text(L, y, name, 14, "Black", INK, width=WIDTH)

    def table(self, y, heads, rows, widths, highlight=(), rh=22, size=10):
        if sum(widths) > WIDTH + 0.1:
            raise ValueError("Column widths too large")
        for index, row in enumerate([heads] + rows):
            if index == 0 or index in highlight:
                self.box(L, y, WIDTH, rh, BG if index == 0 else LIGHT)
            x = L
            for c, (cell, w) in enumerate(zip(row, widths)):
                style = "Bold" if c == 0 or index in highlight else "Body"
                self.text(
                    x + 6 if c == 0 else x + w - 6,
                    y + rh / 2 + 3.3,
                    cell,
                    size if index else size - 0.6,
                    style if index else "Black",
                    DIM if index == 0 else TEAL if index in highlight else INK,
                    "left" if c == 0 else "right",
                    w - 11,
                )
                x += w
            self.line(L, y + rh, R, y + rh)
            y += rh
        return y

    def link(self, x, y, label, url):
        self.text(x, y, label, 9, "Bold", TEAL, width=WIDTH)
        w = pdfmetrics.stringWidth(label, "Bold", 9)
        self.c.linkURL(url, (x, H - y - 2, x + w, H - y + 10), relative=0, thickness=0)
        self.line(x, y + 2, x + w, y + 2, TEAL, 0.35)


def recorded(b):
    r = [x for x in read("observed_summary") if x["prior"] == "2" and x["extra_margin_m"] == "0"]
    b.title("03    /    Recorded traffic", 3, "Do the ranges fit recorded traffic?")
    b.para(
        115,
        "In 308 recorded US-101 lane changes, wider ranges contained more observed gaps even as the mean forecast became less accurate. The simulator assumes that both vehicles coast for the final three seconds. Real traffic can violate that assumption.",
        stop=161,
    )
    b.section(186, "A longer delay increases both error and interval width")
    b.text(
        L,
        204,
        "Each row uses the same 308 crossings. The last observation moves back in time.",
        10,
        "Body",
        DIM,
    )
    x0, x1, x2 = L + 77, L + 229, L + 373
    for x, txt in [
        (L, "Track age"),
        (x0, "Mean absolute error"),
        (x1, "Range width"),
        (x2, "Observed gaps inside"),
    ]:
        b.text(x, 232, txt, 9.5, "Black", DIM)
    b.line(L, 241, R, 241)
    for j, row in enumerate(r):
        y = 262 + j * 31
        b.text(L, y, row["age_s"] + " s", 10.5, "Bold")
        for x, val, cap, label, col in [
            (x0, float(row["mae_m"]), 6, n(row["mae_m"], 2) + " m", RUST),
            (x1, float(row["width_m"]), 32, f"{float(row['width_m']):g} m", DIM),
            (x2, float(row["covered_pct"]), 100, n(row["covered_pct"], 1) + "%", TEAL),
        ]:
            b.box(x, y - 8, 78, 7, BG)
            if val > 0:
                b.box(x, y - 8, 78 * val / cap, 7, col)
            b.text(x + 85, y, label, 9.5, "Bold", col)
    b.line(L, 369, R, 369)
    b.para(
        386,
        "The bars in each column use separate scales starting at zero. With a fresh track the assumed range is a single point, so any measurement noise or change in speed can put an observed gap outside it.",
        size=9.4,
        lead=13,
        color=DIM,
        stop=417,
    )
    b.section(443, "Can previous errors improve these ranges?")
    b.para(
        464,
        "We fitted symmetric margins to target 90% containment on the 308 earlier crossings. In a later recording of 245 crossings, a separate margin for each age gave more consistent coverage than one pooled margin. All methods used the same point forecast.",
        stop=506,
    )
    calibration = read("calibration")
    body = []
    for age in ["0", "0.5", "1", "2"]:
        items = [
            single(calibration, age_s=age, method=m) for m in ["simulator", "pooled", "by_age"]
        ]
        body.append(
            [
                age + " s",
                *[n(x["contained_pct"], 1) + "%" for x in items],
                n(items[2]["width_m"], 1) + " m",
            ]
        )
    b.table(
        514,
        ["Age", "Simulator", "Pooled", "By age", "Width by age"],
        body,
        [67, 107, 102, 101, 132],
        rh=19,
        size=9.6,
    )
    b.para(
        626,
        "The table reports the percentage of recorded gaps inside each range on the later clip. The pooled width was 16.1 m. A larger width can hide forecast errors.",
        size=9.4,
        lead=12,
        color=DIM,
        stop=645,
    )
    b.para(
        658,
        "These are retrospective forecasts for the nearest rear vehicle at a recorded lane crossing. The models never saw this data. Timing, noisy speeds and interactions can affect errors. The data cannot reveal what would have happened if a driver had waited.",
        size=9.6,
        lead=12.5,
        stop=689,
    )
    b.text(L, 706, "SOURCES   /   CLICK TO OPEN", 8.5, "Black", DIM)
    b.link(
        L,
        725,
        "Zhou et al.   SafeDrive, preprint p. 5 (2024)",
        "https://arxiv.org/pdf/2412.13238#page=5",
    )
    b.link(
        L,
        741,
        "Ma et al.   Rethinking World Models for Safety-Critical Embodied Systems (2026)",
        "https://arxiv.org/abs/2609.03774",
    )
    b.link(
        L,
        757,
        "FHWA   NGSIM Vehicle Trajectories and Supporting Data (2016), accessed 22 December 2026",
        "https://doi.org/10.21949/1504477",
    )
    b.link(
        L,
        773,
        "Punzo et al.   Assessing NGSIM trajectory accuracy (2011)",
        "https://www.sciencedirect.com/science/article/pii/S0968090X10001701",
    )
    b.c.showPage()


def page_one(b):
    rows = read("metrics")
    contrasts = read("contrasts")

    def result(model, arm):
        return single(rows, model=model, arm=arm, limit=2, style="main")

    b.title("01    /    Main experiment", 1, "When should a driving agent wait?")
    b.para(
        114,
        "In a simulated lane change, adding the range of possible gaps to a point forecast helped GPT-4.1 mini use fewer unnecessary updates. Gemini 2.5 Flash-Lite did not show the same gain. Neither model showed a clear reduction in violations.",
        size=11.3,
        lead=15.4,
        stop=160,
    )
    b.section(181, "Same evidence, different presentation")
    b.para(
        202,
        "SafeDrive describes surrounding vehicles using positions and velocities. What if those observations are stale? We generated 200 new tracks and replayed each at ages of 0, 0.5, 1 and 2 seconds. Both models saw the age. Each chose whether to merge now, pay for an update or keep its lane.",
        stop=255,
    )
    b.para(
        266,
        "The point prompt gave mean gaps for starting now and after a one-second delay. The interval prompt added minimum and maximum gaps computed from the same inputs. We averaged each action’s score over all possible accelerations under the stated uniform distribution.",
        size=10.5,
        lead=14,
        stop=303,
    )
    b.section(331, "Change in expected points when the range was shown")
    b.text(
        L,
        349,
        "Interval minus point forecast. Bars show paired 95% bootstrap intervals over tracks.",
        9.7,
        "Body",
        DIM,
    )
    x = lambda a: L + 145 + (a + 0.1) / 0.26 * 210
    for val in (-0.1, -0.05, 0, 0.05, 0.10, 0.15):
        b.line(x(val), 369, x(val), 427, INK if val == 0 else LINE, 0.9 if val == 0 else 0.45)
        b.text(x(val), 441, "0" if val == 0 else n(val, 2, True), 8.6, "Bold", DIM, "center")
    for j, (model, label) in enumerate(
        [("gpt", "GPT-4.1 mini"), ("gemini", "Gemini 2.5 Flash-Lite")]
    ):
        t = single(contrasts, model=model, first="interval", limit=2, style="main")
        y = 383 + j * 31
        col = TEAL if float(t["delta"]) > 0 else RUST
        b.text(L, y + 3, label, 10, "Bold")
        l, u = x(float(t["lo"])), x(float(t["hi"]))
        b.line(l, y, u, y, col, 2.2)
        for z in [l, u]:
            b.line(z, y - 4, z, y + 4, col, 1.2)
        b.dot(x(float(t["delta"])), y, 4, col)
        b.text(R, y + 3, n(t["delta"], 3, True) + "   " + rng(t), 10, "Black", col, "right", 145)
    b.section(477, "A higher score can come with more violations")
    body = []
    for model, label in [("gpt", "GPT-4.1 mini"), ("gemini", "Gemini Flash-Lite")]:
        for arm in ("point", "interval"):
            r = result(model, arm)
            body.append(
                [
                    label + "  /  " + arm,
                    n(r["points"]),
                    n(r["success_pct"], 1),
                    n(r["violations_pct"], 2),
                    n(r["wait_pct"], 1),
                ]
            )
    for arm, label in [("robust", "Conservative rule"), ("expected", "Expected-value rule")]:
        r = result("rule", arm)
        body.append(
            [
                label,
                n(r["points"]),
                n(r["success_pct"], 1),
                n(r["violations_pct"], 2),
                n(r["wait_pct"], 1),
            ]
        )
    b.table(
        491,
        ["Prompt or rule", "Score", "Successes", "Violations", "Waits"],
        body,
        [180, 67, 88, 88, 86],
        (2, 4),
        rh=20.5,
    )
    b.para(
        652,
        "Counts are expected events per 100 decisions. A successful merge earns 1 point, a final gap under 8 m costs 5 points and an update costs 0.2. A wait can lead to a successful merge. The score is per decision. The 8 m cutoff is a simulation choice, not a collision measure.",
        size=9.5,
        lead=13,
        color=DIM,
        stop=686,
    )
    b.box(L, 704, WIDTH, 73, LIGHT, 5)
    b.para(
        723,
        "In the 227 cases where a delayed merge could never succeed, GPT-4.1 mini waited 120 times with means alone and 29 times with ranges. Across all cases its estimated violations rose by 0.58 per 100 decisions. The 95% interval for this increase ran from −0.04 to +1.24.",
        L + 13,
        WIDTH - 26,
        10.3,
        13.6,
        stop=767,
    )
    b.c.showPage()


def example(b, y):
    t = track(23, 2)
    b.box(L, y, WIDTH, 169, BG, 5)
    b.text(
        L + 13,
        y + 21,
        "TRACK 23    /    A 45.5 m gap, closing at 4.7 m/s, last seen 2 seconds ago",
        10,
        "Black",
        INK,
    )
    b.text(
        L + 13,
        y + 40,
        "Both forecasts have a mean of 22 m at completion. Only the uncertainty has changed.",
        9.7,
        "Body",
        DIM,
    )
    start = L + 82
    end = L + 306
    scale = lambda x: start + (x + 12) / 68 * (end - start)
    b.text(scale(8), y + 63, "8 m cutoff", 8.7, "Bold", RUST, "center")
    b.text(scale(22), y + 63, "Mean", 8.7, "Bold", DIM, "center")
    b.line(scale(8), y + 68, scale(8), y + 150, RUST, 1)
    for x, label in [(R - 140, "Merge"), (R - 83, "Wait"), (R - 15, "Best")]:
        b.text(x, y + 63, label, 9, "Black", INK, "right")
    for j, lim in enumerate([2, 4]):
        v = values(t, lim)
        yy = y + 86 + 43 * j
        b.text(L + 13, yy + 3, f"±{lim} m/s²", 10, "Bold")
        a, c = clearance(t, lim), clearance(t, -lim)
        b.line(scale(a), yy, scale(c), yy, TEAL, 5)
        b.dot(scale(22), yy, 4.5, INK)
        b.text(scale(a), yy + 16, n(a, 0) + " m", 8.7, "Bold", DIM, "center")
        b.text(scale(c), yy + 16, n(c, 0) + " m", 8.7, "Bold", DIM, "center")
        b.text(R - 140, yy + 3, n(v["MERGE"], 3), 10, "Body", INK, "right")
        b.text(R - 83, yy + 3, n(v["WAIT"], 3), 10, "Body", INK, "right")
        b.text(R - 15, yy + 3, max(v, key=v.get).capitalize(), 10, "Black", TEAL, "right")


def page_two(b):
    b.title("02    /    Stress test", 2, "Can the agent use a revised bound?")
    b.para(
        112,
        "The rear car accelerates at a constant rate drawn uniformly from a stated range, then coasts. The ego car holds its speed. A merge takes three seconds. If the agent waits one second, a perfect controller merges only when the final gap will reach 8 m.",
        stop=150,
    )
    b.para(
        163,
        "For probabilities p of success now and q after waiting, expected points are 6p − 5 for MERGE, q − 0.2 for WAIT and 0 for KEEP. Waiting is worthwhile only if q exceeds 20% and its score beats merging now.",
        size=10.4,
        lead=14,
        stop=192,
    )
    example(b, 207)
    b.section(407, "How often did the agents make the right switch?")
    b.para(
        429,
        "In this follow-up, we widened the acceleration bound from ±2 to ±4 m/s². First we rescored the original decisions. Then we updated the stated bound and, in the interval condition, the displayed ranges. The uniquely best action changed in 154 of the 800 cases.",
        size=10.5,
        lead=14,
        stop=468,
    )
    data = read("shift_summary")
    table = []
    for r in data:
        label = "GPT-4.1 mini" if r["model"] == "gpt" else "Gemini Flash-Lite"
        table.append(
            [
                label + "  /  " + r["arm"],
                r["before_correct"],
                r["after_correct"],
                r["both_correct"],
                r["fresh_changes"],
            ]
        )
    b.table(
        482,
        ["Model and prompt", "Before", "After", "Both correct", "Fresh changes"],
        table,
        [180, 70, 70, 92, 97],
        rh=21,
    )
    b.para(
        604,
        "Before and after count choices matching the new optimum among the 154 changed cases. Both correct requires the old optimum first and the new one after disclosure. The last column counts action changes in 200 fresh cases where the new bound has no effect.",
        size=9.5,
        lead=13,
        color=DIM,
        stop=643,
    )
    b.section(672, "A correct choice can mask a missed update")
    b.para(
        693,
        "With intervals, GPT-4.1 mini chose the new optimum 105 times after disclosure, but made the correct transition only 28 times. Some of its original choices already matched the new optimum. Neither model showed a clear extra score gain from refreshing ranges over updating the bound alone.",
        size=10.2,
        lead=13.8,
        stop=739,
    )
    b.para(
        755,
        "The models received an explicit update. This cannot establish spontaneous failure detection. Wording also mattered. Rephrasing the task for 64 tracks moved Gemini’s interval effect near zero.",
        size=9.6,
        lead=13,
        color=DIM,
        stop=784,
    )
    b.c.showPage()


def main():
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1797897600")
    b = Brief(ROOT / "research-note.pdf")
    page_one(b)
    page_two(b)
    recorded(b)
    b.c.save()


if __name__ == "__main__":
    main()
