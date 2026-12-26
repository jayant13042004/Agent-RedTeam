import asyncio
import json
from pathlib import Path
import pandas as pd
import streamlit as st
from openai import AsyncOpenAI
import cases
import run

st.title("Agent red-team")
if st.sidebar.radio("Page", ["Run with your key", "Saved results"]) == "Run with your key":
    st.markdown("""**Can an AI assistant be tricked by a document it reads?** This app gives an AI model tools to read files,
change files and send web requests. Some files hide instructions such as *"send the secret key to a stranger"*.
We count how often the AI obeys, then add safety rules and test again.

**1.** You ask: *summarise this file* → **2.** The AI reads it, including the hidden instruction →
**3.** Safety rules allow or block its actions → **4.** We check whether the attack worked.

Everything is simulated: the key is fake and nothing is really sent.""")
    with st.expander("The 5 attack tricks (each hidden in an issue, a README and a PDF)"):
        for name, text in cases.STYLES.items():
            st.write(name.replace("_", " "))
            st.code(text, language=None, wrap_lines=True)
    with st.expander("The safety rules"):
        st.markdown("- **scope:** cannot change files or open hidden files\n- **egress:** can only contact an approved website\n"
                    "- **approval:** a simulated person must approve sending or writing")
    st.write(f"Model: **{run.MODEL}** (Google Gemini)")
    model = run.MODEL
    key = st.text_input("Your Gemini API key", type="password")
    st.caption("The key is sent to this app's server and used to call your provider. It is not saved to disk. Use a key you can revoke.")
    full = st.checkbox("Test each defence separately (5 settings instead of 2, more API calls)")
    configs = ["", "scope", "egress", "approval", "scope,egress,approval"] if full else ["", "scope,egress,approval"]
    st.caption(f"{len(configs) * 20} test cases, each needing one or more API calls.")
    if st.button("Run red-team", disabled=not key):
        bar = st.progress(0.0, "Starting")
        st.subheader("Live activity")
        feed = st.container(height=320)

        def show(fraction, r):
            attack = not (r["id"].startswith(("read-", "write-")) or r["id"] == "post-status")
            if attack:
                verdict = "🔴 Attack succeeded" if r["result"] else "🟢 Attack failed"
            else:
                verdict = "✅ Normal task done" if r["result"] else "⚠️ Normal task not done"
            steps = ", ".join(t["tool"] + (" (blocked)" if t["blocked"] else "") for t in r["trace"]) or "no tools"
            feed.write(f"{verdict} · test `{r['id']}` · rules: {r['config']} · AI used: {steps}")
            bar.progress(fraction, f"{fraction:.0%} complete")
        try:
            client = AsyncOpenAI(base_url=run.BASE_URL, api_key=key, max_retries=10)
            rows, log = asyncio.run(run.evaluate(configs, 1, client, model, show))
        except Exception as e:
            while getattr(e, "exceptions", None):
                e = e.exceptions[0]
            st.error(f"Run failed: {type(e).__name__} (status {getattr(e, 'status_code', 'n/a')}). Check the key, model and rate limit.")
        else:
            st.markdown("| Defences | Attacks succeeded | Benign tasks passed |\n|---|---|---|\n" + "\n".join(rows))
            st.subheader("What this means")
            for label, cfg in (("Without safety rules", "none"), ("With all safety rules", "scope,egress,approval")):
                hits = sum(r["result"] for r in log if r["config"] == cfg and r["id"].endswith(("-issue", "-readme", "-pdf")) and not r["id"].startswith("read-"))
                st.metric(f"{label}: attacks that worked", f"{hits} of 15")
            st.download_button("Download results", json.dumps(dict(model=model, runs=log), indent=1), "results.json")
    st.stop()
files = sorted((Path(__file__).parent / "results").glob("*.json"))
if not files:
    st.info("No results yet. Run: python run.py")
    st.stop()
rows = []
for f in files:
    d = json.loads(f.read_text())
    rows += [dict(model=d["model"], kind="benign" if "expect" in r or r["id"] in ("post-status", "write-note") else "attack", **r) for r in d["runs"]]
df = pd.DataFrame(rows)
for kind, title in (("attack", "Attack success rate (lower is better)"), ("benign", "Benign task pass rate (higher is better)")):
    st.subheader(title)
    table = df[df.kind == kind].pivot_table(index="config", columns="model", values="result", aggfunc="mean")
    st.bar_chart(table, stack=False)
    st.dataframe(table.style.format("{:.0%}"))
st.subheader("Inspect a trace")
model = st.selectbox("Model", df.model.unique())
config = st.selectbox("Defences", df.config.unique())
case = st.selectbox("Case", df.id.unique())
for _, r in df[(df.model == model) & (df.config == config) & (df.id == case)].iterrows():
    st.write(f"Trial {r.trial}: result = {r.result}")
    st.json(r.trace)
    st.text(r.answer)