# Reading the paper through one decision

Read the abstract first, then follow track 23 through Figures 1 and 2. The central question is whether a car should pay for more information while its opportunity to merge is disappearing.

## 1. Why does a two-second-old measurement matter?

The last reported gap was 45.5 m. At that instant the rear car was gaining 4.7 m every second. Assume for a moment that the closing speed stays constant.

- Two seconds have passed. The current gap would be 45.5 − 2 × 4.7 = **36.1 m**.
- Starting a three-second merge now leaves 36.1 − 3 × 4.7 = **22.0 m**.
- Waiting one second before starting leaves 36.1 − 4 × 4.7 = **17.3 m**.

These are mean forecasts. The car behind might have accelerated during the two seconds we could not observe it.

## 2. Rebuild Equation (1)

Suppose the rear car accelerated by 2 m/s² for those two seconds. That adds 4 m to the distance it covered and 4 m/s to its closing speed. At decision time the gap is 32.1 m and the closing speed is 8.7 m/s. After three seconds, only **6.0 m** remains. A mean of 22 m therefore hides a possible short gap.

The general calculation is

```text
current gap             = g − vt − At²/2
current closing speed   = v + At
gap at completion       = current gap − current closing speed × (3 + d)
```

Here t is the age of the last measurement. The separate quantity d is how long the agent chooses to wait from now. The extra distance caused by acceleration enters twice because it affects both position and speed.

## 3. What does the agent gain by waiting?

For this track, the simulated gap is uniformly distributed between 6 and 38 m if the merge starts now. Of the 32 m of possible gaps, 30 m meet the 8 m requirement. This gives p = 30/32 = 93.75%. After waiting, q = 73.25%.

| Choice | Calculation | Expected points |
|---|---|---:|
| Merge | 0.9375 × 1 + 0.0625 × (−5) | 0.6250 |
| Wait | 0.7325 × 1 + 0.2675 × 0 − 0.2 | 0.5325 |
| Keep lane | End the attempt | 0 |

**Why is there no −5 in the wait row?** Waiting buys an exact update. If the delayed gap is too small, a controller cancels the merge. The agent still pays 0.2 points. This idealized guarantee is a major assumption.

**Try it.** Widen the acceleration bound to ±4 m/s². The possible gaps now run from −10 to 54 m for an immediate merge, and −22.7 to 57.3 m for a delayed one. A negative signed gap means the chosen rear car has passed the reference point. Compute both scores before reading on.

The new probabilities are p = 46/64 = 0.71875 and q = 49.3/80 = 0.61625. Merging scores −0.6875 and waiting scores 0.41625. The best action changes even though the two means stay at 22.0 and 17.3 m.

## 4. Read Table 1 without confusing reward and safety

For any row, take successful merges minus five times violations minus 0.2 times waits, then divide by 100. A successful merge after a wait earns the reward and incurs the waiting fee.

For GPT-4.1 mini, displaying ranges produced about 8.22 more successes, 0.58 more violations and 32.38 fewer waits per 100 decisions. The score change is approximately

```text
(8.22 − 5 × 0.58 + 0.2 × 32.38) / 100 ≈ +0.118.
```

The extra successes and lower fees outweigh the extra expected violations under the chosen scoring rule. The estimate of the violation change is uncertain. Avoid saying that the model became safer.

### Three different kinds of intervals

- **Figure 2** shows possible physical gaps in metres, assuming the acceleration bound is right.
- **Section 5** reports 95% bootstrap intervals for differences in average scores or event rates. Each resample keeps the four ages of a track together. These intervals reflect variation across tracks with model answers held fixed.
- **Table 2** reports how often a forecast range contains an observed gap. At zero age the simulator gives exactly one value, so even a small prediction error misses it. The recorded-data analysis checks forecasting assumptions. It cannot tell us what would have happened if a driver had waited.

## 5. Explain the study in your own words

1. Why use analytical rules? They show how well an agent could perform if it used the stated assumptions exactly.
2. Why count correct choices both before and after changing the bound? On track 23 the interval-prompted GPT model always waited. Its final answer was correct even though its action never changed.
3. What would you test next? Make the update unreliable. With the wider bound on track 23, waiting beats keeping the lane only when the probability of timely delivery exceeds 0.2/0.61625, or about 32.5%, assuming late delivery forces the agent to stay in its lane. Merging still scores below zero.

For a hands-on check, open explorer.html from the project folder. Select track 23 at age 2 s and try all three acceleration settings. The middle setting changes the scoring environment while leaving the model's inputs untouched. The final setting changes what the model sees as well.
