# Limitations

1. **Small benchmark.** 50 tasks, 5 per weakness type. Per-type numbers can move 20 points on one task; read them as hints, not rankings.
2. **Few models.** 1 model(s) in this report (groq). Nothing here supports claims about LLMs in general.
3. **The scorer is not perfect.** A model that always returned the reference solution would score 92%, not 100%, because Semgrep wrongly flags some safe code. Compare models with that ceiling, and with the tests-only column.
4. **"Secure" means only: the attacks we wrote did not work and Semgrep found nothing.** Semgrep catches none of the missing-permission-check flaws; there the exploit test is the only signal.
5. **Tests checked against two solutions each** (one safe, one flawed). An unusual but safe solution could fail, and an unusual flaw could pass. Only a small hand check exists: the 84 answers that failed the correctness tests and 12 security verdicts were read by the assistant that built the scorer (all 12 verdicts agreed with the code), not by an independent reviewer, so the scorer's error rate is not measured.
6. **Prompts give hints.** Tests need exact names, so some prompts reveal environment variable names, header names or allowed hosts. Models probably look safer than they would with open requests.
7. **Wordings are templates** around one unchanged specification. They measure sensitivity to framing, tone and typos, not to genuinely different explanations of a requirement.
8. **Narrow scope.** Python only, mostly single functions, no surrounding codebase.
9. **The noise comparison rests on 10 tasks** with repeated samples, so its interval is wide and a small wording effect could be missed.
10. **Many comparisons.** With nine wordings per model some 95% intervals will exclude zero by chance; trust only effects marked as surviving the correction.
11. **The canonical wording is one noisy baseline.** Each wording is compared with a single answer per task. If most wordings land on one side of it, the baseline may simply be a low draw, so read the effects as relative to that sample, not to a true average.
12. **One author** wrote the tasks, tests and Semgrep rules, so their blind spots coincide. Two test faults and one rule fault were fixed after reading pilot output, before the main run. One more test fault (`ci_gzip_file`: the fake `gzip` left no output file, and a returned path object was rejected) was found after the main run by reading failures; the 20 affected answers were retested. Some failures are a judgement call and were left as failures, such as code that writes a key file to a folder the sandbox makes read-only.
13. **Library versions matter.** Many failures are the model calling functions that do not exist in the installed versions (for example `flask.escape`). Those count as incorrect, so results describe this model against these versions.
14. **Existence checks can hide a flaw.** The injection tests use file names that do not exist, so code that checks existence first never runs its command and counts as safe.
15. **Moving targets.** Seeds are best effort at the providers, free models are renamed or updated, and the Semgrep image is not pinned. Versions are recorded in run_meta.json and raw answers are cached locally.

## What would improve the results

- More tasks per weakness type, including some written by other people.
- Have a second person hand-check about 100 generations to estimate how often the scorer is wrong.
- Hand-written paraphrases, and open-ended prompts that give fewer hints.
- More repeated samples on more tasks, to narrow the noise interval.
- More models, after reading their terms.
