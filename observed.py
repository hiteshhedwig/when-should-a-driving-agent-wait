"""US-101 trajectory check. No actions are evaluated using these observational data."""

import argparse
import csv
from collections import Counter, defaultdict
from statistics import mean, median
from typing import NamedTuple

from download_tracks import CHUNKS, DATA, START, TEST_START
from evaluate import save
from study import AGES, OUT, Track, clearance

FEET_TO_M = 0.3048
WINDOW = tuple(range(-50, 11, 5))  # 5 seconds before through 1 second after
MAIN = {1, 2, 3, 4, 5}


class State(NamedTuple):
    lane: int
    y: float
    length: float
    speed: float
    following: int


def load(later=False):
    counts = Counter()
    frames = defaultdict(dict)
    for start in CHUNKS:
        with (DATA / (("later-" if later else "") + f"us101-{start}.csv")).open() as f:
            for r in csv.DictReader(f):
                counts["downloaded"] += 1
                frame = int(r["frame_id"])
                if int(r["global_time"]) - 100 * frame != (TEST_START if later else START):
                    counts["other_clip"] += 1
                    continue
                vehicle = int(r["vehicle_id"])
                state = State(
                    int(r["lane_id"]),
                    float(r["local_y"]),
                    float(r["v_length"]),
                    float(r["v_vel"]),
                    int(r["following"]),
                )
                if vehicle in frames[frame]:
                    if frames[frame][vehicle] != state:
                        raise ValueError("Conflicting data for the same vehicle at a frame")
                    counts["duplicates"] += 1
                else:
                    frames[frame][vehicle] = state
                    counts["retained"] += 1
    return frames, counts


def events(frames, counts):
    """Select a stable adjacent-lane crossing and identify its rear neighbor retrospectively."""
    used = set()
    for f in sorted(frames):
        for ego, car in sorted(frames[f].items()):
            prev = frames.get(f - 5, {}).get(ego)
            if not prev or {prev.lane, car.lane} - MAIN or abs(car.lane - prev.lane) != 1:
                continue
            counts["adjacent_changes"] += 1
            if ego in used:
                counts["later_change"] += 1
                continue
            if any(
                ego not in frames.get(f + k, {})
                or frames[f + k][ego].lane != (prev.lane if k < 0 else car.lane)
                for k in WINDOW
            ):
                counts["unstable_or_missing_ego"] += 1
                continue
            behind = [
                (v.y, vid) for vid, v in frames[f].items() if v.lane == car.lane and v.y < car.y
            ]
            if not behind:
                counts["no_rear"] += 1
                continue
            rear = max(behind)[1]
            if any(
                rear not in frames[f + k] or frames[f + k][rear].lane != car.lane for k in WINDOW
            ):
                counts["unstable_or_missing_rear"] += 1
                continue

            def gap(k):
                e, b = frames[f + k][ego], frames[f + k][rear]
                return (e.y - e.length - b.y) * FEET_TO_M

            if min(gap(k) for k in range(-50, -29, 5)) <= 0:
                counts["not_behind_at_input"] += 1
                continue
            used.add(ego)
            counts["events"] += 1
            counts["matches_following"] += int(rear == car.following)
            for age in AGES:
                k = -30 - int(10 * age)
                v = (frames[f + k][rear].speed - frames[f + k][ego].speed) * FEET_TO_M
                yield dict(
                    event=counts["events"],
                    frame=f,
                    ego_id=ego,
                    rear_id=rear,
                    matches_following=int(car.following == rear),
                    age_s=age,
                    gap_m=gap(k),
                    closing_mps=v,
                    observed_gap_m=gap(0),
                )


def summarize(records):
    rows = []
    for age in AGES:
        group = [r for r in records if float(r["age_s"]) == age]
        for support in [2, 4]:
            for extra in [0, 9] if support == 2 else [0]:
                errors, covered, widths, false_clear, accepts = [], [], [], [], []
                for r in group:
                    t = Track(float(r["gap_m"]), float(r["closing_mps"]), age)
                    observed = float(r["observed_gap_m"])
                    lo, hi = clearance(t, support) - extra, clearance(t, -support) + extra
                    errors.append(abs(observed - clearance(t)))
                    covered.append(lo <= observed <= hi)
                    widths.append(hi - lo)
                    accepts.append(lo >= 8)
                    false_clear.append(lo >= 8 and observed < 8)
                rows.append(
                    dict(
                        age_s=age,
                        prior=support,
                        extra_margin_m=extra,
                        n=len(group),
                        mae_m=mean(errors),
                        median_error_m=median(errors),
                        width_m=mean(widths),
                        covered=sum(covered),
                        covered_pct=100 * mean(covered),
                        lower_bound_ge_8=sum(accepts),
                        below_8_despite_bound=sum(false_clear),
                    )
                )
    return rows


def run(extract):
    if extract:
        frames, counts = load()
        rows = list(events(frames, counts))
        print(counts)
        if len(rows) != 4 * counts["events"]:
            raise ValueError("Unexpected records per event")
        save("observed_pairs.csv", rows)
        save("observed_selection.csv", [counts])
    with (OUT / "observed_pairs.csv").open() as f:
        records = list(csv.DictReader(f))
    result = summarize(records)
    save("observed_summary.csv", result)
    for r in result:
        if r["prior"] == 2 and r["extra_margin_m"] == 0:
            print(r["age_s"], r["covered"], r["n"], round(r["mae_m"], 3))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--extract", action="store_true", help="Use local DOT snapshots to reselect events."
    )
    run(p.parse_args().extract)
