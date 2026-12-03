# Portfolio card

**CodeTrust: Security of AI-Generated Code**

When an AI assistant writes web-app code, how often is it both correct and safe, and does rewording the request change that? I built a 50-task Python/Flask benchmark across ten weakness types, with 500 differently worded prompts, and scored every answer automatically: unit tests, a harmless exploit test and Semgrep rules I wrote, all inside a locked-down Docker sandbox. No AI judge. On one free model, gpt-oss-20b, 58% of answers were secure and correct. SQL injection was handled well (98%), but server-side request forgery failed every time (0%). One added sentence asking for security raised the share by 12 points yet cost 9 points of correctness. I also shipped a Streamlit dashboard and a VS Code extension that flags risky patterns.

Live demo: https://codetrust-nuhqnjq5j32f84xbsytthn.streamlit.app/

_Tags: Python, Flask, Docker, Semgrep, Streamlit, TypeScript, statistics._

## Sentence for emailing researchers

CodeTrust is a small, fully automatic testbed for validating LLM-generated code (functional tests, exploit-style security tests and static analysis, with task-level confidence intervals) that asks how far such code can be trusted and how sensitive that is to how the request is phrased, which relates to work on the reliability and validation of AI-generated code in AI for software engineering.
