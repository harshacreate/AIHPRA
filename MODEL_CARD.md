# Evidence-budget policy model card

## Intended use

This offline research policy selects among recorded synthetic observations for one scoped claim. It can support, refute or abstain. It does not generate text, collect data or control a live system.

## Method

A finite-horizon policy estimates claim support from training cases with matching observation histories. It applies Beta smoothing and falls back to pooled histories when regime-specific samples are sparse. It compares estimated losses of stopping and querying within a cost budget. Conflicting observed signs prevent a decisive action. The score is a smoothed conditional frequency and has no guaranteed calibration.

## Evaluation

The default budget is 5 and the confidence threshold is 0.90. On the 200-case held-out split, adaptive coverage was 94 percent with one wrong decision. A trained static order reached 98.5 percent coverage with zero wrong decisions. The adaptive policy had higher weighted loss. See benchmarks/evidence-budget-v1/results.json for metrics and sensitivity results.

## Limitations

Results are synthetic, the family count is small and source costs are assumed. The policy is not validated on independent deployments. It must not be used as an autonomous security decision maker. It is separate from the studio's existing assessment workflow.
