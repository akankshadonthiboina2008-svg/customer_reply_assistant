import json
import os
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_FILE = Path("shop_data.json")
LOG_FILE = Path("message_log.json")

st.set_page_config(page_title="Customer Reply Assistant", page_icon="💬", layout="wide")

st.markdown("""
<style>
    :root {
        --brand: #1f7a5c;
        --brand-dark: #155743;
        --ink: #17211b;
        --muted: #66736c;
        --surface: #ffffff;
        --canvas: #f4f7f5;
        --line: #e4ebe7;
    }

    .stApp {
        background: var(--canvas);
        color: var(--ink);
    }

    [data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid var(--line);
    }

    [data-testid="stSidebar"] > div {
        padding-top: 1.5rem;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        max-width: 1180px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    .hero {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
        background: linear-gradient(135deg, #eaf5ef 0%, #f8fbf9 100%);
        border: 1px solid #d8e9df;
        border-radius: 18px;
        padding: 24px 28px;
        margin-bottom: 20px;
    }

    .hero h1 {
        font-size: 2rem;
        line-height: 1.12;
        margin: 0 0 8px 0;
        color: var(--ink);
    }

    .hero p {
        margin: 0;
        color: var(--muted);
        font-size: 0.98rem;
    }

    .hero-badge {
        flex: 0 0 auto;
        background: var(--brand);
        color: white;
        border-radius: 999px;
        padding: 9px 14px;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }

    [data-testid="stTabs"] {
        background: transparent;
    }

    [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid var(--line);
    }

    [data-baseweb="tab"] {
        height: 46px;
        border-radius: 10px 10px 0 0;
        padding: 0 16px;
        color: var(--muted);
        font-weight: 600;
    }

    [aria-selected="true"][data-baseweb="tab"] {
        background: #edf6f1;
        color: var(--brand-dark);
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--surface);
        border: 1px solid var(--line) !important;
        border-radius: 14px;
        padding: 18px;
    }

    .stTextArea textarea,
    .stTextInput input {
        border-radius: 10px !important;
        border-color: #d9e2dd !important;
        background: #fbfdfc !important;
    }

    .stTextArea textarea:focus,
    .stTextInput input:focus {
        border-color: var(--brand) !important;
        box-shadow: 0 0 0 1px var(--brand) !important;
    }

    .stButton > button {
        border-radius: 9px;
        min-height: 42px;
        border: 1px solid var(--line);
        font-weight: 700;
    }

    .stButton > button[kind="primary"] {
        background: var(--brand);
        border-color: var(--brand);
        color: white;
    }

    .stButton > button[kind="primary"]:hover {
        background: var(--brand-dark);
        border-color: var(--brand-dark);
        color: white;
    }

    [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: 16px;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 12px;
        overflow: hidden;
    }

    .status-row {
        display: flex;
        align-items: center;
        gap: 10px;
        margin: 8px 0 18px 0;
    }

    .status-dot {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        background: #46a47c;
        box-shadow: 0 0 0 4px #e6f3ec;
    }

    .status-text {
        color: var(--muted);
        font-size: 0.86rem;
    }

    @media (max-width: 700px) {
        .block-container { padding-top: 1rem; }
        .hero { align-items: flex-start; }
        .hero h1 { font-size: 1.55rem; }
        .hero-badge { display: none; }
    }
</style>
""", unsafe_allow_html=True)

def load_json(path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            st.error(f"Could not read {path.name}. Check that it contains valid JSON.")
    return default

def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def classify_message(message):
    text = message.lower()
    if any(w in text for w in ["refund", "return", "damaged", "broken", "wrong item", "complaint", "bad", "not working", "late"]):
        return "complaint"
    if any(w in text for w in ["order", "delivery", "tracking", "shipped", "dispatch"]):
        return "order"
    return "query"

def build_prompt(shop, message, tone, tag):
    # Only information from the saved shop profile is permitted as factual grounding.
    return f"""
You are a polite customer-support assistant for a small shop.
Write a concise reply to the customer's message.

STRICT RULES:
- Use ONLY facts, prices, timings, FAQs and policies present in the SHOP INFORMATION below.
- Do not invent stock status, delivery dates, order status, contact details, prices, guarantees or policy exceptions.
- If the saved information does not answer something, say that the shop owner will confirm it.
- Never promise a refund, replacement or compensation unless the saved policy explicitly allows it.
- Do not claim that an action (refund, replacement, dispatch) has already happened.
- Keep the response suitable to send directly to the customer.
- Tone: {tone}
- Detected message category: {tag}

SHOP INFORMATION (the only source of shop facts):
{json.dumps(shop, ensure_ascii=False, indent=2)}

CUSTOMER MESSAGE:
{message}

Return only the drafted customer reply. Do not add explanations or headings.
""".strip()

def generate_reply(shop, message, tone, tag, api_key):
    if not api_key:
        return None, "Add your Gemini API key in the sidebar to generate an AI reply."
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=build_prompt(shop, message, tone, tag),
        )
        return (response.text or "").strip(), None
    except Exception as exc:
        return None, f"Gemini request failed: {exc}"

shop_default = {
    "shop_name": "Sunrise General Store",
    "description": "A neighbourhood shop selling daily essentials.",
    "opening_hours": "9:00 AM to 9:00 PM",
    "contact": "Please contact the shop directly during opening hours.",
    "delivery_policy": "Local delivery is available; delivery time must be confirmed by the owner.",
    "refund_replacement_policy": "Damaged items can be reported within 24 hours with the bill. The owner will verify and decide on replacement or refund.",
    "faqs": [
        {"question": "What are your opening hours?", "answer": "We are open from 9:00 AM to 9:00 PM."},
        {"question": "Do you deliver?", "answer": "Local delivery is available; timing is confirmed by the owner."}
    ]
}
shop = load_json(DATA_FILE, shop_default)
logs = load_json(LOG_FILE, [])

st.markdown("""
<div class="hero">
    <div>
        <h1>Customer Reply Assistant</h1>
        <p>Turn customer messages into thoughtful, policy-safe replies.</p>
    </div>
    <div class="hero-badge">Sunrise General Store</div>
</div>
<div class="status-row">
    <span class="status-dot"></span>
    <span class="status-text">Shop profile loaded · Replies must be reviewed before sending</span>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Settings")
    api_key = st.text_input("Gemini API key", type="password", help="Used only for the reply-generation request. It is not saved in the JSON file.")
    st.caption("Get an API key from Google AI Studio.")
    st.divider()
    st.subheader("Shop information")
    st.caption("Edit shop_data.json in the project folder, then restart or refresh the app to reload it.")
    st.json(shop, expanded=False)

tab_reply, tab_profile, tab_history, tab_guide = st.tabs(["✍️ Draft a reply", "🏪 Shop profile", "📊 Message log", "ℹ️ How it works"])

with tab_reply:
    left, right = st.columns([1, 1])
    with left:
        customer_message = st.text_area("Paste customer message", height=190, placeholder="Example: I received a damaged item. Can I get a replacement?")
        tone = st.radio("Choose reply tone", ["Friendly", "Formal"], horizontal=True)
        if customer_message.strip():
            detected_tag = classify_message(customer_message)
            st.info(f"Detected tag: **{detected_tag.title()}**")
        else:
            detected_tag = "query"
        if st.button("✨ Generate reply", type="primary", disabled=not customer_message.strip()):
            with st.spinner("Drafting reply with Gemini..."):
                draft, error = generate_reply(shop, customer_message.strip(), tone, detected_tag, api_key)
            if error:
                st.error(error)
            else:
                st.session_state["draft_reply"] = draft
                st.session_state["current_message"] = customer_message.strip()
                st.session_state["current_tag"] = detected_tag
                st.session_state["current_tone"] = tone
    with right:
        st.subheader("Review and edit")
        edited_reply = st.text_area("Your reply (editable)", key="draft_reply", height=190, placeholder="Your generated reply will appear here. You can edit it before copying.")
        if edited_reply.strip():
            st.code(edited_reply, language=None)
            st.caption("Check the reply for accuracy before sending it to the customer.")
            if st.button("💾 Save this message to log"):
                message = st.session_state.get("current_message", customer_message.strip())
                tag = st.session_state.get("current_tag", classify_message(message))
                logs.append({
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "tag": tag,
                    "tone": st.session_state.get("current_tone", tone),
                    "customer_message": message,
                    "reply": edited_reply.strip()
                })
                save_json(LOG_FILE, logs)
                st.success("Saved to message log.")

with tab_profile:
    st.subheader("Saved shop profile")
    st.write("The app reads shop details, FAQs and policies from **shop_data.json**. Update that file to match your real shop.")
    st.json(shop)
    st.download_button("Download current shop profile", json.dumps(shop, indent=2), file_name="shop_data.json", mime="application/json")

with tab_history:
    st.subheader("Message history")
    if logs:
        df = pd.DataFrame(logs)
        counts = df["tag"].value_counts().reindex(["complaint", "order", "query"], fill_value=0)
        c1, c2, c3 = st.columns(3)
        c1.metric("Complaints", int(counts["complaint"]))
        c2.metric("Orders", int(counts["order"]))
        c3.metric("Queries", int(counts["query"]))
        st.bar_chart(counts)
        st.dataframe(df[["time", "tag", "tone", "customer_message", "reply"]], use_container_width=True)
        st.download_button("Download message log (JSON)", json.dumps(logs, indent=2), file_name="message_log.json", mime="application/json")
    else:
        st.info("No messages have been saved yet. Generate a reply and choose “Save this message to log”.")

with tab_guide:
    st.subheader("How it works")
    st.markdown("""
1. Shop information and policies are loaded from `shop_data.json`.
2. The owner pastes a customer message and chooses Friendly or Formal tone.
3. The app tags the message as complaint, order or query.
4. Gemini drafts a reply using the saved shop information as its factual source.
5. The owner edits the draft and saves it to the message log.
6. The dashboard displays message counts by tag.

**Complaint handling:** When a message looks like a complaint, the prompt tells Gemini to refer to the saved refund/replacement policy and never promise an action that the policy does not allow.
""")
