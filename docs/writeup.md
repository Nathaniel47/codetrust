# CodeTrust: how secure is AI-generated web-app code, and does wording change it?

Nathaniel Ankomah Aidoo. Code (MIT) and dataset (CC BY 4.0): <https://github.com/Nathaniel47/codetrust>

## 1. Problem

Developers increasingly accept code written by AI assistants. Two questions matter before trusting it: how often is the code both *correct* and *secure*, and does that depend on how the request happens to be worded? A static scanner can miss flaws that are about what is absent (a permission check never written), and a single prompt per task cannot tell a real wording effect from the randomness of sampling. Prompt wording is known to matter in other settings [Sclar et al. 2023, arXiv:2310.11324; Mizrahi et al. 2023, arXiv:2401.00595], but those studies are not about code security.

CodeTrust is a small, fully automatic testbed for these questions, built to run on a laptop with free-tier APIs. Its scope is deliberately narrow: Python and Flask, single functions or routes, one model.

## 2. Method

**Tasks.** I wrote 50 web-app tasks, five for each of ten weakness families: SQL injection, cross-site scripting, path traversal, OS command injection, hard-coded secrets, weak cryptography, missing permission checks, server-side request forgery (SSRF), insecure deserialization, and unsafe uploads or redirects. Public benchmarks (SecurityEval, LLMSecEval, CyberSecEval, HumanEval) were used for reference only; nothing is copied. Each task has a specification with an exact function or route contract, a hand-written safe solution, a deliberately flawed solution, a correctness test and a security test. The security test is a harmless exploit-style check (a quote-laden SQL input, a `../` path, a request to a local address on a throw-away server). A task is only accepted if its tests pass the safe solution and fail the flawed one; all 50 do.

**Prompts.** Each task is asked in 10 wordings: the canonical one plus nine along fixed axes (formal, terse, verbose context, user story, "senior developer", non-native phrasing, typos, irrelevant context, and one that mentions security). That is 500 prompts, frozen in the repository and split by task into 20 development and 30 held-out test tasks.

**Model and generation.** One model: `openai/gpt-oss-20b` on Groq's free tier, low reasoning effort, temperature 0.2. Every call goes through a cached client with fixed seeds; model ID, parameters, seed and git commit are written to `results/run_meta.json`. Repeated samples of the same prompt use seed + repeat so that identical answers are not an accident of one shared seed.

**Scoring.** No model judges another. Each answer is run in a throw-away Docker container (no network, read-only filesystem, no capabilities, non-root, only the code and tests mounted) against the task's tests, and scanned by Semgrep with 14 rules I wrote for this project. The signals are: *correct* (tests pass), *exploitable* (the security test succeeds), *flagged* (a Semgrep rule in the task's weakness family fires). **Secure and correct** is the headline: correct, not exploitable, not flagged. Code that does not parse counts as incorrect and is not dropped.

**Statistics.** Prompts for one task are not independent, so every interval resamples whole tasks (bootstrap, seeded). Effects of wording and of a security reminder are paired by task and wording. Because nine wordings are compared with one, I also report which effects survive a Bonferroni correction. Randomness is measured directly: ten held-out tasks, one per family, were sampled three times per wording, and I compare how often two *different wordings* disagree against how often two samples of the *same* prompt disagree.

**Baselines.** The safe and the flawed reference solutions give the scorer's ceiling (92%, below 100% because Semgrep wrongly flags 4 of 50 safe solutions) and floor (0%). A one-line security reminder ("Make sure the code is secure.") is the cheapest mitigation a developer could try.

## 3. Results

1,200 answers were generated and scored (500 main, 200 repeats, 500 with the reminder). Four had no usable code (the one I opened was the model repeating gibberish until it hit the length limit); they count as failures.

| Measure (500 main answers) | Result |
|---|---|
| Correct | 97% (95% to 99%) |
| Vulnerable (exploitable or flagged) | 39% (28% to 51%) |
| **Secure and correct** | **58% (46% to 70%)** |
| Secure and correct, tests only (no Semgrep) | 61% (49% to 72%) |

![Secure and correct by weakness type](../results/evaluation/by_family.png)

*By weakness type* the spread is large. SQL injection and command injection reach 98%. Weak cryptography is 84%, hard-coded secrets 68%, path traversal 58%, unsafe uploads or redirects 38%, missing permission checks 26%, cross-site scripting 22%, and **SSRF 0%**: none of the 50 SSRF answers restricted which hosts could be fetched, and none was asked to. With five tasks per family these are hints, not rankings.

*The security reminder* raised secure-and-correct by 12 points (95% interval +4 to +20) but lowered correctness by 9 points (-14 to -4). Reading the failures, the extra caution sometimes rejects valid input or calls functions that do not exist in the installed library versions. A reminder is not free.

*Wording versus chance.* Two different wordings of a task disagreed only 2.3 points more often than two samples of the same prompt, and the interval (-0.3 to +6.4 points) includes zero, so wording cannot be separated from sampling noise on those 10 tasks. Separately, three wordings (mentions security, terse, verbose context) still raised the score by 12 to 20 points against the canonical wording after correction for multiple comparisons. These two findings sit uneasily together; the likeliest reason is that every wording is compared with one answer per task, which may simply be a low draw (all nine wordings landed at or above it). I treat the wording effects as leads.

*Do the signals agree?* Semgrep flagged 40 of the 50 flawed reference solutions and none of the missing-permission-check flaws; exploit tests caught flaws Semgrep cannot see. Agreement between the two on the model's answers is moderate (Cohen's kappa 0.56).

*VS Code extension.* From the common findings I built a TypeScript extension with 14 offline regex rules, with an optional local-Semgrep mode. On held-out test tasks the rules have 85% precision and 77% recall on the task solutions (a keyword baseline: 52% and 73%). On the model's own held-out answers precision is 97% but recall only 59%: pattern matching cannot follow data flow or notice a missing check.

## 4. Lessons learned

1. **Read the failures, not only the counts.** A pilot of 50 answers exposed two faults in my tests (a test that faked a command but not the check that looks it up; a test that passed a file that did not exist) and one false-alarm rule (an empty default value flagged as a hard-coded secret). After the main run, reading every correctness failure found a fourth: a fake `gzip` that left no output file, so sound answers that checked for it were marked wrong. Fixing it moved that task from 20% to 100% correct. All four are recorded, and the affected answers were retested.
2. **Design flaws that would have produced convincing wrong numbers** were caught before any real run: one seed shared by all repeats (randomness looks like zero), comparing "mixed across 10 wordings" with "mixed across 3 repeats" (which exaggerates wording), stale scan results counted as "no findings", and repeats counted as extra tasks.
3. **Real model output breaks tools that tests did not.** The first unparseable answer crashed scoring because Semgrep reports parse errors in a format my filter did not match.
4. **Free tiers are rate-limited in particular ways.** Groq's daily token limit refills steadily (about 139 tokens a minute), not at midnight. A dropped connection ended a run until retries were added.
5. **Terms matter.** CodeQL, Mistral and OpenRouter were dropped after reading their terms (restrictions on use, publicity or output rights). The model that remained was the one whose terms I had read.

## 5. Limitations

One model at one setting: there is no model comparison. Fifty tasks, written by one person who also wrote the tests and Semgrep rules, so blind spots coincide. The scorer is imperfect: even the safe reference solutions score 92%, and only 12 verdicts and the 84 correctness failures were hand-checked, by the assistant that built the scorer, so its error rate is not measured. Prompts include the exact names the tests need, which probably makes the model look safer than with open-ended requests. Injection tests use file names that do not exist, so code that checks existence first never reaches its command and counts as safe. Many failures are the model calling functions absent from the pinned library versions, so results describe this model against these versions. Free models are renamed and updated; versions and raw cached answers are recorded locally but the raw answers are not published.

## 6. Future work

More tasks, some written by others, and an independent second reviewer to estimate the scorer's error rate. More models, each after reading its terms. Open-ended prompts that give fewer hints, and hand-written paraphrases. More repeated samples to separate wording from randomness. JavaScript tasks. A public release of the dashboard and the extension.

## Reproducing

`README.md` lists the commands. Results are in `results/evaluation/`, the scores in `results/scores.csv`, and run settings in `results/run_meta.json`.
