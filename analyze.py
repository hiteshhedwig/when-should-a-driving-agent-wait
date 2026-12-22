"""Within-track comparisons for the default experiment. No network access."""
import csv
import random
from pathlib import Path
from statistics import mean

with Path('runs/llm-17-24-2/episodes.csv').open() as source:
    rows = list(csv.DictReader(source))
pairs = sorted(set(row['pair'] for row in rows), key=int)
groups = {(p, arm): [r for r in rows if r['pair']==p and r['policy']==arm]
          for p in pairs for arm in set(row['policy'] for row in rows)}
for arm in ('expected','timestamp','age_only'):
    changes = sum(len(set(r['action'] for r in groups[p,arm]))>1 for p in pairs)
    print(arm, changes, 'tracks with action changes out of', len(pairs))
for a,b in [('timestamp','gap'),('age_only','scene'),('age_only','timestamp')]:
    rng = random.Random(123)
    diff = [mean(float(x['points'])-float(y['points'])
                 for x,y in zip(groups[p,a],groups[p,b])) for p in pairs]
    bootstrap = sorted(sum(rng.choices(diff,k=len(pairs)))/len(pairs) for _ in range(10000))
    print(a, 'minus', b, 'mean points and paired 95% bootstrap interval',
          [round(x,3) for x in (mean(diff),bootstrap[250],bootstrap[9749])])
