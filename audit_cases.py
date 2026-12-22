"""Post hoc response consistency and schema-order diagnostic."""

import json
import random

from study import AGES, ARMS, MODELS, N, Case

IDS = random.Random(7164).sample(range(N), 24)


class Check(Case):
    def body(self):
        original = Case("main", self.model, self.i, self.age, self.arm).body()
        if self.style == "repeat":
            return original
        data = json.loads(original)
        data["response_format"]["json_schema"]["schema"]["properties"]["action"]["enum"].reverse()
        return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def checks():
    rng = random.Random(817)
    for i in IDS:
        batch = [
            Check(style, model, i, age, arm)
            for style in ("repeat", "reversed")
            for model in MODELS
            for age in AGES
            for arm in ARMS
        ]
        rng.shuffle(batch)
        yield from batch
