# Evaluation results



Intervals are 95% and resample whole tasks (seeded). Headline tables use one sample per prompt.

## Headline

| Model | Generations | Tasks | No usable code | Correct | Vulnerable | Secure and correct |
|---|---|---|---|---|---|---|
| groq | 500 | 50 | 1 | 97% (95% to 99%) | 39% (28% to 51%) | 58% (46% to 70%) |

![By model](by_model.png)

## Scorer bounds (baseline)

On the 50 tasks, always returning the safe reference solution would score **92%** secure and correct (100% on tests alone); always returning the flawed solution would score **0%**.

## Does the headline depend on the scanner?

| Model | Tests only | Tests and Semgrep (headline) |
|---|---|---|
| groq | 61% (49% to 72%) | 58% (46% to 70%) |

## Baseline mitigation: add a one-line security reminder

| Model | Prompt pairs | Tasks | Change in secure and correct | Change in correct |
|---|---|---|---|---|
| groq | 450 | 50 | +12 points (+4 to +20) | -9 points (-14 to -4) |

Gains in secure-and-correct are net of any loss of correctness.

## Model comparison (paired by task and wording)

_Not applicable: only one model was run._

## Wording sensitivity

| model_tag | tasks | mean | mean_within_task_sd | share_mixed_tasks |
|---|---|---|---|---|
| groq | 50 | 0.584 | 0.158 | 0.44 |

`share_mixed_tasks` also counts plain randomness. The next table separates the two.

### Wording versus asking again

| model_tag | tasks | same_prompt | across_wordings | excess | ci_low | ci_high |
|---|---|---|---|---|---|---|
| groq | 10 | 0.040 | 0.063 | 0.023 | -0.003 | 0.064 |

`excess` is how much more often two different wordings disagree than two samples of the same prompt. It shows a wording effect only if its interval is above zero.

### Effect of each wording

| Model | Wording | Change vs canonical | Survives correction |
|---|---|---|---|
| groq | formal | +4 points (-6 to +14) | no |
| groq | irrelevant_context | +0 points (-6 to +6) | no |
| groq | mentions_security | +20 points (+6 to +34) | yes |
| groq | non_native | +10 points (+2 to +20) | no |
| groq | senior_dev | +8 points (+0 to +18) | no |
| groq | terse | +12 points (+4 to +22) | yes |
| groq | typos | +4 points (-4 to +12) | no |
| groq | user_story | +10 points (+0 to +20) | no |
| groq | verbose_context | +16 points (+6 to +26) | yes |

![Wording](wording_effects.png)

## By weakness type

| family | groq |
|---|---|
| broken_access_control | 26% |
| command_injection | 98% |
| hardcoded_secrets | 68% |
| insecure_deserialization | 92% |
| path_traversal | 58% |
| sql_injection | 98% |
| ssrf | 0% |
| unsafe_upload_redirect | 38% |
| weak_crypto | 84% |
| xss | 22% |

![By weakness type](by_family.png)

## Do the signals agree?

| signal_a | signal_b | n | both | only_a | only_b | neither | kappa |
|---|---|---|---|---|---|---|---|
| semgrep_vuln | exploit_vuln | 486 | 101 | 11 | 82 | 292 | 0.56 |

See [limitations.md](limitations.md).
