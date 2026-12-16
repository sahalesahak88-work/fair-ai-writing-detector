"""Visual layer for the advisory indicator. Kept apart from app logic.

Design notes
- Palette is deliberately NOT a traffic light. Red/green reads as accusation/acquittal,
  which is the wrong message for a tool that only advises. The scale runs
  teal (few indicators) -> slate (inconclusive) -> plum (some indicators).
- Submitted writing is set in a serif (it is the evidence, like a printed essay);
  everything the tool says is set in a sans. The two voices never mix.
- Sentence reasons sit in a margin beside the text, like a marker's annotations.
"""
import streamlit as st

INK, MUTED, LINE = "#16202B", "#5B6877", "#D5DCE3"
PAPER, SURFACE = "#F4F6F8", "#FFFFFF"
TEAL, SLATE, PLUM = "#0E7C86", "#7A8594", "#8E2C6B"

BAND = {
    "likely_human": ("Few AI indicators", TEAL),
    "inconclusive": ("Inconclusive", SLATE),
    "ai_indicators": ("Some AI indicators", PLUM),
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Public+Sans:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,500&display=swap');

:root {{
  --ink:{INK}; --muted:{MUTED}; --line:{LINE}; --paper:{PAPER}; --surface:{SURFACE};
  --teal:{TEAL}; --slate:{SLATE}; --plum:{PLUM};
  --display:'Bricolage Grotesque','Public Sans',system-ui,sans-serif;
  --body:'Public Sans',system-ui,sans-serif;
  --serif:'Source Serif 4',Georgia,serif;
}}

html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp [data-baseweb], .stApp [data-testid="stMarkdownContainer"] {{ font-family: var(--body); }}
[data-testid="stIconMaterial"], .material-symbols-rounded, [class*="material-icons"] {{
  font-family:'Material Symbols Rounded','Material Icons'!important; }}
.stApp {{ background: var(--paper); color: var(--ink); }}
.block-container {{ max-width: 1120px; padding-top: 2.2rem; padding-bottom: 5rem; }}
header[data-testid="stHeader"] {{ background: transparent; }}

/* ---- masthead ---- */
.mast {{ display:flex; align-items:flex-end; justify-content:space-between; gap:24px;
         padding-bottom:20px; border-bottom:2px solid var(--ink); margin-bottom:6px; flex-wrap:wrap; }}
.mast h1 {{ font-family:var(--display); font-weight:700; font-size:2.6rem; line-height:1; letter-spacing:-.02em;
            margin:0; padding:0; color:var(--ink); }}
.mast p {{ margin:10px 0 0; color:var(--muted); font-size:.98rem; max-width:52ch; line-height:1.5; }}
.stamp {{ font-family:var(--display); font-weight:700; font-size:.95rem; line-height:1.25; color:var(--plum);
          border:2px solid var(--plum); border-radius:4px; padding:7px 12px; transform:rotate(-2deg); text-align:center; }}
.protoNote {{ font-size:.82rem; color:var(--muted); margin:10px 0 18px; }}

h2, h3, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3 {{
  font-family:var(--display)!important; letter-spacing:-.01em; color:var(--ink); }}
h3 {{ font-size:1.25rem!important; }}

/* ---- tabs: plain underline, no boxes ---- */
.stTabs [data-baseweb="tab-list"] {{ gap:28px; border-bottom:1px solid var(--line); }}
.stTabs [data-baseweb="tab"] {{ padding:12px 0; height:auto; background:none; font-family:var(--body);
                                font-weight:500; color:var(--muted); }}
.stTabs [aria-selected="true"] {{ color:var(--ink); font-weight:600; }}
.stTabs [data-baseweb="tab-highlight"] {{ background:var(--ink); height:3px; }}
.stTabs [data-baseweb="tab-border"] {{ display:none; }}

/* ---- inputs ---- */
.stTextArea textarea {{ font-family:var(--serif); font-size:1.05rem; line-height:1.65; background:var(--surface);
                        border:1px solid var(--line); border-radius:6px; color:var(--ink); }}
.stTextArea textarea:focus, .stTextInput input:focus {{ border-color:var(--ink); box-shadow:0 0 0 3px #16202B1f; }}
div[data-baseweb="input"], div[data-baseweb="select"] > div, div[data-baseweb="base-input"], div[data-baseweb="select"] [data-baseweb="select"] > div {{
  background:#fff!important; border:1px solid var(--line)!important; border-radius:6px!important; }}
label, [data-testid="stWidgetLabel"] p {{ font-weight:500; color:var(--ink); font-size:.92rem; }}

/* ---- buttons ---- */
.stButton > button, .stDownloadButton > button {{
  border-radius:6px; font-weight:600; border:1.5px solid var(--ink); background:transparent; color:var(--ink);
  padding:.5rem 1.2rem; transition:background .15s, color .15s; }}
.stButton > button:hover, .stDownloadButton > button:hover {{ background:var(--ink); color:#fff; border-color:var(--ink); }}
.stButton > button[kind="primary"] {{ background:var(--ink); color:#fff; }}
.stButton > button[kind="primary"]:hover {{ background:var(--teal); border-color:var(--teal); }}
.stButton > button:disabled, .stButton > button[kind="primary"]:disabled {{ opacity:.35; background:transparent; color:var(--ink); border-color:var(--ink); }}
:focus-visible {{ outline:3px solid var(--teal)!important; outline-offset:2px; }}

/* ---- sidebar ---- */
[data-testid="stSidebar"] {{ background:#E9EDF1; border-right:1px solid var(--line); }}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] [data-testid="stHeading"] h2 {{
  font-size:1rem!important; margin:1.4rem 0 .4rem; }}
[data-testid="stSidebar"] li, [data-testid="stSidebar"] p {{ font-size:.9rem; line-height:1.5; }}

/* ---- alerts: one quiet style, accent bar carries the meaning ---- */
[data-testid="stAlert"] {{ background:var(--surface); border:1px solid var(--line); border-left:4px solid var(--slate);
                           border-radius:4px; color:var(--ink); }}
[data-testid="stAlert"] svg {{ display:none; }}
[data-testid="stAlert"], [data-testid="stAlert"] > div, [data-testid="stAlertContainer"], [data-testid="stAlert"] [data-baseweb="notification"] {{ background:var(--surface)!important; }}
[data-testid="stAlert"] p, [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {{ color:var(--ink)!important; }}
div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) {{ border-left-color:var(--plum); }}
div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {{ border-left-color:var(--teal); }}
div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) {{ border-left-color:var(--slate); }}

[data-testid="stExpander"] {{ background:var(--surface); border:1px solid var(--line); border-radius:6px; }}
hr {{ border-color:var(--line); }}

/* ---- result ---- */
.verdict {{ margin:6px 0 4px; }}
.verdict .kicker {{ font-size:.85rem; color:var(--muted); }}
.verdict .band {{ font-family:var(--display); font-weight:700; font-size:2.4rem; letter-spacing:-.02em; line-height:1.1; }}
.verdict .why {{ color:var(--muted); font-size:.92rem; margin-top:8px; line-height:1.5; max-width:46ch; }}
.ruler {{ position:relative; margin:34px 0 8px; height:14px; }}
.ruler .track {{ position:absolute; inset:0; background:#E3E8ED; border-radius:2px; }}
.ruler .zone {{ position:absolute; top:0; bottom:0; left:35%; width:30%;
   background:repeating-linear-gradient(135deg,#C4CCD6 0 2px,transparent 2px 7px); }}
.ruler .range {{ position:absolute; top:-5px; bottom:-5px; border:2px solid var(--c); border-radius:3px; background:color-mix(in srgb,var(--c) 18%,transparent); }}
.ruler .tick {{ position:absolute; top:-12px; bottom:-12px; width:3px; margin-left:-1.5px; background:var(--ink); border-radius:2px; }}
.ruler .tick b {{ position:absolute; top:-20px; left:50%; transform:translateX(-50%); font:600 .85rem var(--body); color:var(--ink); }}
.ruler-key {{ display:flex; justify-content:space-between; font-size:.78rem; color:var(--muted); margin-top:20px; }}
.ruler-key .mid {{ color:#6a7482; }}
.rangeText {{ font-size:.95rem; margin-top:14px; }}
.rangeText strong {{ font-weight:600; }}
.fine {{ font-size:.82rem; color:var(--muted); margin-top:6px; margin-bottom:20px; }}

/* ---- annotated text ---- */
.manu {{ background:var(--surface); border:1px solid var(--line); border-radius:6px; padding:6px 0; }}
.sent {{ display:grid; grid-template-columns:minmax(0,3fr) minmax(0,2fr); gap:28px; padding:10px 24px; align-items:start; }}
.sent + .sent {{ border-top:1px dotted var(--line); }}
.sent .txt {{ font-family:var(--serif); font-size:1.08rem; line-height:1.65; color:var(--ink); }}
.sent .txt span {{ background:linear-gradient(transparent 12%, color-mix(in srgb,var(--plum) calc(var(--t) * 38%), transparent) 12%);
                   padding:0 2px; box-decoration-break:clone; -webkit-box-decoration-break:clone; }}
.sent .note {{ font-size:.84rem; line-height:1.45; color:var(--muted); border-left:2px solid var(--line); padding-left:12px; }}
.sent .note b {{ color:var(--ink); font-weight:600; }}
.sent.hot .note {{ border-left-color:var(--plum); }}
.sent.quiet .note {{ opacity:.7; }}
@media (max-width:760px) {{ .sent {{ grid-template-columns:1fr; gap:6px; padding:12px 16px; }} }}

/* ---- audit status ---- */
.chain {{ display:inline-flex; align-items:center; gap:8px; font-weight:600; padding:6px 12px; border-radius:4px;
          border:1.5px solid var(--c); color:var(--c); background:var(--surface); }}
.chain i {{ width:9px; height:9px; border-radius:50%; background:var(--c); display:inline-block; }}
[data-testid="stDataFrame"] {{ border:1px solid var(--line); border-radius:6px; overflow:hidden; }}

@media (prefers-reduced-motion:reduce) {{ * {{ transition:none!important; animation:none!important; }} }}
</style>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def masthead():
    st.markdown(
        "<div class='mast'><div><h1>Writing indicator</h1>"
        "<p>Shows where a text matches patterns often seen in AI writing, and why. "
        "Only a trained academic can act on it, and the student can appeal.</p></div>"
        "<div class='stamp'>Advises.<br>Never decides.</div></div>"
        "<div class='protoNote'>Prototype for CP70070O Responsible AI. The scoring is a simple rule-based stand-in, not a real detector.</div>",
        unsafe_allow_html=True)


def verdict(case_id, label, color, why):
    st.markdown(
        f"<div class='verdict'><div class='kicker'>Advisory result for case {case_id}</div>"
        f"<div class='band' style='color:{color}'>{label}</div><div class='why'>{why}</div></div>",
        unsafe_allow_html=True)


def ruler(score, lo, hi, color):
    st.markdown(
        f"<div class='ruler' style='--c:{color}'><div class='track'></div><div class='zone'></div>"
        f"<div class='range' style='left:{lo*100:.1f}%;width:{max((hi-lo)*100,1.5):.1f}%'></div>"
        f"<div class='tick' style='left:{score*100:.1f}%'><b>{score:.0%}</b></div></div>"
        f"<div class='ruler-key'><span>0% human-like</span><span class='mid'>hatched: inconclusive zone</span><span>100% AI-like</span></div>"
        f"<div class='rangeText'>Plausible range <strong>{lo:.0%} to {hi:.0%}</strong></div>"
        f"<div class='fine'>A pattern score, not the probability that the student used AI.</div>",
        unsafe_allow_html=True)


def annotated(sentences):
    rows = []
    for s in sentences:
        a = s["score"]
        t = min(1.0, max(0.0, (a - .3) / .6))
        cls = "hot" if a > .5 else "quiet" if not s["reasons"] else ""
        why = "; ".join(s["reasons"]) or "No AI-associated pattern found."
        rows.append(f"<div class='sent {cls}'><div class='txt' style='--t:{t:.2f}'><span>{s['text']}</span></div>"
                    f"<div class='note'><b>{a:.0%} AI-like.</b> {why}</div></div>")
    st.markdown(f"<div class='manu'>{''.join(rows)}</div>", unsafe_allow_html=True)


def chain_status(ok, n):
    c = TEAL if ok else PLUM
    msg = "Log intact" if ok else "Log altered: chain broken"
    st.markdown(f"<span class='chain' style='--c:{c}'><i></i>{msg}</span> "
                f"<span class='fine' style='margin-left:10px'>{n} entries</span>", unsafe_allow_html=True)
