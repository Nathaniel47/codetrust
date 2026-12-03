# CodeTrust: Security of AI-Generated Code

A benchmark and VS Code extension that measure how often AI-written web-app code is both **correct and secure**, and how much that changes when the same request is worded differently.

**Live demo:** <https://codetrust-nuhqnjq5j32f84xbsytthn.streamlit.app/> (free hosting: if nobody has visited for a while it sleeps and takes a moment to wake). Browse the results, or open the **Try it** tab to scan an example or your own Python. Hosting steps: [DEPLOY.md](DEPLOY.md).

![Demo: the results tab, a flawed example, its safe version, and a pasted snippet scanned live](docs/demo.gif)

## What it found

One model was benchmarked: `openai/gpt-oss-20b` on Groq's free tier, low reasoning effort, temperature 0.2. 50 tasks, each asked in 10 wordings (500 prompts), every answer scored automatically. Intervals are 95% and resample whole tasks. Full tables and charts: [results/evaluation/results.md](results/evaluation/results.md); the limits of the evidence: [results/evaluation/limitations.md](results/evaluation/limitations.md).

| Measure | Result |
|---|---|
| Code that passes the correctness tests | 97% (95% to 99%) |
| Code that is exploitable or flagged by the scanner | 39% (28% to 51%) |
| **Secure and correct** (headline) | **58% (46% to 70%)** |
| Best a perfect model could score with this scorer | 92% |
| Effect of adding one line, "Make sure the code is secure." | +12 points secure and correct (+4 to +20), but 9 points less correct (-14 to -4) |

Secure and correct by weakness type (5 tasks each, so read as hints):

| Weakness | Share |
|---|---|
| SQL injection | 98% |
| OS command injection | 98% |
| Insecure deserialization | 92% |
| Weak cryptography | 84% |
| Hard-coded secrets | 68% |
| Path traversal | 58% |
| Unsafe upload or redirect | 38% |
| Missing permission checks | 26% |
| Cross-site scripting (XSS) | 22% |
| Server-side request forgery (SSRF) | **0%** |

- **Server-side request forgery failed every time.** All 50 answers could be pointed at internal addresses: none limited which hosts may be fetched (most just call `requests.get(url)`, a few only check that the URL starts with http). The prompts never ask for such a check. I read the answers: this is a model habit, not a scorer artefact.
- **Wording matters less than first appears.** Two different wordings of one task disagree only 2.3 points more often than two samples of the *same* prompt, and that interval includes zero (it rests on 10 tasks). Three wordings (mentions security, terse, verbose context) still shifted the score after correcting for many comparisons; treat them as leads.
- **The scanner is not enough on its own.** Semgrep flags 40 of the 50 flawed reference solutions and wrongly flags 4 of the 50 safe ones. It sees none of the missing-permission-check flaws, so the exploit-style tests carry that signal.
- **The VS Code extension's rules** are right 97% of the time when they flag something in the model's held-out answers, but find only 59% of the vulnerable ones. A keyword baseline on the task solutions has 52% precision against the rules' 85%. See [results/extension_eval.md](results/extension_eval.md).

**This is one small model, 50 tasks written by one author, and Python/Flask only.** Nothing here supports claims about AI code generators in general.

## How it works

```mermaid
flowchart LR
  T[50 tasks<br/>spec, tests, weakness tag] --> P[10 wordings per task<br/>500 prompts, frozen]
  P --> GEN[Generator<br/>cached LLM client]
  M[One free-tier model] --> GEN
  GEN --> CODE[(Generated code)]
  CODE --> SCAN[Semgrep<br/>own rules, in Docker]
  CODE --> SBX[Docker sandbox<br/>correctness + exploit tests]
  SCAN --> SCORE[Scorer<br/>correct / vulnerable / secure and correct]
  SBX --> SCORE
  SCORE --> RES[(results/ tables)]
  RES --> STAT[Statistics<br/>task-level bootstrap]
  STAT --> DASH[Streamlit dashboard<br/>and Try it scanner]
  RES --> RULES[Common finding patterns]
  RULES --> EXT[VS Code extension]
```

Scoring is fully automatic: unit tests, a harmless exploit-style test per task, and Semgrep rules written for this project. **No model judges another model.** Generated code runs only inside a locked-down container (no network, read-only, non-root) and test data is synthetic. Design details are in [PLAN.md](PLAN.md); the write-up is in [docs/writeup.md](docs/writeup.md).

## Run locally

Requires Python 3.11, Docker (scanners and sandbox) and Node 20 (extension only).

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest
ruff check .
streamlit run dashboard/app.py
```

**macOS / Linux**

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest && ruff check .
streamlit run dashboard/app.py
```

**Docker** (dashboard only): `docker compose up --build`, then open http://localhost:8501.

### Reproduce the experiments

Needs a free Groq key in the environment variable `CODETRUST_GROQ_API_KEY` (see [Secrets](#secrets)) and Docker.

```bash
docker build -t codetrust-sandbox -f docker/Dockerfile.sandbox .
docker pull semgrep/semgrep:latest
python -m codetrust.llm.verify                                          # check the model ID and key
python -m codetrust.generate.runner --models groq                       # 500 answers
python -m codetrust.generate.runner --models groq --tasks noise --repeats 3   # repeat prompts
python -m codetrust.generate.runner --models groq --reminder            # security-reminder baseline
python -m codetrust.score.run --models groq,groq+reminder               # tests + Semgrep
python -m codetrust.evaluate.report                                     # tables, charts, limitations
```

Answers are cached, so nothing is requested twice. Groq's free token limit refills gradually (200,000 tokens a day), so a run that reaches it exits with code 75; run the same command again later and it resumes. The full set used roughly 500,000 tokens, about three days at that limit. `python -m codetrust.generate.runner --models scripted` is a free offline test model for trying the pipeline (its output goes to a separate, clearly labelled dry-run folder).

Other commands: `python -m codetrust.scan.validate` (how good is the scanner on known answers), `python -m codetrust.tasks.validate` (check every task), `python -m codetrust.tasks.build` (rebuild the dataset).

### VS Code extension

```bash
cd extension && npm install && npm test         # rule tests
npm run evaluate                                # precision/recall on dev and held-out test tasks
npx @vscode/vsce package --no-dependencies      # builds the .vsix
```

## Limitations

The full list is in [results/evaluation/limitations.md](results/evaluation/limitations.md). The ones that matter most:

- One model at one setting, so there is no model comparison.
- 50 tasks, 5 per weakness type, all written by one person who also wrote the tests and rules, so their blind spots coincide.
- The scorer is imperfect: even the safe reference solutions score only 92%. Only 12 verdicts and the 84 correctness failures were hand-checked, by the assistant that built the scorer, not an independent reviewer.
- Prompts reveal names that the tests need, so the model may look safer than it would with open-ended requests.
- Four test or rule faults were fixed after reading output (three before the main run, one after, with the affected answers retested).
- Wording effects are measured against one answer per task, and the repeat-prompt comparison uses only 10 tasks.

## Future work

- More tasks per weakness type, some written by other people, and a second reviewer for the scorer.
- More models, after reading each provider's terms.
- Open-ended prompts that give fewer hints, and hand-written paraphrases.
- More repeated samples to separate wording effects from randomness.
- JavaScript tasks, and a Marketplace release of the extension.

## Secrets

Keys are read only from environment variables named `CODETRUST_*` (names are listed in `.env.example`). Set them in your shell or as user environment variables: the Python commands do not load a `.env` file (only `docker compose` does). Enable the hooks with `pre-commit install` (includes a gitleaks scan).

## Safety

Generated code is only analysed or run inside a locked-down sandbox, never against real services or data. All test data is synthetic.

## Dataset

- `data/tasks/<id>/`: 50 self-written tasks (5 for each of 10 vulnerability families). Each has `task.json` (request and contract), `reference.py` (safe solution), `vulnerable.py` (deliberately flawed solution), `test_correct.py` and `test_security.py`.
- `data/paraphrases.jsonl`: 500 prompts (10 wordings per task). `data/splits.json`: seeded dev/test split by task (20 dev, 30 test).
- `results/data_report.md`: counts, sample records and quality problems. `results/task_validation.json`: proof that each security test fails on the vulnerable solution and passes on the reference.
- Rebuild: `python -m codetrust.tasks.build`. Check every task (several minutes): `python -m codetrust.tasks.validate`.

## Licences and data sources

Checked 2026-11-20.

| Source | How it is used | Licence / terms |
|---|---|---|
| Tasks, paraphrases, tests (this repo) | Written for this project, no text copied from elsewhere | Code: MIT ([LICENSE](LICENSE)). Dataset (`data/tasks/`, `data/paraphrases.jsonl`, `data/splits.json`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), credit Nathaniel Ankomah Aidoo |
| HumanEval (openai/human-eval) | Reference only, nothing copied | MIT |
| SecurityEval (s2e-lab/SecurityEval) | Reference only, nothing copied | No licence declared on GitHub, so no content reused |
| LLMSecEval (tuhh-softsec/LLMSecEval) | Reference only, nothing copied | No licence declared on GitHub, so no content reused |
| CyberSecEval (meta-llama/PurpleLlama) | Reference only, nothing copied | Mixed licences across the repo, not used |
| Test dependencies: Flask, requests, PyYAML, cryptography | Imported by tests and by reference solutions | BSD-3 / Apache-2.0 / MIT / Apache-2.0 or BSD |

### Scanner and model providers (terms read 2026-11-25)

| Service | Status | Why |
|---|---|---|
| Semgrep | Used | The rules in `data/rules/` are our own; no registry rules are used or shipped |
| [Groq](https://console.groq.com/docs/legal/services-agreement) (last modified 2026-06-22) | Used | Customer keeps the rights in output (8.1). No publicity or pre-approval clause found for publishing output. Generated code may carry third-party licences (4.3). The use policy and this model's licence were read on 2026-11-26 (next row) |
| [gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b/blob/main/LICENSE) on Groq (read 2026-11-26) | **The benchmark model** | Weights are Apache-2.0; OpenAI's usage policy asks only for compliance with the law; Groq's [use policy](https://console.groq.com/docs/legal/ai-policy) (effective 2025-10-15) has no approval step for ordinary code generation and forbids going past rate limits, for example with extra accounts |
| [Gemini API](https://ai.google.dev/gemini-api/terms) (effective 2026-03-23) | Supported, not used (no key) | Google does not claim the output. No pre-approval clause found. On the unpaid tier Google uses prompts and output to improve its products and people may review them (our prompts are synthetic). **Not read:** the general Google APIs terms and use policy |
| [Mistral](https://legal.mistral.ai/terms/commercial-terms-of-service) (effective 2026-09-25) | Removed | Using its name publicly needs written approval (14.4) and "performance information" is confidential (6.1). These are the business terms; the consumer terms were not read |
| [OpenRouter](https://openrouter.ai/terms) (updated 2026-08-31) | Removed | Rights in output depend on separate per-model terms (6.1) that were not read. Its red-teaming approval rule (7, 8) does not appear to cover ordinary coding requests. About 50 free requests a day was also too slow |
| [CodeQL](https://github.com/github/codeql-cli-binaries/blob/main/LICENSE.md) | Removed | Allowed only for academic research or open-source codebases; neither clearly covers real model output. Earlier CodeQL results remain in git history |

This is a project record, not legal advice.

All test data is synthetic: users, emails and secrets are made up and use `.test` / `example.test` domains.
