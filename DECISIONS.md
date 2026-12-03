# DECISIONS.md

A log of choices made without asking, newest first. Each entry: **Decision**, **Options**,
**Reasoning**, **How to reverse**. No secrets or personal data here.

<!-- Template
## YYYY-MM-DD: short title
- **Decision:**
- **Options:** 1) ... 2) ... 3) ...
- **Reasoning:**
- **How to reverse:**
-->

## 2026-12-03: The 1,200 raw model answers stay unpublished for now
- **Decision:** Keep the raw answers out of the repo. Tasks, prompts, tests, rules and per-answer scores are published; the write-up, README and blog post already say the answers are not.
- **Options:** 1) Publish all 1,200. 2) Publish a small sample (for example the SSRF answers). 3) Publish none for now.
- **Reasoning:** Not needed to reproduce or check the results. Generated code may carry other people's licences and the provider's terms on sharing outputs were not checked for this purpose. The owner chose option 3.
- **How to reverse:** Read the provider's terms, add the answers (or a sample) under `results/`, then update the sentences in `README.md`, `docs/writeup.md` and the blog post that say they are unpublished.

## 2026-12-03: Removed an unsupported claim about other benchmarks from the write-up
- **Decision:** The problem section of `docs/writeup.md` said existing security benchmarks "mostly check code with static scanners alone, and many report one prompt per task". The abstracts I later read (LLMSecEval, CyberSecEval) do not support that, so it now says only what is true of this project and cites two papers on prompt sensitivity, noting they are not about code security.
- **Options:** 1) Leave it. 2) Hedge it. 3) Replace it with claims the sources support.
- **Reasoning:** I wrote the sentence from general impression, not from the papers; a reader who knows those benchmarks would catch it.
- **How to reverse:** Restore the previous sentence with `git revert`.

## 2026-12-03: The demo GIF is stitched from screenshots of the live app
- **Decision:** `docs/demo.gif` is four captioned screenshots (results, flawed example, safe example, pasted snippet), 3.2 s each, about 220 KB.
- **Options:** 1) Screen-record with the Chrome extension's GIF tool (the owner's Chrome would not render for my tools). 2) Stitch screenshots from the built-in browser. 3) Ask the owner to record one.
- **Reasoning:** Option 2 works now, is small, and shows the real deployed app. A smoother recording can replace it later.
- **How to reverse:** Replace `docs/demo.gif`; the README link stays the same.

## 2026-12-03: Demo deployed by the owner; I verified it rather than driving the browser
- **Decision:** The owner clicked through Streamlit Community Cloud; I checked the live app in the built-in browser and added the link to the README and portfolio card.
- **Options:** 1) Drive the owner's Chrome. 2) Owner clicks, I verify. 3) Skip verification.
- **Reasoning:** Chrome's tabs would not render for my tools (twice), and a public page needs no sign-in to check. Verification caught nothing wrong but confirmed hosted Semgrep works.
- **How to reverse:** Delete the app in Streamlit's dashboard and restore the README placeholder. URL: https://codetrust-nuhqnjq5j32f84xbsytthn.streamlit.app/

## 2026-12-03: Claims in the README and write-up are limited to what I checked in the data
- **Decision:** Before publishing, I re-checked specific claims against the data and corrected two: SSRF answers "use a plain `requests.get`" became "none limited which hosts may be fetched" (verified: 0 of 50 had any host or address logic), and "three" fixed faults became four.
- **Options:** 1) Keep the punchier wording. 2) Hedge everything. 3) Verify each concrete claim and state only what holds.
- **Reasoning:** The README is what a reader or professor sees first; an overstated claim costs more than a plainer sentence.
- **How to reverse:** Edit the sentences in `README.md`, `docs/writeup.md` and `LEARNING.md`.

## 2026-12-03: Researcher sentence names no specific papers or people
- **Decision:** The sentence in `PORTFOLIO.md` describes the field in general terms (reliability and validation of AI-generated code) and cites nothing.
- **Options:** 1) Cite named papers from the listed groups. 2) Name the groups. 3) Stay general.
- **Reasoning:** I cannot verify what those groups have published from here, and a wrong citation in a cold email does harm. The user can add specifics.
- **How to reverse:** Replace the sentence; add citations after reading the papers.

## 2026-12-03: Write-up is Markdown in `docs/`, about 1,500 words
- **Decision:** `docs/writeup.md`, readable on GitHub, with the charts linked from `results/evaluation/`.
- **Options:** 1) Markdown. 2) PDF or Word. 3) A LaTeX paper.
- **Reasoning:** Step 8 asks for 2 to 4 pages in `docs/`; Markdown stays in sync with the repo and renders without tools. Export to PDF later if wanted.
- **How to reverse:** Convert with any Markdown-to-PDF tool.

## 2026-12-03: README leaves the live-demo link and GIF as placeholders
- **Decision:** The demo link says "not deployed yet" and a comment marks the GIF slot.
- **Options:** 1) Invent or guess a URL. 2) Deploy it (needs the owner's GitHub sign-in at Streamlit). 3) Placeholder plus pointer to `DEPLOY.md`.
- **Reasoning:** A guessed link would be wrong, and deploying needs the owner's login.
- **How to reverse:** Put the real URL in the README once deployed.

## 2026-12-03: Built-in "Try it" examples answered from saved findings
- **Decision:** `results/example_scans.json` holds Semgrep findings for the 100 built-in examples; only pasted code is scanned live.
- **Options:** 1) Scan everything live (about 16 s each in a clean container). 2) Save findings for the fixed examples. 3) Drop the live scanner.
- **Reasoning:** One-click examples must feel instant; the saved findings match the known-answer validation (40 caught plus 4 false alarms), and a test keeps them in step.
- **How to reverse:** Delete the file; `live.known` then returns nothing and every scan is live. Rebuild with `python -m codetrust.scan.live`.

## 2026-12-03: Demo hosted on Streamlit Community Cloud
- **Decision:** Streamlit Community Cloud, with `dashboard/requirements.txt` beside the app.
- **Options:** 1) Streamlit Community Cloud. 2) Hugging Face Spaces (needs a Dockerfile for Semgrep). 3) Render or Vercel (web-server oriented).
- **Reasoning:** The dashboard is already Streamlit and the repo is public on GitHub; no extra code, no sign-up for visitors. Trade-off: free apps sleep when idle.
- **How to reverse:** Add a Dockerfile and deploy to Spaces; the app code does not change.

## 2026-12-03: Fixed the `ci_gzip_file` test after the main run
- **Decision:** The fake `gzip` now leaves its output file, and the test compares the returned path as text; the 20 affected answers were retested.
- **Options:** 1) Leave it, since sound answers were marked wrong. 2) Fix the test and retest only that task. 3) Fix the test and rerun everything.
- **Reasoning:** No model output changes, so retesting one task is enough; leaving it would understate the model. The change is disclosed in the limitations.
- **How to reverse:** Revert `data/tasks/ci_gzip_file/test_correct.py` and `codetrust/tasks/testkit.py`, delete that task's rows in `results/test_results/*.jsonl` and rescore.
