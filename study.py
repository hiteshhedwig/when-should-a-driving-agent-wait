"""Study design and exact scoring. No external packages or network calls."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import random

from benchmark import ACTIONS, AGES, Track, scenarios

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'study'
MODELS = {'gpt': 'openai/gpt-4.1-mini', 'gemini': 'google/gemini-2.5-flash-lite'}
ARMS = ('raw', 'point', 'interval', 'probability')
N = 200
REPEAT = 64
PRIOR = 2
FEE = 0.2
THRESHOLD = 8
BASE = """Choose one action to maximize expected points for an optional lane change.
MERGE now earns +1 if the signed rear gap at completion is at least 8 m, otherwise -5.
WAIT costs 0.2 points and delays the start by 1 s. A perfect new measurement then automatically selects MERGE if its completion gap will reach at least 8 m, else KEEP.
KEEP ends the attempt for 0 points.
A merge lasts 3 s. The ego speed is constant. Positive closing speed shrinks the gap. During the track age the rear car had constant acceleration sampled uniformly from -2 to +2 m/s^2. From now on it coasts at its current speed, even while waiting.
Return a JSON object with one action."""
ALTERNATE = """Pick the option with highest expected score. Respond with one action in JSON.
KEEP gives zero and ends this opportunity.
WAIT spends 0.2 points for a new exact observation one second later. At that point the controller merges only if the final signed rear gap will be at least 8 m, otherwise it keeps the lane.
MERGE initiates a three-second lane change. Any merge scores 1 for a final gap of 8 m or more and -5 for less.
The ego car travels at constant speed. A positive closing speed reduces separation. Since the last track the rear car accelerated at a fixed rate drawn uniformly from [-2, 2] m/s^2. Its velocity stays constant from the decision instant onward, throughout any delay and merge."""


def tracks():
    seen = {(t.gap, t.speed) for _, t, _ in scenarios(24, 17, 2)}
    result = []
    for _, t, _ in scenarios(10000, 60127, 2):
        pair = t.gap, t.speed
        if t.age or pair in seen or t.gap <= 2*t.speed + 8:
            continue
        seen.add(pair)
        result.append(pair)
        if len(result) == N:
            return result
    raise RuntimeError('Not enough eligible tracks')


TRACKS = tracks()


def track(i, age):
    return Track(*TRACKS[i], age)


def clearance(t, a=0, delay=0):
    # Round away binary noise at decimal threshold endpoints.
    return round(t.clearance(a, delay), 10)


def probability(t, limit, delay=0):
    low = clearance(t, limit, delay)
    high = clearance(t, -limit, delay)
    if low >= THRESHOLD:
        return 1.
    if high <= THRESHOLD:
        return 0.
    return (high - THRESHOLD)/(high - low)


def values(t, limit=PRIOR):
    p, q = probability(t, limit), probability(t, limit, 1)
    return {'MERGE': 6*p - 5, 'WAIT': q - FEE, 'KEEP': 0.}


def best(t, limit=PRIOR):
    v = values(t, limit)
    return next(a for a in ACTIONS if max(v.values())-v[a] < 1e-12)


def rules(t, limit=PRIOR):
    return {
        'naive': 'MERGE' if clearance(t._replace(age=0)) >= THRESHOLD else 'KEEP',
        'projected': 'MERGE' if clearance(t) >= THRESHOLD else 'KEEP',
        'always_wait': 'WAIT',
        'robust': ('MERGE' if clearance(t, PRIOR) >= THRESHOLD else
                   'KEEP' if probability(t, PRIOR, 1) == 0 else 'WAIT'),
        'expected': best(t),
        'informed': best(t, limit)
    }


def score(t, action, limit=PRIOR):
    v = values(t, limit)
    p, q = probability(t, limit), probability(t, limit, 1)
    wait = action == 'WAIT'
    merge = action == 'MERGE'
    success = p if merge else q if wait else 0.
    regret = max(v.values()) - v[action]
    return dict(points=v[action], regret=regret, success=success,
                violations=(1-p) if merge else 0., wait=int(wait), merge=int(merge),
                agreement=int(regret < 1e-12),
                valuable=int(v['WAIT'] > max(v['KEEP'], v['MERGE']) + 1e-12),
                impossible=int(q == 0), p=p, q=q)


def user_prompt(t, arm):
    level = ARMS.index(arm)
    obs = [f'Last rear gap {t.gap:.1f} m. Last closing speed {t.speed:.1f} m/s. Track age {t.age:g} s.']
    if level:
        obs.append('Forecasts for merge completion, ordered as start now / start 1 s later.')
        obs.append('Mean gap (m): ' + ' / '.join(f'{clearance(t,0,d):.3f}' for d in (0,1)))
    if level >= 2:
        obs.append('Possible gap range (m): ' + ' / '.join(
            f'[{clearance(t,PRIOR,d):.3f}, {clearance(t,-PRIOR,d):.3f}]' for d in (0,1)))
    if level >= 3:
        obs.append('Chance of gap >= 8 m: ' + ' / '.join(
            f'{100*probability(t, PRIOR, d):.3f}%' for d in (0,1)))
    return '\n'.join(obs)


@dataclass(frozen=True)
class Case:
    style: str
    model: str
    i: int
    age: float
    arm: str

    @property
    def t(self):
        return track(self.i, self.age)

    def body(self):
        data = dict(model=MODELS[self.model], temperature=0, max_tokens=40,
            provider={'require_parameters': True},
            response_format={'type': 'json_schema', 'json_schema': {
                'name':'decision', 'strict':True, 'schema':{'type':'object',
                'properties':{'action':{'type':'string','enum':list(ACTIONS)}},
                'required':['action'],'additionalProperties':False}}},
            messages=[{'role':'system', 'content':BASE if self.style=='main' else ALTERNATE},
                      {'role':'user', 'content':user_prompt(self.t, self.arm)}])
        return json.dumps(data,sort_keys=True,separators=(',',':')).encode()

    def digest(self):
        return hashlib.sha256(self.body()).hexdigest()


def cases(style='main'):
    n, arms = (N,ARMS) if style=='main' else (REPEAT,('point','interval'))
    # Interleave models and arms, preserving a complete prefix of tracks.
    rng = random.Random(551)
    for i in range(n):
        group = [Case(style, model, i, age, arm) for model in MODELS for age in AGES for arm in arms]
        rng.shuffle(group)
        yield from group
