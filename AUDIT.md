# Post hoc response check

The main Gemini raw condition returned MERGE for all 800 cases. Other conditions and the second model also displayed strong action preferences. To check the interface, sample 24 of the 200 tracks using Python random seed 7164. Keep all four ages and four representations for both models. Collect two diagnostic conditions in random order within a track.

- **Repeat** issues the original request body again, bypassing the local response cache for this diagnostic only.
- **Reversed** changes only the structured output enum from MERGE, WAIT, KEEP to KEEP, WAIT, MERGE. The instructions, observation and model parameters remain fixed.

Compare decisions to the original and to one another. Report frequencies and paired score changes descriptively. No selection based on a response and no substitution into the main study. A repeat request may hit upstream caching. The check cannot distinguish all model effects from serving behavior or establish a causal mechanism.
