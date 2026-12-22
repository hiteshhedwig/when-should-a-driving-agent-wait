"""Audit the post hoc schema check without modifying any primary estimates."""

from statistics import mean

from audit_cases import IDS
from evaluate import save, validated
from study import ACTIONS, AGES, ARMS, MODELS, track, values


def run():
    actions = validated(include_shift=True, include_audit=True)
    rows = []
    for model in MODELS:
        for arm in ARMS:
            choices = {}
            scores = {}
            for style in ["main", "repeat", "reversed"]:
                choices[style] = [actions[style, model, i, a, arm] for i in IDS for a in AGES]
                scores[style] = mean(
                    values(track(i, a))[actions[style, model, i, a, arm]]
                    for i in IDS
                    for a in AGES
                )
            for style, selected in choices.items():
                rows.append(
                    dict(
                        model=model,
                        arm=arm,
                        style=style,
                        n=len(selected),
                        **{name.lower(): selected.count(name) for name in ACTIONS},
                        points=scores[style],
                        differs_main=sum(x != y for x, y in zip(selected, choices["main"])),
                        differs_repeat=sum(x != y for x, y in zip(selected, choices["repeat"])),
                    )
                )
    save("audit.csv", rows)


if __name__ == "__main__":
    run()
