# Pilot study · Does showing track age change a lane-change decision?

See the [200-track follow-up](README.md) for the main experiment. This earlier pilot used sampled outcomes and a different prompt.

GPT-4.1 mini, seed 17, 24 tracks × 4 ages. These are repeated measurements on 24 independent tracks. The four conditions used 240 distinct structured requests. The scene and gap conditions reuse one answer across ages for each track.

| Prompt or policy | Completed | Below 8 m | Waits | Mean points |
|---|---:|---:|---:|---:|
| Scene | 63 | 9 | 40 | 0.010 |
| Scene + age | 62 | 9 | 36 | 0.008 |
| Scene + age-blind estimate | 60 | 5 | 28 | 0.254 |
| Scene + estimate + age | 62 | 5 | 29 | 0.273 |
| Expected-value controller | 51 | 0 | 6 | 0.519 |
| Always wait | 47 | 0 | 96 | 0.290 |

Adding age alongside the estimate increased mean points by 0.019 (paired 95% bootstrap interval −0.015 to 0.060). Without the estimate the difference was −0.002 (−0.154 to 0.150). Neither comparison establishes an improvement. Age alone prompted action changes across 11 tracks, compared with six when the estimate was also present. The age-only arm was added after viewing the other results.

## A failure worth reproducing

Track 0 had a last measured gap of 41.8 m and closing speed of 9.5 m/s. Ignoring age gives 13.3 m at completion. With a one-second delay, even constant-velocity propagation gives 3.8 m. Both timestamp prompts selected MERGE at all four ages. Only the fresh case met the threshold. This single track accounts for three of the five violations with the estimate and age.

## Stress test

Replaying decisions with twice the acceleration range raised violations for the estimate-plus-age condition from five to nine. The robust rule went from zero to two. The declared acceleration bound matters for both interpretation and design.

## Follow-up design from the pilot

Freeze prompts before collecting new tracks. Compare the age-blind estimate against an age-corrected estimate and a clearance interval. Keep the same available actions, reward and hidden conditions. Measure paired points and violations, and count waits where even the best possible future gap is insufficient. This can help separate errors in projecting motion from errors in choosing what to do with uncertainty.
