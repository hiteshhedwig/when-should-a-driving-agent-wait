"""Fit margins using the earlier recording only and evaluate on the later recording."""

import argparse
import csv
from math import ceil
from statistics import mean

from download_tracks import START, TEST_START
from evaluate import save
from observed import events, load
from study import AGES, OUT, Track, clearance


def read_pairs(prefix):
    with (OUT / (prefix + "_pairs.csv")).open() as f:
        return list(csv.DictReader(f))


def transform(r):
    t = Track(float(r["gap_m"]), float(r["closing_mps"]), float(r["age_s"]))
    return t, clearance(t), float(r["observed_gap_m"])


def radius(errors):
    i = ceil(0.9 * (len(errors) + 1)) - 1
    if i >= len(errors):
        raise ValueError("Insufficient calibration data")
    return sorted(errors)[i]


def fit(rows):
    sample = [transform(r) for r in rows]
    return {
        a: radius([abs(y - p) for t, p, y in sample if a == "pooled" or t.age == a])
        for a in (*AGES, "pooled")
    }


def check(rows, radii):
    for age in AGES:
        group = [transform(r) for r in rows if float(r["age_s"]) == age]
        for method in ("simulator", "pooled", "by_age"):
            hits = clear = misses = short = 0
            margin = {
                "simulator": 2 * (age * age / 2 + age * 3),
                "pooled": radii["pooled"],
                "by_age": radii[age],
            }[method]
            for t, p, y in group:
                hits += abs(p - y) <= margin + 1e-10
                clear += p - margin >= 8
                misses += p - margin >= 8 and y < 8
                short += y < 8
            yield dict(
                age_s=age,
                method=method,
                n=len(group),
                width_m=margin * 2,
                contained=hits,
                contained_pct=100 * hits / len(group),
                short=short,
                lower_bound_ge_8=clear,
                below_8_despite_bound=misses,
                mae_m=mean(abs(p - y) for t, p, y in group),
            )


def run(extract):
    train = read_pairs("observed")
    radii = fit(train)
    if extract:
        frames, counts = load(later=True)
        if min(frames) * 100 + TEST_START < 1118847880000:
            raise ValueError("Check for overlapping clips")
        records = list(events(frames, counts))
        save("later_pairs.csv", records)
        save("later_selection.csv", [counts])
    test = read_pairs("later")
    last = max(START + 100 * (int(r["frame"]) + 10) for r in train)
    first = min(TEST_START + 100 * (int(r["frame"]) - 50) for r in test)
    if last >= first:
        raise ValueError("Training and test windows overlap")
    rows = list(check(test, radii))
    save("calibration.csv", rows)
    print("Fit on", len(train) // 4, "events. Test on", len(test) // 4, "events.")
    print("Separation of event windows in seconds", (first - last) / 1000)
    for r in rows:
        print(
            r["age_s"],
            r["method"],
            round(r["width_m"], 2),
            round(r["contained_pct"], 1),
            r["lower_bound_ge_8"],
            r["below_8_despite_bound"],
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--extract", action="store_true")
    run(p.parse_args().extract)
