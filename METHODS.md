# How to interpret the evidence

## Motivation

The [SafeDrive preprint, page 5](https://arxiv.org/pdf/2412.13238#page=5) describes manually annotated scene descriptions with vehicle positions and velocities. A natural follow-up is to vary how old those inputs are. [Ma, Huang, Kim and Jang](https://arxiv.org/abs/2609.03774) emphasize keeping decision-relevant information about consequences, uncertainty and intervention. Here the intervention is a one-second delay to obtain a new measurement. This project studies the decision interface in a simplified simulator. It does not reproduce SafeDrive or evaluate a learned world model.

## Synthetic task

A track gives the last signed rear gap g (metres), closing speed v (m/s) and age t (seconds). The ego speed stays constant. The rear car had constant acceleration A during the unseen interval. After the decision it maintains its new speed. A merge takes three seconds. If its start is delayed by d seconds, signed gap at completion is

```
G(d) = g − vt − At²/2 − (v + At)(3 + d)
     = g − v(t + 3 + d) − A[t²/2 + t(3 + d)].
```

With A uniform on [−b, b], G is uniform on [L, H] or deterministic for t = 0. Let p and q denote the chance of reaching at least 8 m with d = 0 and 1, respectively. For each option, use probability 1 when L ≥ 8 and 0 when H ≤ 8 with L < 8. Otherwise use (H − 8)/(H − L). The same hidden acceleration drives both outcomes. The two probabilities need no independence assumption.

| Action | What happens | Expected points |
|---|---|---:|
| MERGE | Start now. Gain 1 if the gap meets the threshold, lose 5 otherwise. | 6p − 5 |
| WAIT | Pay 0.2 and wait one second. A perfect controller then merges only when the future gap meets the threshold. | q − 0.2 |
| KEEP | Give up this opportunity. | 0 |

Waiting is strictly best when q − 0.2 exceeds both 0 and 6p − 5. A large uncertainty range alone cannot justify a wait. Even a perfect measurement may arrive too late. Zero age eliminates hidden acceleration in this simulator, so the analytical policy never needs to wait at zero age.

The result is a value-of-information decision under a time cost. There is one LLM choice. A deterministic rule handles the second step. The perfect measurement, fixed velocity after the decision and fixed threshold are deliberate simplifications. A negative final signed gap also fails the cutoff. The model does not check a vehicle's swept path, simulate contact, include other traffic, or certify a driving maneuver.

## Matching, representation and controls

The [plan](PLAN.md) froze the main cases and prompts before collection. A seeded generator proposes gaps from 22 to 60 m and closing speeds from 3 to 11 m/s, rounded to tenths. We keep 200 unique eligible pairs, exclude the pilot, and require the rear car to be behind at the decision for all sampled ages and accelerations. All 800 cases have equal weight. Pair IDs are zero-based. For the simulator, varying age holds the **last observation** fixed and changes the possible current states.

- **Raw** shows g, v and t. All prompts state the movement rule and payoffs.
- **Point** adds mean gap at both completion times.
- **Interval** retains both means and adds both minimum and maximum gaps.
- **Probability** adds the two threshold probabilities.

These are four presentations of the same underlying inputs. Means and bounds are printed to 0.001 m and probabilities to 0.001 percentage point. The analytical scorer uses full precision. Intervals cover the assumed acceleration support, so they are different from sampling confidence intervals. The probability arm receives an external calculation. It does not estimate calibrated confidence from the model. Increased prompt length, formatting, explicit arithmetic assistance and model training could all influence choices.

Each main prompt received one structured decision from each model at temperature zero, in randomized order within a track. The response schema allowed MERGE, WAIT or KEEP. The [alternate prompt](study.py) changes the language and presents the actions in reverse prose order. The JSON enum order stays the same. The 64-track comparison uses exactly the same tracks in each wording. A changed response can reflect sampling or serving variation in addition to prompt wording. The output budget of 40 tokens is for a short action object. There is no tool use or explicit reasoning transcript.

## Analytical rules

| Code | Rule |
|---|---|
| naive | Ignore age. Merge if g − 3v ≥ 8. |
| projected | Use the age-corrected mean. Merge if g − (3+t)v ≥ 8. |
| always_wait | Always buy a new observation. |
| robust | Merge only if L ≥ 8 under b = 2. Otherwise wait if a successful delayed merge has nonzero probability, else keep. |
| expected | Choose a maximizing action using b = 2. |
| informed | Choose a maximizing action using the actual b. This is a reference for expected points, with no access to the hidden realization. |

Ties resolve in the order MERGE, WAIT, KEEP for the reference action. All maximizers count as correct. One baseline case ties WAIT and KEEP. That leaves 106 strictly beneficial waits although the tie-breaking reference waits 107 times.

## Metrics and statistical scope

Success and violation rates use **all initial decisions** as the denominator. A MERGE contributes p expected successes and 1 − p expected violations. A WAIT contributes q expected successes and no violations because the second controller has perfect information. KEEP contributes neither. The score equals success rate minus five times violation rate minus 0.2 times wait rate, with rates expressed as fractions. Conditional risk divides expected violations by expected completed merges. A policy with no merges has undefined conditional risk. Regret is the difference from the informed maximum. It need not be zero for a policy that avoids all violations.

The primary effect is interval minus point expected score. For each track, average the paired difference over four ages. Draw 200 whole tracks with replacement 10,000 times and report the middle 95% of the resampled means separately for each model. Secondary tests follow the same procedure with their own sample size. This does not account for alternative prompts or repeated API generation, cannot establish real-world performance and provides no multiple-testing correction. A lower score with fewer violations can be rational under a different loss function. The declared rewards are a research choice.

The [exploratory supplement](SUPPLEMENT.md) makes acceleration uncertainty wider. First score the same actions against the wider prior. Then tell both agents the wider support, also refreshing the displayed bounds in the interval prompt. The difference across these two comparisons tests the value of recomputing the bounds. This is an explicit update. Hidden shifts have no extra observable cue.

## Recorded trajectory check

[U.S. Department of Transportation Federal Highway Administration (2016), Next Generation Simulation (NGSIM) Vehicle Trajectories and Supporting Data](https://doi.org/10.21949/1504477), provided by ITS DataHub via [data.transportation.gov](https://data.transportation.gov/Automobiles/Next-Generation-Simulation-NGSIM-Vehicle-Trajector/8ect-6jqj/data), accessed 2026-12-22. See also [Punzo, Borzacchiello and Ciuffo (2011)](https://www.sciencedirect.com/science/article/pii/S0968090X10001701) on trajectory measurement errors.

The public-data check is exploratory. It asks how well the toy interval describes recorded pair motion. No model sees the recordings. No driver decision, crash or hypothetical alternative maneuver is scored.

1. Query frames 0–8999 at half-second spacing from US-101. Keep the first recording by requiring `global_time − 100 × frame_id = 1118846978900` milliseconds. This avoids mixing repeated vehicle IDs across clips. The selection retains 230,069 of 230,701 rows.
2. Identify a change between adjacent mainline lane IDs 1–5. Define time zero as the first sampled frame with the new lane ID. This approximates a crossing, not the end of a measured three-second physical maneuver.
3. Require the old lane over the preceding five seconds and the new lane through the next second. Take the closest rear vehicle in the destination lane at the crossing. Require it to stay there throughout the window and have positive input clearance from five to three seconds before crossing. Retain the first eligible event per ego vehicle. Its rear ID agrees with the published following vehicle on all 308 events. Rear IDs can recur.
4. Convert feet to metres. Use front position of the ego minus ego length minus front position of the rear car. Closing speed is the rear vehicle's published velocity minus the ego vehicle's. At age t, project from 3+t seconds before the crossing. Unlike the synthetic experiment, the **recorded crossing** stays fixed and the observation moves back in time.
5. Report mean absolute error, interval width and empirical containment. The base width is zero for a fresh measurement because the simulator assumes subsequent coasting. Even small discrepancies then fall outside. A sensitivity check adds 9 m on each side, equivalent to allowing ±2 m/s² of relative acceleration over the final three seconds. That check is illustrative and uncalibrated.

The rear neighbor is identified retrospectively. Measured velocities can be noisy, both cars can change speed, and lane changes influence other drivers. Only 14–16 of 308 events per age even meet both original rectangular gap and speed ranges. This is a distribution and model check. It is unsuitable as a direct estimate of performance on the simulated population. Intervals can become wider and contain more observations even as forecasts degrade.

## Later US-101 recording

An [exploratory calibration check](RECORDED_CHECK.md) fits a symmetric margin around the constant-speed forecast. Using only the first 308 crossings, we sort absolute errors and take the value at one-based rank ceil(0.9 × (n+1)). We compare one margin for all ages with four margins fitted separately. This 90% target is a descriptive benchmark. Temporal dependence, repeated rear vehicles and site changes preclude a coverage guarantee.

The later recording uses the exact same event rules. Its offset is 1118847842000 ms and the earliest allowed input timestamp is 1118847880000 ms. After removing 140,806 identical duplicates from 401,740 rows, 260,934 remain. We reject conflicting duplicates. All 245 selected events match the recorded follower. The input and outcome windows of the two samples are separated by at least 20.6 seconds. Both clips are from the same road.

At age 2 s, the calibrated range shrank from the simulator's 32.0 m to 21.8 m and contained 226 of 245 gaps. Its lower endpoint was at least 8 m for 92 cases, versus 63 for the simulator. No observed gap in either of those selected sets fell below 8 m. This sample is too small and selective to infer zero risk.

## Reproducibility checks

The main, alternate and shifted conditions have separate request hashes. The [post hoc check](AUDIT.md) intentionally repeats a subset of original requests with identical hashes under a different run label, then reverses the schema order. Validation checks the pair of run label and digest, requested model, observation metadata, allowed actions and one-to-one correspondence with the local request journal. Prompt construction is in study.py, shift.py and audit_cases.py.

The primary comparison was fixed in advance. Repricing decisions with alternative penalties in tradeoffs.py, the real-data checks, the changed-prior study, and the response check are exploratory. Repricing retains the original choices and does not tell the models about different rewards.
