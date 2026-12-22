"""Synthetic lane-change screening experiment. Run with Python 3.8+."""
import random
import statistics

N = 10000
HORIZON = 3  # seconds from decision to merge completion
MIN_GAP = 8  # illustrative bumper gap in metres, not a safety standard
AGES = (0, 0.5, 1, 2)


def simulate(seed, acceleration_limit):
    rng = random.Random(seed)
    rows = []
    for _ in range(N):
        gap = rng.uniform(22, 60)
        closing = rng.uniform(3, 11)
        accel = rng.uniform(-acceleration_limit, acceleration_limit)
        shuffled = rng.sample(AGES, len(AGES))
        for age, wrong_age in zip(AGES, shuffled):
            # Rear car accelerates during the unseen interval, then coasts.
            current_gap = gap - closing * age - accel * age**2 / 2
            current_closing = closing + accel * age
            realized = current_gap - current_closing * HORIZON
            naive = gap - closing * HORIZON
            projected = naive - closing * age
            # Fixed assumption for both test distributions.
            lower = projected - 2 * (age**2 / 2 + age * HORIZON)
            rows.append(((naive, naive - closing * wrong_age, projected, lower),
                         realized))
    return rows


def evaluate(rows, coverage):
    # Identical random tie breaks across policies, independent of outcome.
    random.Random(42).shuffle(rows)
    count = int(len(rows) * coverage)
    return [100 * sum(actual < MIN_GAP for _, actual in sorted(rows, key=lambda r: -r[0][i])[:count])
            / count for i in range(4)]


if __name__ == '__main__':
    print('Acceleration limit | Merge % | Ignored | Shuffled | Projected | Lower bound')
    for limit in (2, 4):
        runs = [simulate(seed, limit) for seed in range(5)]
        errors = [statistics.mean(abs(scores[i] - actual) for run in runs for scores, actual in run) for i in range(4)]
        print("Mean absolute gap error (m)", [round(x, 2) for x in errors])
        for coverage in (.5, .7, .9):
            values = [evaluate(run.copy(), coverage) for run in runs]
            print(f'{limit:18} | {coverage*100:7.0f} | ' +
                  ' | '.join(f'{statistics.mean(column):7.2f}' for column in zip(*values)))
