"""Post hoc check of which observations drive the interval-minus-point result.
Offline, using the published case table only. Run python3 exploratory/threshold.py.
"""
import csv
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
with (HERE.parent / 'study' / 'cases.csv').open() as f:
    DATA = list(csv.DictReader(f))


def groups(row):
    p = float(row['now_p2'])
    yield 'all'
    yield 'fresh' if not float(row['age_s']) else 'stale'
    yield 'always' if p == 1 else 'never' if p == 0 else 'both'


def analyze(style, model, subset):
    prefix = f'{style}_{model}_'
    cohort = [r for r in DATA if r[prefix+'point']]
    n = len({int(r['track']) for r in cohort})
    totals = [0.0] * n
    counts = [0] * n
    waits = [0, 0]
    scores = [0.0, 0.0]
    for row in cohort:
        if subset not in groups(row):
            continue
        i = int(row['track'])
        counts[i] += 1
        for j, arm in enumerate(('point', 'interval')):
            action = row[prefix+arm].lower()
            value = float(row[action+'_ev2'])
            totals[i] += value if j else -value
            scores[j] += value
            waits[j] += int(action == 'wait')
    # Resample complete tracks. A track contributes from zero to four eligible
    # ages. Recompute the denominator rather than averaging per-track ratios.
    rng = random.Random(193)
    draws = []
    if sum(counts) == 0:
        raise ValueError("Empty subset")
    while len(draws) < 10000:
        ids = rng.choices(range(n), k=n)
        denom = sum(counts[i] for i in ids)
        if denom:
            draws.append(sum(totals[i] for i in ids)/denom)
    draws.sort()
    assert len(draws)==10000
    size = sum(counts)
    return dict(prompt=style,model=model,subset=subset,n=size,
                contributing_tracks=sum(1 for x in counts if x),
                point_waits=waits[0],interval_waits=waits[1],
                point_score=scores[0]/size,interval_score=scores[1]/size,
                delta=sum(totals)/size,lo=draws[250],hi=draws[9749],
                contribution=sum(totals)/len(cohort))


def run():
    results=[]
    for style in ('main','alternate'):
        for model in ('gpt','gemini'):
            rows = {k:analyze(style,model,k) for k in ('all','fresh','stale','always','never','both')}
            for partition in [('fresh','stale'),('always','never','both')]:
                assert sum(rows[k]['n'] for k in partition)==rows['all']['n']
                assert abs(sum(rows[k]['contribution'] for k in partition)-rows['all']['delta'])<1e-10
            results.extend(rows.values())
    with (HERE/'threshold.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=results[0].keys())
        out.writeheader()
        for r in results:
            out.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in r.items()})


if __name__=='__main__':
    run()
