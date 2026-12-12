# Late renewal prediction

**Will a newly queued renewal finish after expiry?** Use this experiment to evaluate a review queue. The service leaves all enforcement and operational decisions to the reviewer.

## Feature contract

| Input at decision time | Definition |
| --- | --- |
| `days_to_expiry` | Remaining days at intake |
| `open_tickets` | Owner backlog at intake |
| `deployments` | Services using this certificate |
| `prior_lead_days` | Previous renewal duration in days |

Each JSON record contains a unique event `id`, an observation date `observed`, the date the outcome became available `known`, the feature object `x` and a binary outcome `y` (1 for yes, 0 for no). Use ISO calendar dates. Only include values available when the forecast would have been made.

## Evaluation design

1. Sort by observation date. Reserve the last fifth for a future-period test, keeping dates together.
2. Exclude training labels unavailable before the cutoff. In the synthetic run 60 rows are excluded. No test outcomes affect scaling or fitting.
3. Standardize with training statistics. Fit L2-regularized logistic regression with 100 full-batch gradient steps, learning rate 0.35 and penalty 0.015 on slopes.
4. Compare probability error with the constant training prevalence. Rank the test set by probability and assess the top fifth. The candidate uses this same frozen training fit.

### Synthetic holdout · 2025-04-25 onward

| Training | Test | Event rate | Baseline Brier | Model Brier | Precision at 24 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 420 | 120 | 48.3% | 0.2998 | 0.2061 | 83.3% |

### Calibration by nonempty probability band

| Examples | Mean predicted | Observed |
| ---: | ---: | ---: |
| 51 | 9.5% | 21.6% |
| 24 | 28.7% | 45.8% |
| 22 | 49.0% | 72.7% |
| 20 | 68.1% | 90.0% |
| 3 | 87.0% | 66.7% |

Compare predicted and observed rates before interpreting a score as a probability. The simulator deliberately increases the event rate during the final period. The labels come from a stochastic logistic process with the same features the model sees. A good score is expected here. Real deployment needs independent labels, cohort checks, operational cost estimates and a new prospective evaluation.

Lead times and team capacity vary by owner. Keep the actual completion date out of training features. Reconcile deployment status independently.

## Reproduce

```sh
python3 forecast.py --example > history.json
python3 forecast.py history.json --score '{"days_to_expiry":30,"open_tickets":20,"deployments":6,"prior_lead_days":15}'
python3 -m unittest test_forecast
```

The prediction includes signed log-odds contributions. Add the intercept and terms, then apply the sigmoid to recover the estimate. Contributions describe the model, not causation. Each run fits from scratch. The CLI accepts 100–10,000 events and requires at least 50 mature training labels spanning both outcomes.

[Estimator](forecast.py) · [Full results](evaluation.json) · [Reproduction tests](test_forecast.py)
