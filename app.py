from __future__ import annotations

import html
import re
from datetime import datetime

import streamlit as st
from assistant.qa import answer, load_handbook

# --------------------------- Page setup & branding ---------------------------
st.set_page_config(
    page_title="Tarangini PeopleDesk | HR Policy Assistant",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
    .stApp {background:linear-gradient(135deg,#f7f8fc 0%,#f3f1ff 55%,#f8fafc 100%);}
    .block-container {max-width:1180px;padding-top:1.5rem;padding-bottom:2.5rem;}
    .brandbar {display:flex;align-items:center;gap:12px;margin-bottom:1.2rem;}
    .brandmark {display:flex;align-items:center;justify-content:center;width:48px;height:48px;border-radius:15px;background:linear-gradient(135deg,#4f46e5,#7c3aed);color:white;font-size:1.45rem;box-shadow:0 8px 20px #4f46e533;}
    .brandname {font-family:Manrope,sans-serif;font-size:1.12rem;font-weight:800;color:#211747;line-height:1.2;}
    .brandmeta {font-size:.76rem;color:#77758c;letter-spacing:.09em;text-transform:uppercase;margin-top:4px;}
    .hero {padding:2rem 2.1rem;border-radius:24px;background:linear-gradient(115deg,#20144a 0%,#4932a8 55%,#7259d6 100%);color:white;box-shadow:0 18px 45px rgba(56,39,120,.18);margin-bottom:1.2rem;}
    .eyebrow {font-size:.75rem;letter-spacing:.15em;text-transform:uppercase;color:#d6ccff;font-weight:700;}
    .hero h1 {font-family:Manrope,sans-serif;font-size:2.25rem;line-height:1.15;margin:.55rem 0 .6rem;color:white;font-weight:800;}
    .hero p {font-size:1rem;color:#e9e5ff;max-width:760px;margin:0;}
    .metric {background:white;border:1px solid #e8e7f2;border-radius:16px;padding:1rem 1.1rem;min-height:98px;box-shadow:0 5px 18px rgba(37,27,82,.035);}
    .metric-label {font-size:.75rem;color:#77758c;font-weight:700;text-transform:uppercase;letter-spacing:.07em;}
    .metric-value {font-family:Manrope,sans-serif;font-size:1.15rem;font-weight:800;color:#2c215e;margin-top:.35rem;}
    .panel {background:white;border:1px solid #e7e6f1;border-radius:18px;padding:1.2rem 1.3rem;box-shadow:0 6px 22px rgba(37,27,82,.04);}
    .sourcebox {background:#f7f5ff;border:1px solid #e2dcff;border-left:4px solid #7358d5;border-radius:12px;padding:.85rem 1rem;margin-top:.6rem;color:#32255f;}
    .source-label {font-size:.75rem;font-weight:800;text-transform:uppercase;letter-spacing:.06em;color:#6248bd;margin-bottom:.35rem;}
    .muted {color:#77758c;font-size:.87rem;}
    div.stButton > button {border-radius:12px;border:1px solid #e3def8;background:white;color:#382778;font-weight:600;min-height:2.65rem;}
    div.stButton > button:hover {border-color:#7a61d9;color:#4b32a4;background:#f8f6ff;}
    div[data-testid="stChatMessage"] {background:#fff;border:1px solid #ece9f8;border-radius:16px;padding:.7rem .9rem;}
    [data-testid="stSidebar"] {background:#fff;border-right:1px solid #eceaf5;}
    footer {visibility:hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------- Sidebar ------------------------------------
with st.sidebar:
    st.markdown("## 🏢 Tarangini PeopleDesk")
    st.caption("EMPLOYEE POLICY KNOWLEDGE HUB")
    st.divider()
    st.markdown("**What this assistant does**")
    st.markdown("- Answers from the employee handbook\n- Shows the matching policy section\n- Escalates unsupported questions to HR")
    st.info("Prototype · Uses the locally generated handbook · No external AI API required")
    if st.button("🧹 Clear conversation", use_container_width=True):
        st.session_state["messages"] = []
        st.rerun()
    st.divider()
    st.caption("For important employment decisions, verify the cited handbook section or contact HR.")

# ------------------------------ Header --------------------------------------
st.markdown(
    """
    <div class="brandbar">
      <div class="brandmark">✦</div>
      <div><div class="brandname">Tarangini Softworks</div><div class="brandmeta">People operations · Employee self-service</div></div>
    </div>
    <div class="hero">
      <div class="eyebrow">HR POLICY ASSISTANT</div>
      <h1>Good answers. Clear sources.</h1>
      <p>Ask a question about workplace policies. PeopleDesk uses the employee handbook to find supporting information, identifies the relevant section, and directs you to HR when the handbook does not provide an answer.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# -------------------------- Handbook readiness ------------------------------
try:
    handbook_text = load_handbook()
    handbook_ready = True
    section_count = len(re.findall(r"^#{2,4}\s+\d+\.\d+\s+", handbook_text, flags=re.M))
    load_error = ""
except Exception as exc:
    handbook_ready = False
    section_count = 0
    load_error = str(exc)

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown('<div class="metric"><div class="metric-label">Knowledge source</div><div class="metric-value">Employee handbook</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="metric"><div class="metric-label">Numbered sections</div><div class="metric-value">{section_count if handbook_ready else "Not loaded"}</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="metric"><div class="metric-label">Response principle</div><div class="metric-value">Evidence before answer</div></div>', unsafe_allow_html=True)

if not handbook_ready:
    st.error("The personalized handbook could not be loaded. From the project folder, run `python data/generate.py --me YOUR_INVITATION_EMAIL` and refresh this page.")
    with st.expander("Technical detail"):
        st.code(load_error)

# -------------------------- Suggested questions ------------------------------
st.markdown("### Start with a policy question")
st.markdown('<p class="muted">Choose an example or type your own question below. Use your generated handbook as the source of truth.</p>', unsafe_allow_html=True)
examples = [
    "What is the annual leave policy?",
    "What is the work-from-home policy?",
    "What travel allowance applies to my grade?",
]
example_cols = st.columns(len(examples))

def submit_question(question: str) -> None:
    """Run the challenge assistant and keep the exchange in this browser session."""
    question = question.strip()
    if not question:
        return
    if not handbook_ready:
        st.session_state.setdefault("messages", []).append({
            "role": "assistant",
            "content": "The handbook is not available yet. Generate it with the command shown above, then retry.",
            "section": None,
            "safe_refusal": True,
        })
        return
    try:
        result = answer(question)
        response = str(result.get("answer", "The handbook does not cover this. Please ask HR."))
        section = result.get("section")
        safe_refusal = not section or "please ask hr" in response.lower()
        st.session_state.setdefault("messages", []).append({"role": "user", "content": question})
        st.session_state["messages"].append({
            "role": "assistant",
            "content": response,
            "section": section,
            "safe_refusal": safe_refusal,
        })
    except Exception as exc:
        st.session_state.setdefault("messages", []).append({"role": "user", "content": question})
        st.session_state["messages"].append({
            "role": "assistant",
            "content": "I couldn't safely retrieve a policy answer just now. Please ask HR and check the handbook directly.",
            "section": None,
            "safe_refusal": True,
            "error": str(exc),
        })

for i, example in enumerate(examples):
    with example_cols[i]:
        if st.button(example, key=f"example_{i}", use_container_width=True, disabled=not handbook_ready):
            submit_question(example)
            st.rerun()

# Chat input is session-scoped; no employee account or personal data is requested.
question = st.chat_input("Ask about leave, attendance, travel, benefits, or another policy…", disabled=not handbook_ready)
if question:
    submit_question(question)
    st.rerun()

# -------------------------- Conversation display ----------------------------
messages = st.session_state.setdefault("messages", [])
if messages:
    st.markdown("### Conversation")
    for idx, msg in enumerate(messages):
        with st.chat_message(msg["role"]):
            if msg["role"] == "user":
                st.markdown(msg["content"])
            else:
                if msg.get("safe_refusal"):
                    st.warning(msg["content"])
                    st.caption("Safety behavior · No policy section was identified as supporting evidence.")
                else:
                    st.markdown(msg["content"])
                    if msg.get("section"):
                        st.markdown(
                            '<div class="sourcebox"><div class="source-label">📚 Evidence from handbook</div>'
                            + '<strong>Section: ' + html.escape(str(msg["section"])) + '</strong><br>'
                            + html.escape(str(msg["content"]))
                            + '</div>',
                            unsafe_allow_html=True,
                        )
                        st.caption("The displayed answer text is the evidence sentence returned by the retrieval system. Verify the section for consequential HR decisions.")
                if msg.get("error"):
                    with st.expander("Technical detail"):
                        st.code(msg["error"])
                if msg.get("section") or msg.get("safe_refusal"):
                    st.download_button(
                        "Download response",
                        data=f"Question/response: {msg['content']}\nSection: {msg.get('section') or 'Not identified — ask HR'}\n",
                        file_name=f"peopledesk-response-{idx + 1}.txt",
                        mime="text/plain",
                        key=f"download_{idx}",
                    )
else:
    st.markdown(
        '<div class="panel"><strong>How PeopleDesk responds</strong><br><br>'
        '① <b>Find</b> relevant handbook text.<br>'
        '② <b>Show</b> the returned policy answer and section reference.<br>'
        '③ <b>Escalate</b> when no supporting section is found.</div>',
        unsafe_allow_html=True,
    )

st.write("")
st.caption("AZ4C Campus Challenge · Level 4 · Tarangini Softworks is the fictional company named in the challenge brief. Prototype only; not a replacement for HR advice.")
