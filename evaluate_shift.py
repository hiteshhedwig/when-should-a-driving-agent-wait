"""Compare revealed and unrevealed model mismatch using exactly the same payoffs."""

import hashlib

from evaluate import bootstrap, metrics, paired, save, validated
from study import AGES, MODELS, OUT, ROOT, N, score, track, values


def unique(t, limit):
    v = values(t, limit)
    a = max(v, key=v.get)
    if sum(v[a] - u < 1e-12 for u in v.values()) > 1:
        return None
    return a


def pair_rows(actions, model, arm):
    before, after = [], []
    for i in range(N):
        for age in AGES:
            t = track(i, age)
            for style, rows in [("main", before), ("shifted", after)]:
                a = actions[style, model, i, age, arm]
                rows.append(
                    dict(
                        track=i,
                        age=age,
                        action=a,
                        old=unique(t, 2),
                        new=unique(t, 4),
                        **score(t, a, 4),
                    )
                )
    return before, after


def summarize(before, after):
    pairs = list(zip(before, after))
    distinct = [(x, y) for x, y in pairs if x["old"] and x["new"]]
    switches = [(x, y) for x, y in distinct if x["old"] != x["new"]]
    fixed = [(x, y) for x, y in distinct if x["old"] == x["new"]]
    fresh = [(x, y) for x, y in pairs if x["age"] == 0]

    def changes(rows):
        return sum(x["action"] != y["action"] for x, y in rows)

    def hits(rows):
        return sum(a["action"] == a["new"] for a in rows)

    diff = paired(after, before)
    delta, lo, hi = bootstrap(diff)
    return dict(
        n=len(pairs),
        unannounced=metrics(before)["points"],
        announced=metrics(after)["points"],
        delta=delta,
        lo=lo,
        hi=hi,
        changed=changes(pairs),
        fresh_changes=changes(fresh),
        fresh_n=len(fresh),
        fixed_n=len(fixed),
        fixed_changes=changes(fixed),
        switch_n=len(switches),
        before_correct=hits(x for x, y in switches),
        after_correct=hits(y for x, y in switches),
        both_correct=sum(
            x["action"] == x["old"] and y["action"] == y["new"] for x, y in switches
        ),
        ties=len(pairs) - len(distinct),
    )


def run():
    for line in (OUT / "shift.sha256").read_text().splitlines():
        h, f = line.split()
        if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h:
            raise ValueError("Changed supplement plan or code")
    actions = validated(include_shift=True)
    stats, did, detail, scores = [], [], [], []
    for model in MODELS:
        diffs = {}
        for arm in ["point", "interval"]:
            before, after = pair_rows(actions, model, arm)
            diffs[arm] = paired(after, before)
            stats.append(dict(model=model, arm=arm, **summarize(before, after)))
            for name, rows in [("unannounced", before), ("announced", after)]:
                scores.append(dict(model=model, arm=arm, condition=name, **metrics(rows)))
            for x, y in zip(before, after):
                detail.append(
                    dict(
                        model=model,
                        arm=arm,
                        track=x["track"],
                        age=x["age"],
                        unique_optimum_2=x["old"],
                        unique_optimum_4=x["new"],
                        unrevealed=x["action"],
                        revealed=y["action"],
                        unrevealed_ev4=x["points"],
                        revealed_ev4=y["points"],
                    )
                )
        d, lo, hi = bootstrap([x - y for x, y in zip(diffs["interval"], diffs["point"])])
        did.append(dict(model=model, delta_interval_minus_delta_point=d, lo=lo, hi=hi))
    save("shift_cases.csv", detail)
    save("shift_summary.csv", stats)
    save("shift_interactions.csv", did)
    save("shift_metrics.csv", scores)
    for r in stats:
        print(
            r["model"],
            r["arm"],
            round(r["delta"], 4),
            r["before_correct"],
            r["after_correct"],
            r["switch_n"],
        )


if __name__ == "__main__":
    run()
