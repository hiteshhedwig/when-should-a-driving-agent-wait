"""Offline replay, diagnostics and paired inference. Run from the project root."""

import csv
import hashlib
import random
from collections import defaultdict
from decimal import Decimal
from math import isclose
from statistics import mean

from collect import LOG, RESULTS, read_rows, spent
from audit_cases import checks
from shift import shifted
from study import (
    ACTIONS,
    AGES,
    ARMS,
    MODELS,
    OUT,
    PRIOR,
    ROOT,
    N,
    best,
    cases,
    clearance,
    probability,
    rules,
    score,
    track,
    values,
)

STYLES = ("main", "alternate")
LIMITS = (2, 4)


def validated(include_shift=False, include_audit=False):
    """Require a complete one-to-one mapping from valid responses to the frozen prompts."""
    for line in (OUT / "plan.sha256").read_text().splitlines():
        digest, name = line.split()
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Plan or prompts changed: " + name)
    answers = read_rows(RESULTS)
    jobs = {(case.style, case.digest()): case for style in STYLES for case in cases(style)}
    if include_shift:
        jobs.update(((case.style, case.digest()), case) for case in shifted())
    if include_audit:
        jobs.update(((case.style, case.digest()), case) for case in checks())
    actions = {}
    starts = {r["attempt"]: r for r in read_rows(LOG)}
    attempts = set()
    for row in answers:
        if row["style"] == "shifted" and not include_shift:
            continue
        if row["style"] in ("repeat", "reversed") and not include_audit:
            continue
        ident = row["sha256"]
        c = jobs[row["style"], ident]
        key = (c.style, c.model, c.i, c.age, c.arm)
        if tuple(row[f] for f in ["style", "model", "i", "age", "arm"]) != key:
            raise ValueError("Case metadata mismatch")
        if row["attempt"] in attempts or starts[row["attempt"]]["sha256"] != ident:
            raise ValueError("Request journal mismatch")
        attempts.add(row["attempt"])
        if "error" in row:
            continue
        if row["served"] != MODELS[c.model] or row["action"] not in ACTIONS or key in actions:
            raise ValueError("Unexpected model, invalid action or duplicate case")
        actions[key] = row["action"]
    print(
        len(actions),
        "validated decisions,",
        sum("error" in a for a in answers),
        "unsuccessful requests across all studies",
    )
    print("USD for valid responses", sum(Decimal(r["cost"]) for r in answers if "action" in r))
    print("USD including journal reserves and pilot allowance", spent(starts.values(), answers))
    required = N * len(AGES) * len(MODELS) * len(ARMS)
    if sum(k[0] == "main" for k in actions) != required:
        raise ValueError("Incomplete main study. No measurements were imputed.")
    if len(actions) != len(jobs):
        raise ValueError("Incomplete sensitivity check. No measurements were imputed.")
    return actions


def save(name, rows):
    rows = list(rows)
    if not rows:
        raise ValueError("No rows for " + name)
    with (OUT / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: round(v, 9) if isinstance(v, float) else v for k, v in r.items()})


def table(actions):
    """One row per observed scene, for independent reuse."""
    for i in range(N):
        for age in AGES:
            t = track(i, age)
            r = dict(track=i, age_s=age, gap_m=t.gap, closing_mps=t.speed)
            for delay, name in enumerate(("now", "later")):
                for a, field in [(PRIOR, "min"), (0, "mean"), (-PRIOR, "max")]:
                    r[name + "_" + field] = clearance(t, a, delay)
                for limit in LIMITS:
                    r[name + "_p" + str(limit)] = probability(t, limit, delay)
            for limit in LIMITS:
                r["optimal" + str(limit)] = best(t, limit)
                for a, v in values(t, limit).items():
                    r[a.lower() + "_ev" + str(limit)] = v
            for style in STYLES:
                arms = ARMS if style == "main" else ARMS[1:3]
                for model in MODELS:
                    for arm in arms:
                        r["_".join((style, model, arm))] = actions.get(
                            (style, model, i, age, arm), ""
                        )
            yield r


def scored(actions, limit):
    """Group by style, model, arm with stable ordering by track then age."""
    groups = defaultdict(list)
    for i in range(N):
        for age in AGES:
            t = track(i, age)
            options = {("main", "rule", arm): a for arm, a in rules(t, limit).items()}
            for style in STYLES:
                for model in MODELS:
                    for arm in ARMS:
                        a = actions.get((style, model, i, age, arm))
                        if a:
                            options[style, model, arm] = a
            for key, a in options.items():
                row = score(t, a, limit)
                row.update(track=i, age=age, action=a, optimal=best(t, limit))
                groups[key].append(row)
    return groups


def metrics(rows):
    n = len(rows)

    def avg(field):
        return sum(r[field] for r in rows) / n

    def conditional(field):
        sub = [r for r in rows if r[field]]
        return 100 * sum(r["wait"] for r in sub) / len(sub) if sub else None

    complete = avg("success") + avg("violations")
    if not isclose(
        avg("points"), avg("success") - 5 * avg("violations") - 0.2 * avg("wait"), abs_tol=1e-10
    ):
        raise ValueError("Failed score decomposition")
    return dict(
        n=n,
        points=avg("points"),
        regret=avg("regret"),
        success_pct=100 * avg("success"),
        violations_pct=100 * avg("violations"),
        wait_pct=100 * avg("wait"),
        merge_now_pct=100 * avg("merge"),
        risk_per_merge_pct=100 * avg("violations") / complete if complete else None,
        optimal_pct=100 * avg("agreement"),
        valuable_n=sum(r["valuable"] for r in rows),
        wait_if_valuable_pct=conditional("valuable"),
        impossible_n=sum(r["impossible"] for r in rows),
        wait_if_impossible_pct=conditional("impossible"),
        missed_value=mean(r["regret"] if r["valuable"] else 0 for r in rows),
        wait_regret=mean(r["regret"] if r["wait"] else 0 for r in rows),
        keep_regret=mean(r["regret"] if not (r["merge"] or r["wait"]) else 0 for r in rows),
        merge_regret=mean(r["regret"] if r["merge"] else 0 for r in rows),
    )


def paired(left, right, field="points"):
    if len(left) != len(right):
        raise ValueError("Unequal groups")
    deltas = defaultdict(list)
    for x, y in zip(left, right):
        if (x["track"], x["age"]) != (y["track"], y["age"]):
            raise ValueError("Misaligned pairs")
        deltas[x["track"]].append(x[field] - y[field])
    if any(len(v) != len(AGES) for v in deltas.values()):
        raise ValueError("All ages must travel together")
    return [sum(v) / len(v) for v in deltas.values()]


def bootstrap(diff, repeats=10000):
    rng = random.Random(193)
    n = len(diff)
    draws = sorted(sum(rng.choices(diff, k=n)) / n for _ in range(repeats))
    return mean(diff), draws[int(repeats * 0.025)], draws[int(repeats * 0.975) - 1]


def contrasts(groups, limit):
    for model in MODELS:
        for style in STYLES:
            pairs = [("interval", "point")]
            if style == "main":
                pairs += [("point", "raw"), ("probability", "interval")]
            for a, b in pairs:
                x, y = groups[style, model, a], groups[style, model, b]
                differences = paired(x, y)
                delta, lo, hi = bootstrap(differences)
                yield dict(
                    limit=limit,
                    style=style,
                    model=model,
                    first=a,
                    second=b,
                    tracks=len(differences),
                    delta=delta,
                    lo=lo,
                    hi=hi,
                    delta_success_pp=100 * mean(paired(x, y, "success")),
                    delta_violations_pp=100 * mean(paired(x, y, "violations")),
                    delta_wait_pp=100 * mean(paired(x, y, "wait")),
                    changed=sum(r["action"] != s["action"] for r, s in zip(x, y)),
                    improved=sum(r["points"] > s["points"] + 1e-12 for r, s in zip(x, y)),
                    worsened=sum(s["points"] > r["points"] + 1e-12 for r, s in zip(x, y)),
                    leave_one_min=min(
                        (sum(differences) - d) / (len(differences) - 1) for d in differences
                    ),
                    leave_one_max=max(
                        (sum(differences) - d) / (len(differences) - 1) for d in differences
                    ),
                )


def prompt_sensitivity(groups):
    for model in MODELS:
        for arm in ("point", "interval"):
            b = groups["alternate", model, arm]
            a = groups["main", model, arm][: len(b)]
            delta, lo, hi = bootstrap(paired(b, a))
            yield dict(
                model=model,
                arm=arm,
                n=len(a),
                main=metrics(a)["points"],
                alternate=metrics(b)["points"],
                delta=delta,
                lo=lo,
                hi=hi,
                changed=sum(x["action"] != y["action"] for x, y in zip(a, b)),
            )


def transitions(groups):
    for model in MODELS:
        p = groups["main", model, "point"]
        r = groups["main", model, "interval"]
        for a in ACTIONS:
            for b in ACTIONS:
                pairs = [(x, y) for x, y in zip(p, r) if x["action"] == a and y["action"] == b]
                yield dict(
                    model=model,
                    point=a,
                    interval=b,
                    n=len(pairs),
                    valuable=sum(x["valuable"] for x, y in pairs),
                    impossible=sum(x["impossible"] for x, y in pairs),
                    points_contribution=sum(y["points"] - x["points"] for x, y in pairs) / len(r),
                )


def run():
    actions = validated()
    save("cases.csv", table(actions))
    measurements, by_age, tests = [], [], []
    for limit in LIMITS:
        groups = scored(actions, limit)
        for (style, model, arm), rows in groups.items():
            key = dict(limit=limit, style=style, model=model, arm=arm)
            measurements.append(dict(**key, **metrics(rows)))
            for age in AGES:
                by_age.append(
                    dict(**key, age=age, **metrics([r for r in rows if r["age"] == age]))
                )
        tests.extend(contrasts(groups, limit))
        if limit == 2:
            save("sensitivity.csv", prompt_sensitivity(groups))
            save("transitions.csv", transitions(groups))
    save("metrics.csv", measurements)
    save("by_age.csv", by_age)
    save("contrasts.csv", tests)
    for r in tests:
        if r["first"] == "interval":
            print(
                r["model"],
                r["style"],
                r["limit"],
                f"{r['delta']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}]",
            )


if __name__ == "__main__":
    run()
