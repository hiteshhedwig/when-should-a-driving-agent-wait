"""Package audited, static decisions with the local interactive viewer."""

import json

from evaluate import validated
from study import AGES, ARMS, MODELS, ROOT, TRACKS, N

TEMPLATE = ROOT / "reports" / "explorer.template.html"


def render(actions, destination):
    data = []
    for i in range(N):
        letters = (
            "".join(
                actions[(style, model, i, age, arm)][0]
                for age in AGES
                for model in MODELS
                for style, arms in [("main", ARMS), ("shifted", ARMS[1:3])]
                for arm in arms
            )
            if actions
            else ""
        )
        data.append([*TRACKS[i], letters])
    template = TEMPLATE.read_text()
    if template.count("%%DATA%%") != 1:
        raise ValueError("Missing data insertion point")
    destination.write_text(template.replace("%%DATA%%", json.dumps(data, separators=(",", ":"))))


if __name__ == "__main__":
    render(validated(include_shift=True), ROOT / "explorer.html")
