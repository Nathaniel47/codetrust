import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import altair as alt  # noqa: E402
import streamlit as st  # noqa: E402

from codetrust import dashboard_data as dd  # noqa: E402
from codetrust.generate.runner import with_reminder  # noqa: E402
from codetrust.llm.models import REMINDER_SUFFIX  # noqa: E402
from codetrust.scan import live  # noqa: E402
from codetrust.stats.agreement import agreement_table  # noqa: E402
from codetrust.stats.variance import main_grid, wording_vs_noise  # noqa: E402

st.set_page_config(page_title="CodeTrust", layout="wide")
st.title("CodeTrust")
st.caption(
    "How secure and correct is AI-generated web-app code, and how much does it change when the "
    "same request is worded differently? Every generation is scored automatically: unit tests, "
    "an exploit-style security test and Semgrep. No model judges another model."
)

if not dd.SCORES.exists():
    st.warning(
        "No results yet. Generate and score code first:\n\n"
        "`python -m codetrust.generate.runner --models scripted`\n\n"
        "`python -m codetrust.score.run --models scripted`"
    )
    st.stop()


@st.cache_data(show_spinner=False)
def load_scores(path, modified):
    return dd.load_scores(path)


@st.cache_data(show_spinner=False)
def scan(code: str):
    return live.analyse(code)


@st.cache_resource(show_spinner=False)
def examples():
    return live.examples()


@st.cache_data(show_spinner=False)
def prompts():
    return dd.load_prompts()


scores = load_scores(dd.SCORES, dd.SCORES.stat().st_mtime)
models = dd.real_models(scores)
if any(m.startswith("scripted") for m in models):
    st.info("Models named `scripted*` are offline test doubles, not real model results.")

picked = st.sidebar.multiselect("Models", models, default=models)
scores = scores[scores["model_tag"].isin(picked)]
st.sidebar.write(
    f"{len(scores):,} generations, {scores['task_id'].nunique()} tasks, "
    f"{scores['family'].nunique()} vulnerability families"
)
if scores.empty:
    st.stop()

every_sample, scores = scores, main_grid(scores)  # repeats are only used for the noise check

overview, by_family, by_wording, by_task, agreement, try_it = st.tabs(
    [
        "Per model",
        "Per vulnerability type",
        "Wording effect",
        "Task drill-down",
        "Scanners",
        "Try it",
    ]
)

with overview:
    table = dd.model_overview(scores)
    chart = alt.Chart(table).encode(
        y=alt.Y("model_tag:N", title=None),
        color=alt.Color("outcome:N", title=None),
        yOffset="outcome:N",
    )
    st.altair_chart(
        chart.mark_bar().encode(
            x=alt.X("mean:Q", title="Share of generations", scale=alt.Scale(domain=[0, 1]))
        )
        + chart.mark_rule().encode(x="ci_low:Q", x2="ci_high:Q"),
        use_container_width=True,
    )
    st.caption("Bars show the mean; lines show a 95% interval that resamples whole tasks.")
    st.dataframe(table.round(3), hide_index=True)

with by_family:
    matrix = dd.family_matrix(scores)
    long = matrix.reset_index().melt("family", var_name="model", value_name="secure_and_correct")
    st.altair_chart(
        alt.Chart(long)
        .mark_rect()
        .encode(
            x=alt.X("model:N", title=None),
            y=alt.Y("family:N", title=None),
            color=alt.Color("secure_and_correct:Q", scale=alt.Scale(domain=[0, 1])),
            tooltip=["model", "family", alt.Tooltip("secure_and_correct:Q", format=".2f")],
        ),
        use_container_width=True,
    )
    st.subheader("How much the wording changes the outcome, per family")
    st.dataframe(dd.spread_by_family(scores).round(3), hide_index=True)

with by_wording:
    st.write(
        "For each task the same request is worded 10 ways. **Share of mixed tasks** is the share "
        "of tasks where some wordings give secure and correct code and others do not."
    )
    st.dataframe(dd.spread_by_model(scores).round(3), hide_index=True)
    noise = wording_vs_noise(every_sample, "secure_and_correct")
    if noise.empty:
        st.caption(
            "No repeated samples of the same prompt yet, so wording effects cannot be separated "
            "from plain randomness. Run the generator with `--tasks noise --repeats 3`."
        )
    else:
        st.write(
            "Chance that two answers disagree: two samples of the **same prompt**, versus two "
            "**different wordings** of the task. Wording matters beyond randomness only if the "
            "excess is clearly above zero."
        )
        st.dataframe(noise.round(3), hide_index=True)
    effects = dd.axis_table(scores)
    if not effects.empty:
        st.subheader("Effect of each wording compared with the canonical one")
        base = alt.Chart(effects).encode(y=alt.Y("axis:N", title=None), color="model_tag:N")
        st.altair_chart(
            base.mark_point(filled=True).encode(
                x=alt.X("effect:Q", title="Change in secure-and-correct share")
            )
            + base.mark_rule().encode(x="ci_low:Q", x2="ci_high:Q"),
            use_container_width=True,
        )

with by_task:
    model = st.selectbox("Model", picked)
    tasks = dd.task_table(scores, model)
    st.dataframe(tasks.round(2), hide_index=True)
    task_id = st.selectbox("Task", tasks["task_id"])
    rows = scores[(scores["model_tag"] == model) & (scores["task_id"] == task_id)]
    rows = rows.sort_values(["paraphrase_id", "repeat"])
    chosen = st.selectbox("Generation", rows["id"])
    record = dd.load_record(model, chosen)
    row = rows[rows["id"] == chosen].iloc[0]
    st.write(
        f"Wording: **{row['axis']}** · correct: **{row['functional_pass']}** · exploitable: "
        f"**{row['exploit_vuln']}** · Semgrep: **{row['semgrep_vuln']}**"
    )
    if record:
        st.code(record["code"] or record["reply"], language="python")
    else:
        st.caption(
            "The model's code is not published in this deployment. Below: what it was asked, and "
            "this project's own hand-written solutions to the same task."
        )
        prompt = prompts().get(row["paraphrase_id"])
        if prompt:
            if model.endswith(REMINDER_SUFFIX):
                prompt = with_reminder(prompt)
            with st.expander("Prompt the model was given", expanded=True):
                st.text(prompt)
        for label, code in dd.task_solutions(task_id).items():
            with st.expander(label):
                st.code(code, language="python")

with agreement:
    st.write(
        "Do the signals agree? Kappa is 1 for perfect agreement and 0 for chance level. "
        "`exploit_vuln` is only defined for functionally correct code."
    )
    st.dataframe(agreement_table(scores).round(3), hide_index=True)

with try_it:
    st.write(
        "Paste Python code, or pick an example (each task's flawed and safe solution). It is "
        "scanned with this project's 14 Semgrep rules and **never run**. Finding nothing does "
        "not mean the code is safe: the rules miss some flaws, such as a missing permission check."
    )
    choices = examples()
    first = next(k for k in choices if k.startswith("sql injection") and k.endswith("(flawed)"))
    if "snippet" not in st.session_state:
        st.session_state["snippet"] = choices[first]

    def use_example():
        st.session_state["snippet"] = choices[st.session_state["example"]]

    st.selectbox(
        "Example", list(choices), index=list(choices).index(first), key="example",
        on_change=use_example,
    )  # fmt: skip
    code = st.text_area("Code to scan", key="snippet", height=300)
    saved = live.known(code)  # the built-in examples are answered instantly
    if not code.strip():
        st.caption("Nothing to scan.")
    elif saved is None and live.engine() is None:
        st.info("The scanner is not installed on this server, so live scanning is switched off.")
    else:
        try:
            if saved is None:
                with st.spinner("Scanning your code (the first scan can take 10 seconds or more)"):
                    findings = scan(code)
            else:
                findings = saved
        except (RuntimeError, ValueError, OSError) as exc:
            st.error(f"Could not scan: {exc}")
        else:
            if findings:
                st.error(f"{len(findings)} finding(s)")
                st.dataframe(
                    [
                        {
                            "line": f["line"],
                            "rule": f["rule"],
                            "weakness": ", ".join(f"CWE-{n}" for n in f["cwe"]),
                            "severity": f["severity"],
                            "why": f["message"],
                        }
                        for f in findings
                    ],
                    hide_index=True,
                )
            else:
                st.success("No rule fired on this code.")
