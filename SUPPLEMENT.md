# Exploratory follow-up • when the uncertainty assumption changes

Planned during collection of the main study, before looking at model effects. The main analysis plan and its request bodies stay unchanged. The reason for adding this check is that silently changing the evaluation distribution alone cannot reveal whether agents respond to a warning. We also need an observable change in the prompt. This check uses the same scenarios, so it is a within-sample diagnostic, not an independent replication.

Use all 200 tracks and four ages, both models, point and interval only. Forecast means remain fixed. Change only the acceleration support stated in the main instruction, from ±2 to ±4 m/s². In the interval arm also recompute both displayed ranges. Request one action per case. Evaluate both the original decisions (unannounced shift) and new decisions (announced shift) under the same wider distribution. Include fresh observations as a control for prompt sensitivity where the physics has not changed.

For each model and representation measure the change in expected points when informed, and how often the action changes. Compare the interval improvement with the point improvement using paired, whole-track resampling. A positive difference indicates that updating the displayed range helped more than updating the stated bound alone. Also report the absolute scores. A larger change can arise from a worse starting point.

For cases with different, unique maximizing actions under the two priors, report the fraction choosing the new optimum before and after disclosure and the fraction choosing both optima in order. Exclude ties from this subset only. Also check spurious changes on cases where the optimum stays fixed. No item includes an explicit action recommendation. Neither a change of action nor a correct choice proves that a model detected the shift on its own.

Do not exceed the existing USD 1 total cap. The supplement is optional if there is insufficient budget. As in the main study, treat closed-form scores as expectations in the specified simulator, with one generation per prompt.
