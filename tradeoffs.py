"""Secondary diagnostics. Reprice fixed decisions without querying either model."""

from itertools import product
from statistics import mean

from evaluate import MODELS, bootstrap, paired, save, scored, validated


def utility_difference(rows, other, penalty, fee):
    successes = paired(rows, other, "success")
    misses = paired(rows, other, "violations")
    waits = paired(rows, other, "wait")
    return [x - penalty * y - fee * z for x, y, z in zip(successes, misses, waits)]


def run():
    groups = scored(validated(), 2)
    components = []
    sensitivity = []
    for model in MODELS:
        a, b = (groups["main", model, k] for k in ["interval", "point"])
        for field in ["success", "violations", "wait", "agreement"]:
            d, lo, hi = bootstrap(paired(a, b, field))
            components.append(
                dict(model=model, metric=field, delta_pp=d * 100, lo_pp=lo * 100, hi_pp=hi * 100)
            )
        for penalty, fee in product((1, 5, 10, 20), (0, 0.2, 0.5)):
            differences = utility_difference(a, b, penalty, fee)
            sensitivity.append(
                dict(
                    model=model,
                    violation_penalty=penalty,
                    wait_fee=fee,
                    delta_points=mean(differences),
                )
            )
    save("components.csv", components)
    save("reprice.csv", sensitivity)


if __name__ == "__main__":
    run()
