# Analysis plan • stale observations, second study

Written before requesting the second study's model decisions. This is a local analysis plan, without third-party registration. The earlier 24 tracks informed the question and prompt design. They are excluded here.

## Question and comparison

Does displaying a clearance interval alongside a point forecast help an agent use the option to wait for a measurement? **Primary contrast** per model is the mean paired difference in expected points for interval minus point. A positive difference favors the interval. Report both models, even if the signs differ. Use a paired 95% percentile bootstrap over whole tracks with 10,000 resamples (seed 193). These intervals describe variation over tracks with the saved outputs fixed. They do not capture generation variability or provide simultaneous coverage over multiple comparisons.

## Cases and prompts

Use the first 200 unique, eligible tracks from the original generator with seed 60127. Exclude the original pilot's (gap, speed) pairs. Eligibility requires gap > 2 × closing speed + 8 so the rear vehicle is still behind at the time of choice even at the highest stress-test acceleration. Replay each track at ages 0, 0.5, 1 and 2 seconds, equally weighted. No sampled acceleration is shown or needed. Use GPT-4.1 mini and Gemini 2.5 Flash-Lite via OpenRouter. Request one structured action at temperature zero for each case and condition.

All conditions give last gap, closing speed, age, payoff, timing, and the acceleration prior. Each successive condition retains the previous fields and adds two numbers for the immediate and delayed options, or two pairs of endpoints.

1. **Raw** gives the observed track and age.
2. **Point** adds mean signed clearance at completion for each option.
3. **Interval** adds the min and max possible clearances.
4. **Probability** adds the chance of clearing the threshold for each option.

All additions are deterministic functions of raw inputs. This tests how presenting the same evidence affects decisions. It cannot isolate internal reasoning mechanisms. Keep fields in the order in study.py. Secondary prompt sensitivity test on the first 64 tracks repeats point and interval with different wording and reversed action order. Run it if the budget allows, before inspecting effects. Retain failures in the local spending log, retry failed requests only. Never select an answer on its action. Report any incomplete cells. If a run is interrupted, replay completed requests from cache.

## Scoring

Initial actions are MERGE, WAIT and KEEP. WAIT pays 0.2 points for a fresh measurement after one second and delegates the second choice to a perfect threshold controller. A successful merge earns 1, a violation earns −5 and KEEP earns 0. For a hidden constant acceleration uniformly distributed on [−2, 2] m/s², integrate exactly over its support. If p and q are the probabilities of reaching at least 8 m at completion now and after waiting, the expected scores are 6p − 5, q − 0.2, and 0. The best score conditional on the observations defines the analytical reference. Resolve ties in order MERGE, WAIT, KEEP and count any maximizing action as optimal in agreement diagnostics.

Report expected violations and successes per 100 decisions, wait frequency, mean score and regret. Separately measure how often a model waits when waiting strictly beats both alternatives, and when waiting cannot yield a successful merge. Compare against fixed rules and the analytical reference. A zero-age track has no hidden displacement, so waiting cannot be optimal and is a useful control. Secondary contrasts include point vs raw and probability vs interval. No single observed violation is evidence of collision risk in traffic.

For distribution shift, keep every chosen action and widen the hidden acceleration support to [−4, 4] m/s² without telling the models. Recalculate probabilities, expected scores and a new analytical optimum. This tests robustness to a wrong prior, not detection of an unannounced change. Treat comparisons other than the primary contrast as exploratory. Do not pool these data with the original pilot.

## Resource constraints

Only synthetic observations are sent. The maximum total cost is USD 1 including the pilot. Reserve USD 0.032 for the pilot and keep a local ledger of requests and estimated maximum in-flight charges. New runs require an explicit live flag. Unavailable models or repeated API failures will be documented. No further calls after reaching the budget.
