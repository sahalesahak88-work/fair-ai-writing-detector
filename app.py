"""Human-centred AI writing indicator: Streamlit prototype.
Run:  streamlit run app.py
"""
import hashlib
import json
import time
import uuid
from pathlib import Path

import pandas as pd
import streamlit as st

import detector as D
import theme

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)
AUDIT = DATA / "audit_log.jsonl"
FEEDBACK = DATA / "feedback.jsonl"
CASES = DATA / "cases.json"

st.set_page_config(page_title="Writing indicator", layout="wide")
theme.inject()

# --------------------------------------------------------------------- storage
def _read_jsonl(p):
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def audit(event: str, case_id: str, actor: str, detail: dict):
    """Append-only, hash-chained log (EU AI Act Art. 12 record-keeping)."""
    rows = _read_jsonl(AUDIT)
    prev = rows[-1]["hash"] if rows else "GENESIS"
    row = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "event": event,
           "case": case_id, "actor": actor, "detail": detail, "prev": prev}
    row["hash"] = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:16]
    with AUDIT.open("a") as f:
        f.write(json.dumps(row) + "\n")


def load_cases():
    return json.loads(CASES.read_text()) if CASES.exists() else {}


def save_cases(c):
    CASES.write_text(json.dumps(c, indent=1))


def verify_chain():
    prev = "GENESIS"
    for r in _read_jsonl(AUDIT):
        h = r.pop("hash")
        if r["prev"] != prev or hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()[:16] != h:
            return False
        prev = h
    return True


# ------------------------------------------------------------ session defaults
if "weights" not in st.session_state:
    st.session_state.weights = {k: v["weight"] for k, v in D.SIGNALS.items()}

BAND = theme.BAND

SAMPLES = {
    "(paste your own)": "",
    "Sample A: chatbot-style text": (
        "In today's fast-paced world, technology plays a crucial role in education. "
        "It is important to note that students must navigate the complexities of digital learning. "
        "Furthermore, educators leverage innovative tools to foster engagement. "
        "Moreover, the ever-evolving landscape of artificial intelligence offers a multifaceted set of opportunities. "
        "Additionally, a holistic approach is pivotal for seamless integration. "
        "In conclusion, universities should delve into these tools to underscore their commitment to learning. "
        "Overall, the realm of education will continue to change with new technology. "
        "It is worth noting that every institution needs a clear policy on this topic."
    ),
    "Sample B: personal human voice": (
        "I wrote this essay at 2am, which probably shows. My first draft was a mess, honestly. "
        "I couldn't decide whether to start with the lab results or the failed experiment, so I did both. "
        "The supervisor hated it. She said I'd buried the point under three pages of waffle, and she was right. "
        "So I cut everything, kept one graph, and rebuilt the argument around it. "
        "It's shorter now. Better, too, I think, though I still don't trust the error bars on that second run. "
        "Next week we're repeating it with a bigger sample, and I'm nervous about what we'll find. "
        "If the effect disappears, I'll have to rewrite the discussion from scratch."
    ),
    "Sample C: simple English (non-native style)": (
        "I think social media is good and bad for students. It is good because students can talk with friends. "
        "It is good because students can find information for study. It is bad because students use the phone too much. "
        "It is bad because students sleep late and the sleep is not good. "
        "My opinion is students should use the social media less and study more. "
        "In my country the students use the social media very much. "
        "The teacher should tell the students about this problem and the students should listen."
    ),
}

# ----------------------------------------------------------------------- header
theme.masthead()

with st.sidebar:
    st.header("Role")
    role = st.radio("You are acting as", ["Reviewer (academic)", "Student"], label_visibility="collapsed")
    st.header("Limitations")
    st.markdown(
        "- Cannot prove authorship.\n- Can be wrong in both directions.\n"
        "- Known bias against non-native English writers (Liang et al., 2023).\n"
        "- Below 80 words the result is always inconclusive.\n"
        "- Light paraphrasing can change the result."
    )
    st.header("Fairness guard")
    guard = st.toggle("Ignore 'simple vocabulary' signal", value=True,
                      help="Proxy for proficiency, not for AI use. On by default.")
    st.header("Privacy")
    st.markdown("Text is analysed in memory. Only a short excerpt and the result are stored, "
                "and only with consent. Use *Delete my text* after review.")

tabs = st.tabs(["Analyse", "Review and decide", "Appeal", "Audit log", "Fairness and feedback"])

# =============================================================== 1. ANALYSE
with tabs[0]:
    c1, c2 = st.columns([3, 2])
    with c1:
        pick = st.selectbox("Load a sample", list(SAMPLES))
        text = st.text_area("Submission text", value=SAMPLES[pick], height=260, key=f"txt_{pick}")
        consent = st.checkbox("The student has consented to this text being analysed and a short excerpt stored for review.")
        group = st.selectbox(
            "Writer group (optional, used only for fairness reporting)",
            ["Not stated", "Native English", "Non-native English"])
        if st.button("Analyse", type="primary", disabled=not (text.strip() and consent)):
            res = D.analyse(text, st.session_state.weights, guard)
            cid = uuid.uuid4().hex[:8]
            cases = load_cases()
            cases[cid] = {
                "id": cid, "status": "Awaiting review", "group": group,
                "excerpt": text[:160] + ("..." if len(text) > 160 else ""),
                "text": text,
                "score": res.score, "ci": [res.ci_low, res.ci_high], "band": res.band,
                "band_reason": res.band_reason, "fairness_guard": guard,
                "sentences": [vars(s) for s in res.sentences],
                "wc": res.word_count, "signals": res.signals_used, "note": res.fairness_note,
                "decision": None, "appeal": None,
            }
            save_cases(cases)
            audit("flag_generated", cid, "system", {"score": round(res.score, 2),
                  "ci": [round(res.ci_low, 2), round(res.ci_high, 2)], "band": res.band,
                  "fairness_guard": guard, "words": res.word_count})
            st.session_state.current = cid
            st.rerun()
    with c2:
        st.info("Weights below are **guesses** for the demo. A real system would be calibrated "
                "and tested on labelled data from native and non-native writers.")
        with st.expander("What the tool looks at"):
            for k, v in D.SIGNALS.items():
                off = guard and v.get("fairness_risk")
                st.markdown(f"**{v['label']}** {'(OFF: fairness guard)' if off else ''}  \n{v['explain']}")

    cid = st.session_state.get("current")
    case = load_cases().get(cid) if cid else None
    if case:
        st.divider()
        label, colour = BAND[case["band"]]
        lo, hi = case["ci"]
        m1, m2 = st.columns([1, 1.3], gap="large")
        with m1:
            why = (f"{case['band_reason']} No concern should be raised on this alone."
                   if case["band"] == "inconclusive" else case["band_reason"])
            theme.verdict(cid, label, colour, why)
        with m2:
            theme.ruler(case["score"], lo, hi, colour)
        if case["note"]:
            st.warning(case["note"])

        st.subheader("Where the patterns are")
        st.caption("Darker highlight means a stronger match. The reason sits beside each sentence. "
                   "Disagree? Use the review tab.")
        theme.annotated(case["sentences"])
        st.caption(f"Analysed {case['wc']} words. Signals used: {', '.join(case['signals'])}.")

# ============================================================= 2. REVIEW
with tabs[1]:
    cases = load_cases()
    if not cases:
        st.write("No cases yet. Analyse a text first.")
    elif role != "Reviewer (academic)":
        st.warning("Switch the sidebar role to Reviewer to record decisions. Students cannot decide cases.")
    else:
        cid = st.selectbox("Case", list(cases), index=list(cases).index(st.session_state.get("current", list(cases)[0])) if st.session_state.get("current") in cases else 0,
                           format_func=lambda c: f"{c} | {cases[c]['status']} | {BAND[cases[c]['band']][0]}")
        case = cases[cid]
        st.write(f"**Excerpt:** {case['excerpt']}")
        st.write(f"**Advisory:** {BAND[case['band']][0]}, score {case['score']:.0%} "
                 f"(range {case['ci'][0]:.0%} to {case['ci'][1]:.0%}). Status: **{case['status']}**")
        st.info("Automation-bias check: the tool is a screening aid. Read the work, "
                "compare with the student's earlier writing, and talk to the student before acting.")
        reviewer = st.text_input("Reviewer name or ID", "reviewer-01")
        decision = st.radio("Your decision", [
            "Agree with advisory (no further action needed)" if case["band"] != "ai_indicators"
            else "Agree: investigate further (meeting with student)",
            "Override: tool is wrong, no concern",
            "Override: tool missed something, concern raised",
            "Need more evidence"])
        reason = st.text_area("Reason (required for every decision; stored in audit log)")
        if st.button("Record decision", disabled=not (reason.strip() and reviewer.strip())):
            overridden = decision.startswith("Override")
            case["decision"] = {"by": reviewer, "choice": decision, "reason": reason, "overridden": overridden}
            case["status"] = "Decided" if "more evidence" not in decision else "More evidence needed"
            save_cases(cases)
            audit("reviewer_override" if overridden else "reviewer_decision", cid, reviewer,
                  {"choice": decision, "reason": reason})
            st.success("Decision recorded and logged.")
            st.rerun()
        if case["decision"]:
            st.write("**Current decision:**", case["decision"]["choice"], "| by", case["decision"]["by"])

        st.subheader("Disagree with a flagged sentence?")
        flagged = [s for s in case["sentences"] if s["score"] > .5]
        if flagged:
            pick = st.selectbox("Sentence", range(len(flagged)), format_func=lambda i: flagged[i]["text"][:90])
            if st.button("Mark this flag as wrong"):
                with FEEDBACK.open("a") as f:
                    f.write(json.dumps({"time": time.strftime("%F %T"), "case": cid, "type": "wrong_flag",
                                        "reasons": flagged[pick]["reasons"], "by": reviewer}) + "\n")
                audit("flag_disputed", cid, reviewer, {"reasons": flagged[pick]["reasons"]})
                st.success("Saved. See 'Fairness & feedback' for how this is used.")
        else:
            st.caption("No sentence above 50%.")

        if st.button("Delete my text (keep result only)"):
            case["text"] = ""
            case["sentences"] = [{**s, "text": "[deleted]"} for s in case["sentences"]]
            case["excerpt"] = "[deleted after review]"
            save_cases(cases)
            audit("text_deleted", cid, reviewer, {})
            st.success("Submission text deleted. Result and audit trail kept.")

# ============================================================= 3. APPEAL
with tabs[2]:
    cases = load_cases()
    if not cases:
        st.write("No cases yet.")
    else:
        cid = st.selectbox("Case to appeal", list(cases), key="ap_case",
                           format_func=lambda c: f"{c} | {cases[c]['status']}")
        case = cases[cid]
        if role == "Student":
            st.write("You have the right to challenge any result. A different academic will look at it.")
            if case["appeal"]:
                st.info(f"Appeal status: **{case['appeal']['status']}**")
            else:
                stmt = st.text_area("Why do you think the result is wrong? (drafts, notes, context)")
                if st.button("Submit appeal", disabled=not stmt.strip()):
                    case["appeal"] = {"statement": stmt, "status": "Open", "outcome": None}
                    case["status"] = "Appealed"
                    save_cases(cases)
                    audit("appeal_submitted", cid, "student", {"statement_len": len(stmt)})
                    st.success("Appeal submitted.")
                    st.rerun()
        else:
            if not case["appeal"]:
                st.write("No appeal on this case.")
            else:
                st.write("**Student statement:**", case["appeal"]["statement"])
                if case["appeal"]["status"] == "Open":
                    rev2 = st.text_input("Second reviewer ID (must differ from first)", "reviewer-02")
                    first = (case["decision"] or {}).get("by")
                    outcome = st.radio("Outcome", ["Appeal upheld: result withdrawn", "Appeal rejected"])
                    why = st.text_area("Reasoning")
                    if st.button("Close appeal", disabled=not why.strip() or rev2 == first):
                        case["appeal"].update(status="Closed", outcome=outcome)
                        case["status"] = "Appeal closed"
                        save_cases(cases)
                        audit("appeal_resolved", cid, rev2, {"outcome": outcome, "reason": why})
                        st.rerun()
                    if rev2 == first:
                        st.caption("Second reviewer must be a different person.")
                else:
                    st.success(f"Closed: {case['appeal']['outcome']}")

# ============================================================= 4. AUDIT
with tabs[3]:
    rows = _read_jsonl(AUDIT)
    theme.chain_status(verify_chain(), len(rows))
    if rows:
        df = pd.DataFrame(rows)
        df["detail"] = df["detail"].astype(str)
        st.dataframe(df[["time", "event", "case", "actor", "detail", "hash"]], width="stretch")
        st.download_button("Download log (CSV)", df.to_csv(index=False), "audit_log.csv")
    st.caption("Each entry includes the hash of the previous one, so edits are detectable. "
               "Records flags, decisions, overrides, appeals and deletions (EU AI Act Art. 12).")

# ============================================================ 5. FAIRNESS
with tabs[4]:
    st.subheader("Fairness monitoring")
    cases = list(load_cases().values())
    if cases:
        df = pd.DataFrame([{"group": c["group"], "band": c["band"],
                            "overridden": bool(c["decision"] and c["decision"]["overridden"])} for c in cases])
        summ = df.groupby("group").agg(cases=("band", "size"),
                                       flagged=("band", lambda s: (s == "ai_indicators").sum()),
                                       overridden=("overridden", "sum"))
        summ["flag rate"] = (summ.flagged / summ.cases).map("{:.0%}".format)
        st.dataframe(summ)
        st.caption("Compare flag and override rates across groups. A higher flag rate for non-native "
                   "writers is a bias warning. Needs far more cases than a demo has.")
    else:
        st.write("No cases yet.")

    st.subheader("Feedback")
    fb = st.text_area("Tell us what was unclear, unfair or missing")
    rating = st.slider("How much do you trust this result? (1 = not at all)", 1, 5, 3)
    if st.button("Send feedback", disabled=not fb.strip()):
        with FEEDBACK.open("a") as f:
            f.write(json.dumps({"time": time.strftime("%F %T"), "type": "comment",
                                "role": role, "trust": rating, "text": fb}) + "\n")
        audit("feedback_submitted", "-", role, {"trust": rating})
        st.success("Thanks. Feedback is stored and reviewed by the tool owner.")

    st.subheader("How feedback changes future results")
    wrong = [r for r in _read_jsonl(FEEDBACK) if r.get("type") == "wrong_flag"]
    counts = {}
    for r in wrong:
        for reason in r["reasons"]:
            key = ("stock_phrases" if "Stock" in reason else "uniform_length" if "length" in reason
                   else "no_personal_voice" if "first person" in reason else "simple_vocabulary")
            counts[key] = counts.get(key, 0) + 1
    st.write(f"{len(wrong)} disputed flags so far. Disputed signals: {counts or 'none'}.")
    st.caption("GUESS: each dispute lowers that signal's weight by 5% (floor 50%) when you press the button. "
               "A real system would retrain only after a governance review, not automatically.")
    if st.button("Apply feedback to weights (demo)"):
        for k, n in counts.items():
            base = D.SIGNALS[k]["weight"]
            st.session_state.weights[k] = max(base * .5, st.session_state.weights[k] * (0.95 ** n))
        audit("weights_adjusted", "-", "system", {"weights": {k: round(v, 2) for k, v in st.session_state.weights.items()}})
    st.json({k: round(v, 2) for k, v in st.session_state.weights.items()})

    with st.expander("Fairness test (run a quick check)"):
        st.write("Run samples A, B, C through the detector with the guard on and off:")
        rows = []
        for name, t in list(SAMPLES.items())[1:]:
            for g in (True, False):
                r = D.analyse(t, st.session_state.weights, g)
                rows.append({"sample": name[:20], "guard": g, "score": f"{r.score:.0%}",
                             "range": f"{r.ci_low:.0%}-{r.ci_high:.0%}", "band": BAND[r.band][0]})
        st.dataframe(pd.DataFrame(rows))
