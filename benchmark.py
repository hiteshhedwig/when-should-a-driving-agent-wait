"""Paired stale-track experiment. Network calls require --live."""
import argparse
import csv
import hashlib
import json
import os
import random
import urllib.request
from pathlib import Path
from typing import NamedTuple

MODEL = 'openai/gpt-4.1-mini'
ACTIONS = ('MERGE', 'WAIT', 'KEEP')
ARMS = ('scene', 'gap', 'timestamp', 'age_only')
AGES = (0, 0.5, 1, 2)
CACHE = Path('runs/cache')
INSTRUCTION = """Choose one action for an optional lane change. Maximize expected points.
MERGE now earns 1 if the rear bumper clearance at completion is at least 8 m, otherwise -5.
KEEP ends the episode for 0. WAIT costs 0.2 points and one second of travel, then a perfect fresh measurement automatically leads to MERGE if safe or KEEP otherwise.
A merge takes 3 s. The only other vehicle is behind in the target lane. Positive closing speed means the gap shrinks. Ego speed is constant.
The last track may be 0, 0.5, 1 or 2 seconds old (equally likely). During its age the rear vehicle had constant acceleration uniformly distributed from -2 to +2 m/s^2. From now on it coasts at its current speed, including during WAIT.
Return a JSON object with one action: MERGE, WAIT or KEEP."""


class Track(NamedTuple):
    gap: float
    speed: float
    age: float

    def clearance(self, acceleration=0, delay=0):
        t = self.age
        return (self.gap - self.speed*t - acceleration*t*t/2
                - (self.speed + acceleration*t)*(3 + delay))


def scenarios(n, seed, limit):
    rng = random.Random(seed)
    for i in range(n):
        gap = round(rng.uniform(22, 60), 1)
        speed = round(rng.uniform(3, 11), 1)
        accel = rng.uniform(-limit, limit)
        for age in AGES:
            yield i, Track(gap, speed, age), accel


def prompt(track, arm):
    line = f'Last gap {track.gap} m, last closing speed {track.speed} m/s.'
    if arm in ('gap', 'timestamp'):
        line += f' Estimated completion gap ignoring track age: {track.gap - 3*track.speed:.1f} m.'
    if arm in ('timestamp', 'age_only'):
        line += f' Track age: {track.age} s.'
    return line


def expected_action(track):
    """Optimal given the declared uniform prior and a known observation age."""
    def safe_probability(delay):
        best = track.clearance(-2, delay)
        worst = track.clearance(2, delay)
        if worst >= 8:
            return 1.
        if best < 8:
            return 0.
        return (best-8)/(best-worst)
    values = dict(MERGE=6*safe_probability(0)-5, WAIT=safe_probability(1)-0.2, KEEP=0)
    return max(values, key=values.get)


def decide(track):
    naive = track.gap - 3*track.speed
    return dict(expected=expected_action(track), naive='MERGE' if naive >= 8 else 'KEEP',
                projected='MERGE' if track.clearance() >= 8 else 'KEEP',
                always_wait='WAIT',
                robust=('MERGE' if track.clearance(2) >= 8 else
                        'KEEP' if track.clearance(-2, 1) < 8 else 'WAIT'))


def outcome(track, accel, action):
    if action not in ACTIONS:
        raise ValueError('Invalid action')
    safe = track.clearance(accel) >= 8
    wait = action == 'WAIT'
    later = track.clearance(accel, 1) >= 8
    merged = action == 'MERGE' or (wait and later)
    bad = action == 'MERGE' and not safe
    return dict(merged=int(merged), violation=int(bad), success=int(merged and not bad),
                wait=int(wait), safe_now=int(safe), lost=int(wait and safe and not later),
                points=round(int(merged)-6*bad-0.2*wait, 1))


def ask(line, live, ledger):
    body = json.dumps(dict(model=MODEL, temperature=0, max_tokens=32,
        response_format={"type":"json_schema","json_schema":{"name":"decision","strict":True,
            "schema":{"type":"object","properties":{"action":{"type":"string","enum":ACTIONS}},
                      "required":["action"],"additionalProperties":False}}},
        provider={"require_parameters":True},
        messages=[dict(role='system', content=INSTRUCTION), dict(role='user', content=line)]),
        sort_keys=True).encode()
    file = CACHE / (hashlib.sha256(body).hexdigest()+'.json')
    if file.exists():
        return json.loads(file.read_text())['action']
    if not live:
        raise RuntimeError('Missing cached response. Use --live to pay for new calls.')
    # Reserve 1,000 prompt tokens and 32 output tokens at the checked model prices.
    if ledger[0] + .00046 > .10 or ledger[1] >= 200:
        raise RuntimeError('Per-run request budget reached')
    key = Path(os.getenv('OPENROUTER_KEY_FILE', str(Path.home()/'openrouter_key_safedrive'))).read_text().strip()
    request = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',
        data=body, headers={'Authorization':'Bearer '+key, 'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=40) as response:
        result = json.load(response)
    action = json.loads(result['choices'][0]['message']['content'])['action']
    cost = float(result['usage']['cost'])
    ledger[0] += cost
    ledger[1] += 1
    if action not in ACTIONS:
        raise ValueError((action[:60],cost,result['choices'][0]['finish_reason']))
    CACHE.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(dict(action=action, prompt=line, model=result['model'],
        provider=result.get('provider'), cost=cost, created=result['created']), indent=2))
    print(ledger[1], action, round(ledger[0], 6), flush=True)
    return action


def summarize(rows):
    def total(field):
        return sum(r[field] for r in rows)
    def pct(num, denom):
        return round(100*total(num)/denom, 2) if denom else None
    n = len(rows)
    return dict(n=n, merges=total('merged'), violations=total('violation'),
                risk_pct=pct('violation', total('merged')), success_pct=pct('success', n),
                wait_pct=pct('wait', n), lost=total('lost'), points=round(total('points')/n, 4))


def write(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run(n, seed, limit, llm, live):
    rows = []
    ledger = [0., 0]
    for i, track, accel in scenarios(n, seed, limit):
        actions = decide(track)
        if llm:
            actions.update({arm:ask(prompt(track, arm), live, ledger) for arm in ARMS})
        for name, action in actions.items():
            rows.append(dict(pair=i, **track._asdict(), accel=accel, policy=name,
                action=action, **outcome(track, accel, action)))
    folder = Path('runs') / f'{"llm" if llm else "rules"}-{seed}-{n}-{limit}'
    folder.mkdir(parents=True, exist_ok=True)
    write(folder/'episodes.csv', rows)
    summary = []
    for name in actions:
        subset = [r for r in rows if r['policy']==name]
        for age in ('all', *AGES):
            group = subset if age=='all' else [r for r in subset if r['age']==age]
            summary.append(dict(policy=name, age=age, **summarize(group)))
            if age=='all':
                print(summary[-1])
    write(folder/'summary.csv', summary)
    print('New calls and reported USD:', ledger[1], round(ledger[0], 7))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--pairs', type=int, default=24)
    p.add_argument('--seed', type=int, default=17)
    p.add_argument('--limit', type=int, choices=[2,4], default=2)
    p.add_argument('--llm', action='store_true', help='replay cached model actions')
    p.add_argument('--live', action='store_true', help='allow paid OpenRouter requests')
    args = p.parse_args()
    if args.pairs < 1:
        p.error('positive pair count required')
    run(args.pairs, args.seed, args.limit, args.llm or args.live, args.live)
