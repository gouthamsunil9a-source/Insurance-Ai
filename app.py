"""INSUREAI — an Indian insurance companion powered by the existing RAG backend."""

from __future__ import annotations

import base64
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import ollama
import streamlit as st
from pypdf import PdfReader

from insurance_calculators import (
    estimate_bike_premium,
    estimate_car_premium,
    estimate_health_cover,
    estimate_life_cover,
    estimate_travel_cover,
)
from rag_engine import generate_answer, load_database, retrieve_documents, stream_answer


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
INDEX_DIR = ROOT / "faiss_index"
ILLUSTRATION_DIR = ROOT / "assets" / "illustrations"
PRODUCT_ILLUSTRATIONS = {
    "Life Insurance": "life.svg",
    "Car Insurance": "car.svg",
    "Bike Insurance": "motorcycle.svg",
    "Commercial Motor Insurance": "motorcycle.svg",
    "Health Insurance": "health.svg",
    "Travel Insurance": "travel.svg",
}
DEMO_SUBSCRIPTION_PLANS = [
    {
        "name": "Essential",
        "monthly": 499,
        "yearly": 4990,
        "description": "Get clear, document-grounded answers to everyday insurance questions.",
        "features": [
            "AI insurance assistant",
            "Answers with PDF source references",
            "Insurance guides and calculators",
        ],
        "highlighted": False,
    },
    {
        "name": "Professional",
        "monthly": 1499,
        "yearly": 14990,
        "description": "A complete workspace for reviewing documents and planning next steps.",
        "features": [
            "Everything in Essential",
            "Policy comparison from indexed PDFs",
            "Claims guides and document checklists",
            "Knowledge-base upload and management",
        ],
        "highlighted": True,
    },
]
NAVIGATION = [
    ("⌂", "Dashboard"),
    ("▣", "Pricing Plans"),
    ("✦", "AI Insurance Assistant"),
    ("♡", "Life Insurance"),
    ("◈", "Car Insurance"),
    ("⌁", "Bike Insurance"),
    ("▣", "Commercial Motor Insurance"),
    ("✚", "Health Insurance"),
    ("✈", "Travel Insurance"),
    ("⇄", "Claims Assistant"),
    ("▤", "Policy Comparison"),
    ("▧", "Insurance Knowledge Base"),
    ("◷", "Chat History"),
    ("◎", "Contact Support"),
    ("⚙", "Settings"),
]

st.set_page_config(
    page_title="INSUREAI | Intelligent Insurance Assistant",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root { --navy:#101b3f; --blue:#315cde; --purple:#8057e8; --cyan:#28c7d9;
                --ink:#192345; --muted:#75809d; --paper:#f5f7fc; --green:#16a879; }
        html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
        .stApp { background:var(--paper); color:var(--ink); }
        [data-testid="stHeader"] { background:rgba(245,247,252,.86); }
        [data-testid="stSidebar"] { background:linear-gradient(180deg,#101b3f 0%,#172653 100%); }
        [data-testid="stSidebar"] * { color:#e8edff; }
        [data-testid="stSidebar"] [data-testid="stRadio"] label { border-radius:12px; padding:7px 10px; }
        [data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:#ffffff16; }
        [data-testid="stSidebar"] input[type="radio"] { accent-color:#28c7d9; }
        [data-testid="stSidebar"] hr { border-color:#ffffff20; }
        [data-testid="stSidebar"] .stButton > button {
            background:#ffffff12;border:1px solid #ffffff28;color:#fff; }
        [data-testid="stSidebar"] .stButton > button p { color:#fff; }
        [data-testid="stSidebar"] .stButton > button:hover { background:#ffffff22;border-color:#ffffff55;color:#fff; }
        .block-container { max-width:1420px; padding-top:1.55rem; padding-bottom:3rem; }
        h1,h2,h3 { font-family:'Manrope',sans-serif; color:var(--navy); letter-spacing:-.035em; }
        h1 { font-weight:800; } h2,h3 { font-weight:750; }
        p, li { color:#5f6b88; }
        .brand { display:flex; align-items:center; gap:11px; padding:10px 4px 23px; }
        .brand-mark { width:42px;height:42px;border-radius:14px;display:grid;place-items:center;
            color:white;font-size:23px;background:linear-gradient(135deg,#28c7d9,#315cde 56%,#8057e8);
            box-shadow:0 10px 25px #315cde55; }
        .brand-name { font:800 21px 'Manrope',sans-serif;letter-spacing:.04em;color:white; }
        .brand-caption { font-size:10px;letter-spacing:.14em;color:#aab8e6;text-transform:uppercase; }
        .side-label { margin:9px 0 5px 8px; color:#8494c6;font-size:10px;font-weight:700;letter-spacing:.15em;text-transform:uppercase; }
        .side-status { border:1px solid #ffffff20;background:#ffffff0b;border-radius:15px;padding:12px;margin:12px 0 4px; }
        .side-status small { color:#aab8e6; }
        .eyebrow { color:#315cde;text-transform:uppercase;font-size:11px;font-weight:800;letter-spacing:.16em; }
        .hero { position:relative; overflow:hidden; min-height:310px; padding:42px 45px;
            border-radius:27px;color:white;background:radial-gradient(circle at 82% 18%,#8057e877,transparent 27%),
            radial-gradient(circle at 65% 100%,#28c7d966,transparent 32%),linear-gradient(115deg,#101b3f,#1d3473 65%,#315cde);
            box-shadow:0 22px 55px #1424522b; }
        .hero:after { content:'';position:absolute; width:380px;height:380px;right:-70px;top:-135px;
            border:1px solid #ffffff25;border-radius:50%;box-shadow:0 0 0 35px #ffffff08,0 0 0 75px #ffffff06; }
        .hero h1 { color:white;font-size:clamp(28px,4vw,47px);max-width:620px;margin:8px 0 10px;line-height:1.15; }
        .hero p { color:#d5ddf6;max-width:570px;font-size:16px; }
        .hero-tag { display:inline-flex;gap:8px;align-items:center;padding:7px 12px;border:1px solid #ffffff38;
            background:#ffffff12;border-radius:30px;font-size:12px;color:#eff4ff; }
        .hero-art { position:absolute;right:8%;bottom:5px;width:245px;height:245px;
            filter:drop-shadow(0 16px 16px #09112b55);
            animation:float 4s ease-in-out infinite; }
        .hero-art img { width:100%;height:100%;object-fit:contain; }
        @keyframes float { 0%,100%{transform:translateY(0)}50%{transform:translateY(-13px)} }
        @keyframes pulse { 0%,100%{opacity:.45}50%{opacity:1} }
        .section-head { margin:30px 0 15px; }
        .section-head h2 { margin:0;font-size:23px; }
        .section-head p { margin:4px 0 0;font-size:13px; }
        .stat-card,.info-card,.feature-card,.chat-panel,.source-card {
            background:white;border:1px solid #e8ecf5;border-radius:19px;
            box-shadow:0 8px 25px #20345d0b; }
        .stat-card { padding:18px 16px;height:116px; }
        .stat-label { color:#77829e;font-size:12px;font-weight:600; }
        .stat-value { font:800 clamp(18px,1.8vw,23px) 'Manrope',sans-serif;color:var(--navy);margin-top:10px;white-space:nowrap; }
        .stat-note { font-size:11px;color:#8390aa;margin-top:3px; }
        .category-card { min-height:229px;padding:13px;position:relative;overflow:hidden;
            background:white;border:1px solid #e8ecf5;border-radius:20px;
            box-shadow:0 8px 25px #20345d0b;transition:transform .22s ease,box-shadow .22s ease; }
        .category-card:hover { transform:translateY(-5px);box-shadow:0 18px 35px #20345d18; }
        .category-visual { height:112px;width:100%;overflow:hidden;border-radius:14px;
            background:linear-gradient(135deg,#eaf5ff,#f0eaff); }
        .category-visual img { width:100%;height:100%;object-fit:cover;display:block; }
        .category-card h3 { font-size:16px;margin:12px 0 4px; }
        .category-card p { min-height:36px;font-size:12px;margin:0 0 10px; }
        .product-hero { display:flex;align-items:center;justify-content:space-between;gap:22px;
            min-height:188px;padding:22px 30px;margin:10px 0 22px;overflow:hidden;
            border:1px solid #e6ebf7;border-radius:23px;
            background:linear-gradient(110deg,#fff 0%,#f0f5ff 58%,#eeeaff 100%);
            box-shadow:0 12px 32px #20345d0c; }
        .product-hero h1 { font-size:clamp(25px,3vw,36px);margin:7px 0 4px; }
        .product-hero p { margin:0;max-width:620px;font-size:14px; }
        .product-hero img { width:270px;height:150px;object-fit:cover;border-radius:16px;flex-shrink:0; }
        .pricing-hero { padding:30px 34px;border-radius:24px;color:#fff;
            background:radial-gradient(circle at 88% 12%,#8057e877,transparent 30%),
            linear-gradient(115deg,#101b3f,#1d3473 68%,#315cde);
            box-shadow:0 18px 42px #14245225; }
        .pricing-hero h1 { color:#fff;margin:7px 0;font-size:clamp(28px,3.8vw,42px); }
        .pricing-hero p { color:#d5ddf6;margin:0;max-width:690px; }
        .plan-card { min-height:390px;padding:24px;background:#fff;border:1px solid #e6ebf5;
            border-radius:20px;box-shadow:0 12px 30px #20345d0d; }
        .plan-card.featured { border:2px solid #715cde;box-shadow:0 16px 38px #684fe51c; }
        .plan-name { color:#101b3f;font:800 21px 'Manrope',sans-serif; }
        .plan-description { min-height:48px;color:#75809d;font-size:13px;margin:9px 0 18px; }
        .plan-price { color:#101b3f;font:800 clamp(30px,3vw,39px) 'Manrope',sans-serif;letter-spacing:-.04em; }
        .plan-period { color:#75809d;font-size:13px;font-weight:600; }
        .plan-billing-note { min-height:34px;color:#75809d;font-size:12px;margin:4px 0 14px; }
        .plan-features { list-style:none;padding:0;margin:13px 0 0; }
        .plan-features li { color:#4e5c7c;font-size:13px;margin:11px 0; }
        .plan-check { color:#16a879;font-weight:800;margin-right:8px; }
        .pricing-faq { background:#fff;border:1px solid #e6ebf5;border-radius:17px;padding:18px 20px; }
        .info-card { padding:21px;height:100%; }
        .info-card h3 { font-size:17px;margin:5px 0 9px; }
        .info-card p { font-size:13px; }
        .info-icon { font-size:23px; }
        .badge { display:inline-block;padding:5px 9px;border-radius:20px;background:#eef2ff;color:#315cde;font-size:11px;font-weight:700; }
        .success-badge { background:#e9f8f2;color:#138c65; }
        .chat-shell { background:white;border:1px solid #e7ebf4;border-radius:22px;padding:18px 20px; }
        .assistant-note { background:linear-gradient(100deg,#eff5ff,#f7f3ff);border-radius:14px;padding:13px 15px;color:#455273;font-size:13px; }
        .source-box { border:1px solid #e8ecf5;border-radius:13px;padding:12px 14px;margin-top:9px;background:#fbfcff; }
        .small-muted { color:#8490a8;font-size:12px; }
        .step-card { border-left:3px solid #315cde;background:white;padding:13px 16px;border-radius:0 13px 13px 0;margin:10px 0;box-shadow:0 5px 18px #20345d0a; }
        .estimate { color:#315cde;font:800 27px 'Manrope',sans-serif; }
        .disclaimer { background:#fff8e9;border:1px solid #f3e5c4;color:#795d21;border-radius:12px;padding:12px 14px;font-size:12px; }
        .stButton > button { border-radius:12px;border:1px solid #e3e8f2;color:#26375f;font-weight:700;transition:all .18s ease; }
        .stButton > button:hover { border-color:#315cde;color:#315cde;transform:translateY(-1px);box-shadow:0 8px 18px #315cde20; }
        .stButton > button p { color:inherit;margin:0; }
        .stButton > button[kind="primary"],.stButton [data-testid="stBaseButton-primary"] {
            background:linear-gradient(110deg,#315cde,#8057e8);border:0;color:#fff; }
        .stButton > button[kind="primary"] p,.stButton [data-testid="stBaseButton-primary"] p { color:#fff; }
        [data-testid="stChatInput"] textarea { border-radius:15px; }
        [data-testid="stExpander"] { border-color:#e5eaf4;border-radius:13px; }
        .footer { text-align:center;color:#95a0b6;font-size:11px;margin-top:35px; }
        @media(max-width:800px) {
            .hero{padding:30px 24px;min-height:290px}.hero-art{right:2%;bottom:0;width:150px;height:150px;opacity:.7}
            .product-hero{padding:18px;gap:12px}.product-hero img{width:38%;height:120px}
            .pricing-hero{padding:24px 20px}.plan-card{min-height:0}
            .block-container{padding-left:1rem;padding-right:1rem}
        }
        @media(prefers-reduced-motion:reduce) { *,*:before,*:after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important} }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_state() -> None:
    st.session_state.setdefault("navigation", "Dashboard")
    st.session_state.setdefault("conversations", [])
    st.session_state.setdefault("active_conversation", None)
    st.session_state.setdefault("chat_category", "General insurance")
    st.session_state.setdefault("last_error", "")


def current_conversation() -> dict[str, Any]:
    active_id = st.session_state.active_conversation
    for conversation in st.session_state.conversations:
        if conversation["id"] == active_id:
            return conversation
    conversation = {"id": str(len(st.session_state.conversations) + 1), "title": "New conversation", "messages": []}
    st.session_state.conversations.insert(0, conversation)
    st.session_state.active_conversation = conversation["id"]
    return conversation


def new_conversation() -> None:
    st.session_state.active_conversation = None


def backend_snapshot() -> dict[str, Any]:
    snapshot: dict[str, Any] = {
        "index": None,
        "metadata": [],
        "faiss_ok": False,
        "ollama_ok": False,
        "ollama_note": "Not checked",
        "faiss_error": "",
    }
    try:
        snapshot["index"], snapshot["metadata"] = load_database()
        snapshot["faiss_ok"] = snapshot["index"] is not None
        if not snapshot["faiss_ok"]:
            snapshot["faiss_error"] = "Index files are missing. Add documents and build the index."
    except (OSError, ValueError, json.JSONDecodeError, RuntimeError) as error:
        snapshot["faiss_error"] = str(error)
    try:
        listing = ollama.list()
        models = listing.get("models", []) if isinstance(listing, dict) else getattr(listing, "models", [])
        installed = {
            str(model.get("model", model.get("name", "")) if isinstance(model, dict)
                else getattr(model, "model", None) or getattr(model, "name", ""))
            for model in models
        }
        missing = [
            model for model in ("llama3.2", "nomic-embed-text")
            if not any(name == model or name.startswith(f"{model}:") for name in installed)
        ]
        snapshot["ollama_ok"] = not missing
        snapshot["ollama_note"] = (
            f"Missing required model(s): {', '.join(missing)}"
            if missing else "Ollama and required models are ready"
        )
    except Exception as error:
        snapshot["ollama_note"] = str(error)
    return snapshot


def stat_card(label: str, value: str, note: str) -> None:
    st.markdown(
        f'<div class="stat-card"><div class="stat-label">{html.escape(label)}</div>'
        f'<div class="stat-value">{html.escape(value)}</div><div class="stat-note">{html.escape(note)}</div></div>',
        unsafe_allow_html=True,
    )


def illustration_source(filename: str) -> str:
    image = ILLUSTRATION_DIR / filename
    encoded = base64.b64encode(image.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def navigate_to(page: str) -> None:
    st.session_state.navigation = page
    st.session_state.pending_navigation = page
    st.rerun()


def render_sidebar() -> str:
    with st.sidebar:
        st.markdown(
            '<div class="brand"><div class="brand-mark">✦</div><div><div class="brand-name">INSUREAI</div>'
            '<div class="brand-caption">Intelligent insurance</div></div></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="side-label">Workspace</div>', unsafe_allow_html=True)
        labels = [f"{icon}  {label}" for icon, label in NAVIGATION]
        current_label = st.session_state.navigation
        current_index = next((i for i, (_, name) in enumerate(NAVIGATION) if name == current_label), 0)
        selected = st.radio(
            "Navigation",
            labels,
            index=None if "main_navigation" in st.session_state else current_index,
            label_visibility="collapsed",
            key="main_navigation",
        )
        page = selected.split("  ", 1)[-1]
        st.session_state.navigation = page
        st.markdown("<hr>", unsafe_allow_html=True)
        if st.button("＋  New conversation", use_container_width=True, key="sidebar_new_chat"):
            new_conversation()
            navigate_to("AI Insurance Assistant")
        st.markdown('<div class="side-label">System status</div>', unsafe_allow_html=True)
        snap = st.session_state.backend
        faiss_color = "#16a879" if snap["faiss_ok"] else "#e2a443"
        ollama_color = "#16a879" if snap["ollama_ok"] else "#e27373"
        st.markdown(
            '<div class="side-status"><div style="font-size:12px;margin-bottom:8px">'
            f'<span style="color:{faiss_color}">●</span> &nbsp;FAISS knowledge index</div>'
            f'<div style="font-size:12px"><span style="color:{ollama_color}">●</span> &nbsp;Ollama AI service</div>'
            '<small>Local AI · Your documents</small></div>',
            unsafe_allow_html=True,
        )
    return page


def render_dashboard(snapshot: dict[str, Any]) -> None:
    st.markdown(
        '<div class="hero"><div class="hero-tag">✦ &nbsp; YOUR PERSONAL INSURANCE COPILOT</div>'
        '<h1>Welcome to Insurance AI Assistant</h1>'
        '<p>Your intelligent insurance companion. Understand your cover, explore your options, '
        'and find document-backed answers with confidence.</p>'
        f'<div style="margin-top:22px" id="assistant"></div><div class="hero-art">'
        f'<img src="{illustration_source("assistant.svg")}" alt="Friendly INSUREAI robot and protection shield"></div></div>',
        unsafe_allow_html=True,
    )
    chat_action, pricing_action, _ = st.columns([1.5, 1.4, 4])
    with chat_action:
        if st.button("✦  Ask your AI assistant", type="primary", key="hero_ask"):
            navigate_to("AI Insurance Assistant")
    with pricing_action:
        if st.button("View subscription plans", key="hero_pricing"):
            navigate_to("Pricing Plans")

    documents = snapshot["metadata"]
    source_names = {str(item.get("source", "")) for item in documents}
    st.markdown('<div class="section-head"><h2>Your insurance workspace</h2><p>Live status from your local knowledge base and AI service</p></div>', unsafe_allow_html=True)
    cols = st.columns(5)
    with cols[0]:
        stat_card("PDF DOCUMENTS", str(len(source_names)), "Indexed source files")
    with cols[1]:
        stat_card("KNOWLEDGE CHUNKS", str(len(documents)), "Searchable passages")
    with cols[2]:
        stat_card("CHAT CONVERSATIONS", str(len(st.session_state.conversations)), "This browser session")
    with cols[3]:
        stat_card("FAISS DATABASE", "Ready" if snapshot["faiss_ok"] else "Needs setup", "Local similarity search")
    with cols[4]:
        stat_card("OLLAMA MODEL", "Connected" if snapshot["ollama_ok"] else "Offline", snapshot["ollama_note"][:32])

    st.markdown('<div class="section-head"><h2>Explore insurance</h2><p>Start with a topic that matters to you</p></div>', unsafe_allow_html=True)
    cards = [
        ("life.svg", "Family life protection", "Life Insurance", "Protect the people and plans that matter most.", "Life Insurance"),
        ("car.svg", "Modern car on a scenic road", "Car Insurance", "Understand motor cover, IDV and your policy.", "Car Insurance"),
        ("motorcycle.svg", "Motorcycle and rider helmet", "Motor Insurance", "Explore bike and commercial motor protection.", "Bike Insurance"),
        ("health.svg", "Doctor and hospital cross", "Health Insurance", "Make sense of health plans and hospital cover.", "Health Insurance"),
        ("travel.svg", "Airplane, mountains and suitcase", "Travel Insurance", "Prepare for your next journey with confidence.", "Travel Insurance"),
    ]
    columns = st.columns(5)
    for column, (image_file, alt_text, title, description, target) in zip(columns, cards):
        with column:
            st.markdown(
                f'<div class="category-card"><div class="category-visual">'
                f'<img src="{illustration_source(image_file)}" alt="{html.escape(alt_text)}" loading="lazy"></div>'
                f'<h3>{html.escape(title)}</h3><p>{html.escape(description)}</p></div>',
                unsafe_allow_html=True,
            )
            if st.button("Explore  →", key=f"explore_{target}", use_container_width=True):
                navigate_to(target)
    st.markdown('<div class="section-head"><h2>Built for clarity</h2><p>Explore tools that help you make informed decisions</p></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="info-card"><div class="info-icon">✧</div><h3>Answers grounded in your PDFs</h3><p>Ask a question and INSUREAI searches your indexed insurance documents before answering.</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="info-card"><div class="info-icon">▤</div><h3>Compare what is documented</h3><p>Review policy excerpts side-by-side. Missing or unclear terms stay clearly marked for your review.</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="info-card"><div class="info-icon">◈</div><h3>Illustrative planning tools</h3><p>Explore simple coverage estimates—not insurer quotes, advice, or claim decisions.</p></div>', unsafe_allow_html=True)


SUGGESTIONS = [
    "What is life insurance?",
    "How does health insurance work?",
    "How do I claim car insurance?",
    "What is comprehensive motor insurance?",
    "What does travel insurance cover?",
    "What are common insurance exclusions?",
]


def answer_question(
    question: str,
    conversation: dict[str, Any],
    snapshot: dict[str, Any],
    category: str = "General insurance",
    stream: bool = False,
) -> None:
    conversation["messages"].append({"role": "user", "content": question})
    if conversation["title"] == "New conversation":
        conversation["title"] = question[:48] + ("…" if len(question) > 48 else "")
    try:
        if not snapshot["faiss_ok"]:
            raise RuntimeError(snapshot["faiss_error"] or "FAISS database is not available.")
        if not snapshot["ollama_ok"]:
            raise RuntimeError("Ollama is not responding. Start Ollama and make sure llama3.2 and nomic-embed-text are available.")
        query = question if category == "General insurance" else f"{category}: {question}"
        documents = retrieve_documents(query, snapshot["index"], snapshot["metadata"])
        if stream and documents:
            st.caption(
                f"Found {len(documents)} relevant passages. Generating a concise answer…"
            )
        answer = (
            st.write_stream(stream_answer(query, documents))
            if stream
            else generate_answer(query, documents)
        )
        conversation["messages"].append(
            {"role": "assistant", "content": answer, "sources": documents}
        )
    except Exception as error:
        conversation["messages"].append(
            {"role": "assistant", "content": f"I couldn't complete that request: {error}", "sources": [], "error": True}
        )


def render_copy_button(text: str) -> None:
    safe_text = base64.b64encode(text.encode("utf-8")).decode("ascii")
    copy_button = (
        f"""<button onclick='navigator.clipboard.writeText(new TextDecoder().decode(Uint8Array.from(atob("{safe_text}"), c=>c.charCodeAt(0)))).then(()=>this.innerText="Copied!").catch(()=>this.innerText="Copy unavailable")'
        style="border:1px solid #e3e8f2;background:#fff;border-radius:9px;padding:6px 11px;color:#315cde;cursor:pointer;font:600 12px DM Sans,sans-serif">
        ⧉ Copy response</button>"""
    )
    if hasattr(st, "iframe"):
        st.iframe(copy_button, height=42)
    else:
        import streamlit.components.v1 as components

        components.html(copy_button, height=42)


def render_chat(snapshot: dict[str, Any]) -> None:
    st.markdown('<div class="eyebrow">YOUR PRIVATE INSURANCE COPILOT</div><h1>AI Insurance Assistant</h1>', unsafe_allow_html=True)
    st.markdown('<div class="assistant-note">✦ &nbsp; Answers are generated from your indexed PDFs. Always review the cited policy wording; this assistant does not provide insurer quotes or claim decisions.</div>', unsafe_allow_html=True)
    conversation = current_conversation()
    st.markdown(f'<p class="small-muted">Conversation · {html.escape(conversation["title"])}</p>', unsafe_allow_html=True)

    if not conversation["messages"]:
        st.markdown('<div class="chat-shell"><h3>What would you like to understand?</h3><p>Ask a question about the documents in your knowledge base.</p></div>', unsafe_allow_html=True)
        suggestion_cols = st.columns(3)
        for i, suggestion in enumerate(SUGGESTIONS):
            with suggestion_cols[i % 3]:
                if st.button(suggestion, key=f"suggestion_{i}", use_container_width=True):
                    with st.chat_message("user", avatar="🧑"):
                        st.markdown(suggestion)
                    with st.chat_message("assistant", avatar="🤖"):
                        with st.spinner("Searching your insurance documents…"):
                            answer_question(suggestion, conversation, snapshot, stream=True)
                    st.rerun()
    _, actions_middle, actions_right = st.columns([4, 1, 1])
    with actions_middle:
        if st.button("Clear chat", key="clear_chat", disabled=not conversation["messages"]):
            conversation["messages"].clear()
            conversation["title"] = "New conversation"
            st.rerun()
    with actions_right:
        if st.button("＋ New chat", key="new_chat"):
            new_conversation()
            st.rerun()
    for index, message in enumerate(conversation["messages"]):
        role = message["role"]
        with st.chat_message(role, avatar="🧑" if role == "user" else "🤖"):
            st.markdown(message["content"])
            if role == "assistant":
                sources = message.get("sources", [])
                if sources:
                    with st.expander(f"📄  Sources from your PDFs ({len(sources)})"):
                        for source in sources:
                            source_name = html.escape(str(source.get("source", "Unknown document")))
                            page = html.escape(str(source.get("page", "—")))
                            st.markdown(
                                f'<div class="source-box"><b>{source_name}</b> <span class="badge">Page {page}</span>'
                                f'<p style="margin:8px 0 0;font-size:12px">{html.escape(str(source.get("text", "")))}</p></div>',
                                unsafe_allow_html=True,
                            )
                if not message.get("error"):
                    b1, b2 = st.columns([1, 5])
                    with b1:
                        render_copy_button(message["content"])
                    with b2:
                        if index == len(conversation["messages"]) - 1 and st.button("↻ Regenerate", key=f"regen_{conversation['id']}"):
                            prompt = next((m["content"] for m in reversed(conversation["messages"][:index]) if m["role"] == "user"), None)
                            if prompt:
                                conversation["messages"].pop(index)
                                conversation["messages"].pop(index - 1)
                                answer_question(prompt, conversation, snapshot, st.session_state.chat_category)
                                st.rerun()
    category_col, _ = st.columns([1, 4])
    with category_col:
        st.selectbox("Question category", ["General insurance", "Life insurance", "Motor insurance", "Health insurance", "Travel insurance"], key="chat_category")
    prompt = st.chat_input("Ask about your insurance documents…")
    if prompt:
        with st.chat_message("user", avatar="🧑"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Searching your insurance documents…"):
                answer_question(
                    prompt,
                    conversation,
                    snapshot,
                    st.session_state.chat_category,
                    stream=True,
                )
        st.rerun()
    if not snapshot["faiss_ok"]:
        st.warning("Your FAISS index is not ready yet. Upload a PDF in Insurance Knowledge Base and build the index.")
    if not snapshot["ollama_ok"]:
        st.caption("Ollama is offline. Start it with `ollama serve`, then install `llama3.2` and `nomic-embed-text`.")


PRODUCT_DETAILS: dict[str, dict[str, Any]] = {
    "Life Insurance": {
        "icon": "♡", "intro": "Life insurance can help provide financial support to people who depend on you.",
        "topics": [
            ("Term insurance", "Provides life cover for a selected period. It generally has no maturity benefit unless the product says otherwise."),
            ("Whole life insurance", "Designed to provide cover for a longer or whole-life period, subject to the actual policy terms."),
            ("Endowment policies", "Combine life cover with a savings or maturity benefit described in the policy."),
            ("Nominee information", "Keep nominee details current and check the insurer's rules for nominations and changes."),
            ("Claim procedures", "Notify the insurer, complete its claim form and submit the requested documents. Follow the policy and insurer instructions."),
        ],
    },
    "Car Insurance": {
        "icon": "🚘", "intro": "Understand the common building blocks of private car insurance in India.",
        "topics": [
            ("Third-party insurance", "Covers specified third-party legal liabilities as defined by the policy; it does not cover damage to your own car."),
            ("Comprehensive insurance", "Typically combines third-party cover with own-damage cover, subject to exclusions and policy wording."),
            ("Own-damage cover", "May cover insured vehicle damage from listed events, as limited by the policy and applicable deductibles."),
            ("IDV", "Insured declared value is an important own-damage sum insured basis. The insurer's schedule and policy explain its application."),
            ("No Claim Bonus", "A renewal benefit linked to claim-free periods. Eligibility and effect are governed by the insurer and policy."),
            ("Motor claim procedure", "Notify the insurer promptly, record the incident, preserve evidence and follow the insurer's inspection and repair process."),
        ],
    },
    "Bike Insurance": {
        "icon": "🏍️", "intro": "Learn about two-wheeler protection, own-damage cover and claim steps.",
        "topics": [
            ("Third-party cover", "Covers specified third-party liabilities as described in the policy."),
            ("Own-damage cover", "Protects the insured bike against listed damage events, within policy limits and exclusions."),
            ("IDV and NCB", "Review the declared value and any no-claim benefit shown in your actual policy schedule."),
            ("Claim procedure", "Contact the insurer, document the incident, submit requested details and wait for its inspection instructions."),
        ],
    },
    "Commercial Motor Insurance": {
        "icon": "▣", "intro": "Commercial vehicle cover depends on vehicle use, class and policy schedule.",
        "topics": [
            ("Third-party liability", "Review the policy's stated third-party cover, permitted vehicle use and limits."),
            ("Own-damage cover", "Check covered perils, declared value, deductibles, geographic limits and exclusions."),
            ("Vehicle use", "Ensure the declared use, permits and vehicle details match the actual commercial operation."),
            ("Claim procedure", "Secure the scene, notify the insurer promptly and follow its survey and documentation instructions."),
        ],
    },
    "Health Insurance": {
        "icon": "✚", "intro": "Health cover terms differ by plan. Read the schedule, benefits and exclusions together.",
        "topics": [
            ("Family floater", "A shared sum insured for covered family members, according to the policy's eligibility rules."),
            ("Individual health policy", "Cover is assigned to an insured person under the particular plan and schedule."),
            ("Cashless hospitalisation", "Available through insurer/TPA processes at eligible network hospitals, subject to authorisation and policy terms."),
            ("Waiting periods", "Some conditions or benefits may have waiting periods stated in the policy."),
            ("Room rent limits", "Check room eligibility and any proportionate deduction or related limits in your policy."),
            ("Health claim procedure", "For planned admission, contact the insurer/TPA in advance; for emergencies, notify them as soon as practical and preserve bills."),
        ],
    },
    "Travel Insurance": {
        "icon": "✈", "intro": "Travel benefits depend on destination, trip dates, selected plan and policy wording.",
        "topics": [
            ("International travel", "Check destination eligibility, emergency assistance, medical limits and exclusions."),
            ("Domestic travel", "Review the journey scope and the benefits included in the selected policy."),
            ("Medical emergencies", "Follow the assistance provider's instructions and retain medical records and bills."),
            ("Lost baggage", "Report loss to the carrier and insurer promptly, and retain the property irregularity report."),
            ("Trip cancellation", "Check the covered reasons, evidence requirements and cancellation limits."),
            ("Travel claims", "Notify the insurer promptly and submit the claim form plus supporting evidence requested by the policy."),
        ],
    },
}


def render_product_page(page: str) -> None:
    product = PRODUCT_DETAILS[page]
    image_file = PRODUCT_ILLUSTRATIONS[page]
    st.markdown(
        f'<div class="product-hero"><div><div class="eyebrow">INSURANCE GUIDE</div>'
        f'<h1>{product["icon"]} &nbsp;{html.escape(page)}</h1>'
        f'<p>{html.escape(product["intro"])} Details vary by insurer and policy.</p></div>'
        f'<img src="{illustration_source(image_file)}" alt="{html.escape(page)} illustration" loading="lazy"></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="section-head"><h2>Understand the essentials</h2><p>General educational information—not a substitute for your policy wording.</p></div>', unsafe_allow_html=True)
    cols = st.columns(2)
    for index, (title, description) in enumerate(product["topics"]):
        with cols[index % 2]:
            st.markdown(f'<div class="info-card" style="margin-bottom:14px"><span class="badge">INSURANCE BASICS</span><h3>{html.escape(title)}</h3><p>{html.escape(description)}</p></div>', unsafe_allow_html=True)
    if page in {"Life Insurance", "Car Insurance", "Bike Insurance", "Health Insurance", "Travel Insurance"}:
        if st.button("Open illustrative calculator →", type="primary", key=f"calculator_{page}"):
            navigate_to("Settings")


def render_pricing() -> None:
    st.markdown(
        '<div class="pricing-hero"><div class="hero-tag">INSUREAI MEMBERSHIP</div>'
        '<h1>Plans for clearer insurance decisions</h1>'
        '<p>Choose a monthly or annual demo plan for exploring INSUREAI’s AI assistant, '
        'document tools and insurance guides.</p></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="disclaimer" style="margin:18px 0"><b>Illustrative demo pricing only.</b> '
        'These INR amounts are sample values, not fetched from an online database, a live offer, '
        'or a confirmed subscription price. Checkout, billing, taxes and plan access controls '
        'are not connected.</div>',
        unsafe_allow_html=True,
    )
    billing_period = st.radio(
        "Billing period",
        ["Monthly", "Yearly"],
        horizontal=True,
        key="pricing_billing_period",
    )
    yearly = billing_period == "Yearly"
    columns = st.columns(len(DEMO_SUBSCRIPTION_PLANS))
    for column, plan in zip(columns, DEMO_SUBSCRIPTION_PLANS):
        monthly_price = plan["monthly"]
        yearly_price = plan["yearly"]
        savings_percent = round(100 * (1 - yearly_price / (monthly_price * 12)))
        price = yearly_price if yearly else monthly_price
        period_label = "year" if yearly else "month"
        billing_note = (
            f"Equivalent to ₹{yearly_price / 12:,.0f}/month · save {savings_percent}%"
            if yearly
            else "Billed monthly · demo amount"
        )
        popular = (
            '<span class="badge success-badge">POPULAR DEMO TIER</span>'
            if plan["highlighted"]
            else '<span class="badge">DEMO TIER</span>'
        )
        feature_list = "".join(
            f'<li><span class="plan-check">✓</span>{html.escape(feature)}</li>'
            for feature in plan["features"]
        )
        featured_class = " featured" if plan["highlighted"] else ""
        with column:
            st.markdown(
                f'<div class="plan-card{featured_class}">{popular}'
                f'<div class="plan-name" style="margin-top:13px">{html.escape(plan["name"])}</div>'
                f'<div class="plan-description">{html.escape(plan["description"])}</div>'
                f'<div><span class="plan-price">₹{price:,.0f}</span>'
                f'<span class="plan-period"> / {period_label}</span></div>'
                f'<div class="plan-billing-note">{html.escape(billing_note)}</div>'
                f'<hr><ul class="plan-features">{feature_list}</ul></div>',
                unsafe_allow_html=True,
            )
            button_label = (
                "Open AI assistant →"
                if plan["name"] == "Essential"
                else "Explore knowledge tools →"
            )
            if st.button(
                button_label,
                key=f"pricing_{plan['name']}",
                type="primary" if plan["highlighted"] else "secondary",
                use_container_width=True,
            ):
                navigate_to(
                    "AI Insurance Assistant"
                    if plan["name"] == "Essential"
                    else "Insurance Knowledge Base"
                )
    with st.expander("Pricing and billing questions"):
        st.markdown(
            "**Are these live subscription prices?** No. They are illustrative demo amounts "
            "because no pricing API or database endpoint has been configured.\n\n"
            "**Can I pay or activate a plan here?** No. There is no checkout, payment processor, "
            "tax calculation or plan-based access control connected.\n\n"
            "**How do I use real prices?** Connect a pricing API or provide approved monthly and "
            "annual amounts before publishing this page."
        )


def render_calculators() -> None:
    st.markdown('<div class="eyebrow">PLANNING TOOLS</div><h1>Illustrative calculators</h1>', unsafe_allow_html=True)
    st.markdown('<div class="disclaimer"><b>Illustrative only:</b> These simple planning estimates are not insurer premiums, quotations, financial advice or a guarantee of available coverage. Actual terms and prices depend on the insurer and your circumstances.</div>', unsafe_allow_html=True)
    calculator = st.selectbox("Choose a calculator", [
        "Life insurance coverage estimator", "Car insurance premium estimator",
        "Bike insurance premium estimator", "Health insurance coverage estimator",
        "Travel insurance coverage estimator",
    ])
    with st.form("calculator_form"):
        if calculator.startswith("Life"):
            income = st.number_input("Annual household income (₹)", min_value=0, value=1200000, step=100000)
            years = st.slider("Income replacement years", 1, 30, 10)
            debt = st.number_input("Outstanding loans (₹)", min_value=0, value=0, step=100000)
            savings = st.number_input("Existing assets to offset (₹)", min_value=0, value=0, step=100000)
            submitted = st.form_submit_button("Estimate cover")
            result = estimate_life_cover(income, years, debt, savings) if submitted else None
        elif calculator.startswith("Car"):
            vehicle_value = st.number_input("Approximate vehicle value (₹)", min_value=0, value=800000, step=50000)
            cover = st.selectbox("Cover type", ["Comprehensive", "Third-party only"])
            submitted = st.form_submit_button("Estimate illustrative range")
            result = estimate_car_premium(vehicle_value, cover == "Comprehensive") if submitted else None
        elif calculator.startswith("Bike"):
            vehicle_value = st.number_input("Approximate bike value (₹)", min_value=0, value=120000, step=10000)
            cover = st.selectbox("Cover type", ["Comprehensive", "Third-party only"])
            submitted = st.form_submit_button("Estimate illustrative range")
            result = estimate_bike_premium(vehicle_value, cover == "Comprehensive") if submitted else None
        elif calculator.startswith("Health"):
            people = st.number_input("Number of people to plan for", min_value=1, max_value=12, value=2)
            city_tier = st.selectbox("Planning context", ["Metro", "Other"])
            submitted = st.form_submit_button("Estimate cover")
            result = estimate_health_cover(people, city_tier == "Metro") if submitted else None
        else:
            travellers = st.number_input("Number of travellers", min_value=1, max_value=20, value=1)
            days = st.number_input("Trip duration (days)", min_value=1, max_value=365, value=10)
            destination = st.selectbox("Destination", ["Domestic", "International"])
            submitted = st.form_submit_button("Estimate cover")
            result = estimate_travel_cover(travellers, days, destination == "International") if submitted else None
    if result is not None:
        st.markdown(f'<div class="info-card" style="margin-top:18px"><span class="badge">ILLUSTRATIVE PLANNING RANGE</span><div class="estimate">{html.escape(result["value"])}</div><p>{html.escape(result["explanation"])}</p></div>', unsafe_allow_html=True)


CLAIM_GUIDES: dict[str, dict[str, Any]] = {
    "Life insurance claim": {
        "steps": ["Notify the insurer and obtain its claim form and document list.", "Submit the completed form, policy details and requested claimant/nominee documents.", "Provide any additional records requested by the insurer and retain acknowledgement.", "Contact the insurer for an official status update; the assistant cannot access claim systems."],
        "docs": ["Policy number / policy schedule", "Claim form and claimant identity proof", "Death certificate (where applicable)", "Medical or other records requested by the insurer", "Bank details and nominee/claimant relationship proof"],
    },
    "Car insurance claim": {
        "steps": ["Make the scene safe and contact emergency services where needed.", "Notify your insurer promptly before repairs; follow its survey instructions.", "Record photographs, vehicle details, incident information and third-party details.", "Submit the claim form, driving/vehicle documents and evidence requested by the insurer."],
        "docs": ["Policy schedule", "Driving licence and vehicle registration certificate", "Claim form and incident details", "Photographs / repair estimate", "Police report or other records if requested"],
    },
    "Motor insurance claim": {
        "steps": ["Protect people first and report the incident to the insurer promptly.", "Do not move or repair the vehicle beyond what is necessary for safety until the insurer advises.", "Provide incident, vehicle and driver information and cooperate with the survey.", "Submit requested evidence and use the insurer's approved process."],
        "docs": ["Policy schedule", "Driving licence and vehicle registration certificate", "Claim form and incident details", "Photographs / repair estimate", "Police report or permit documents if requested"],
    },
    "Health insurance claim": {
        "steps": ["For planned care, contact the insurer/TPA and hospital before admission.", "For an emergency, seek care first and notify the insurer as soon as practical.", "Follow cashless pre-authorisation or reimbursement instructions from the insurer/TPA.", "Keep originals and submit bills, discharge summary and requested medical records."],
        "docs": ["Health policy / e-card", "Pre-authorisation or claim form", "Discharge summary and medical records", "Itemised bills, receipts and prescriptions", "Identity and bank details requested by the insurer"],
    },
    "Travel insurance claim": {
        "steps": ["Contact the insurer's assistance number as soon as practical, especially for medical emergencies.", "Report loss/delay to the airline, carrier or local authorities where relevant.", "Keep receipts, reports, booking records and proof of the covered event.", "Submit the claim through the insurer's stated process and respond to follow-up requests."],
        "docs": ["Policy schedule and trip itinerary", "Claim form and identity proof", "Bills, receipts and medical records (if applicable)", "Carrier/property irregularity report for baggage issues", "Proof of cancellation, delay or other event"],
    },
}


def render_claims() -> None:
    st.markdown('<div class="eyebrow">CLAIMS GUIDE</div><h1>Claims Assistant</h1>', unsafe_allow_html=True)
    st.markdown('<div class="disclaimer">This guide is informational only. INSUREAI is not connected to an insurer or claims platform and cannot submit or track a real claim.</div>', unsafe_allow_html=True)
    claim_type = st.selectbox("What type of claim do you need help with?", list(CLAIM_GUIDES))
    guide = CLAIM_GUIDES[claim_type]
    left, right = st.columns([1.2, 1])
    with left:
        st.markdown('<div class="section-head"><h2>Step-by-step guide</h2></div>', unsafe_allow_html=True)
        for i, instruction in enumerate(guide["steps"], 1):
            st.markdown(f'<div class="step-card"><b style="color:#315cde">Step {i}</b><br>{html.escape(instruction)}</div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="section-head"><h2>Common document checklist</h2></div>', unsafe_allow_html=True)
        for document in guide["docs"]:
            st.checkbox(document, key=f"claim_{claim_type}_{document}")
        st.markdown('<div class="info-card" style="margin-top:16px"><span class="badge">STATUS TRACKING</span><h3>Check with your insurer</h3><p>No live claim is connected here. Use your insurer\'s official website, app, email or helpline for submission and status.</p></div>', unsafe_allow_html=True)
    with st.expander("Frequently asked questions"):
        st.markdown("**Can I submit or track a claim here?** No. This application does not connect to insurer systems.\n\n**Are these document lists exhaustive?** No. Requirements vary; confirm the latest list directly with your insurer.\n\n**What if the event is urgent?** Contact emergency services and your insurer's official assistance channel.")


COMPARE_FIELDS = [
    ("Premium", r"premium|installment|instalment"),
    ("Sum insured / IDV", r"sum insured|sum assured|insured declared value|\bIDV\b"),
    ("Coverage", r"coverage|cover|benefit|insured against"),
    ("Exclusions", r"exclusion|excluded|not covered"),
    ("Waiting periods", r"waiting period|wait period"),
    ("Deductibles", r"deductible|excess|co-payment|copay"),
    ("Policy duration", r"policy period|period of insurance|policy duration|valid from"),
]


def render_comparison(snapshot: dict[str, Any]) -> None:
    st.markdown('<div class="eyebrow">DOCUMENT-BASED REVIEW</div><h1>Policy comparison</h1>', unsafe_allow_html=True)
    st.markdown('<div class="disclaimer">This view surfaces text present in your indexed PDFs; it does not verify policy meaning. Missing values are never inferred. Confirm details in the original policy and schedule.</div>', unsafe_allow_html=True)
    docs = snapshot["metadata"]
    sources = sorted({str(doc.get("source", "")) for doc in docs if doc.get("source")})
    if not sources:
        st.info("No indexed policy documents yet. Add PDFs in the Insurance Knowledge Base.")
        return
    chosen = st.multiselect("Choose up to three indexed documents", sources, default=sources[:2], max_selections=3)
    if not chosen:
        st.caption("Select one or more documents to review.")
        return
    with st.expander("How this comparison works"):
        st.write("The table searches indexed passages for relevant terms and shows matching excerpts with page references. A missing match means only that the indexed text did not contain a matching phrase—not that the policy lacks the benefit.")
    columns = st.columns(len(chosen) + 1)
    columns[0].markdown("**Policy detail**")
    for col, source in zip(columns[1:], chosen):
        col.markdown(f"**{source}**")
    for label, pattern in COMPARE_FIELDS:
        columns[0].markdown(f"**{label}**")
        for col, source in zip(columns[1:], chosen):
            matches = [doc for doc in docs if doc.get("source") == source and re.search(pattern, str(doc.get("text", "")), re.I)]
            if not matches:
                col.markdown('<span class="small-muted">Not found in indexed text</span>', unsafe_allow_html=True)
            else:
                snippet = re.sub(r"\s+", " ", str(matches[0].get("text", ""))).strip()
                col.markdown(f"{html.escape(snippet[:320])}{'…' if len(snippet) > 320 else ''}")
                col.caption(f"Page {matches[0].get('page', '—')} · verify in original")
        st.markdown("---")


def pdf_inventory() -> list[dict[str, Any]]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for path in sorted(DATA_DIR.glob("*.pdf"), key=lambda item: item.name.lower()):
        try:
            page_count = len(PdfReader(str(path)).pages)
            items.append({"name": path.name, "pages": page_count, "error": ""})
        except Exception as error:
            items.append({"name": path.name, "pages": 0, "error": str(error)})
    return items


def rebuild_index() -> tuple[bool, str]:
    try:
        completed = subprocess.run(
            [sys.executable, str(ROOT / "ingest.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=1800,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, str(error)
    output = "\n".join(part for part in (completed.stdout, completed.stderr) if part).strip()
    return completed.returncode == 0, output or f"Ingestion exited with status {completed.returncode}."


def render_knowledge_base(snapshot: dict[str, Any]) -> None:
    st.markdown('<div class="eyebrow">LOCAL DOCUMENT LIBRARY</div><h1>Insurance Knowledge Base</h1>', unsafe_allow_html=True)
    if "ingestion_result" in st.session_state:
        st.success("Knowledge base rebuild completed.")
        st.code(st.session_state.ingestion_result or "Index built successfully.")
    st.markdown('<p>Upload insurance PDFs to index their text for document-grounded answers. Files remain in this project\'s local <code>data/</code> folder.</p>', unsafe_allow_html=True)
    uploaded_files = st.file_uploader("Add insurance documents (PDF)", type=["pdf"], accept_multiple_files=True, key="knowledge_upload")
    if uploaded_files:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        saved = 0
        for uploaded in uploaded_files:
            safe_name = Path(uploaded.name).name
            if not safe_name.lower().endswith(".pdf"):
                st.error(f"Skipped unsupported file: {safe_name}")
                continue
            destination = DATA_DIR / safe_name
            try:
                destination.write_bytes(uploaded.getvalue())
                saved += 1
            except OSError as error:
                st.error(f"Could not save {safe_name}: {error}")
        if saved:
            st.success(f"Saved {saved} PDF file(s). Rebuild the index to make them searchable.")
    items = pdf_inventory()
    indexed = {str(item.get("source", "")) for item in snapshot["metadata"]}
    total_pages = sum(item["pages"] for item in items)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        stat_card("PDF FILES", str(len(items)), "Present in data/")
    with c2:
        stat_card("TOTAL PAGES", str(total_pages), "Readable page count")
    with c3:
        stat_card("INDEXED CHUNKS", str(len(snapshot["metadata"])), "FAISS metadata records")
    with c4:
        stat_card("FAISS STATUS", "Connected" if snapshot["faiss_ok"] else "Not ready", "Local vector index")
    st.markdown('<div class="section-head"><h2>Documents</h2><p>Review, remove or re-index local PDF files</p></div>', unsafe_allow_html=True)
    if not items:
        st.info("No PDFs found. Upload a policy document above to get started.")
    for item in items:
        col1, col2, col3, col4 = st.columns([4, 1, 1.4, 1])
        col1.markdown(f"**📄 {html.escape(item['name'])}**")
        col2.markdown(f"{item['pages']} pages")
        col3.markdown("Indexed" if item["name"] in indexed else "Not indexed")
        if col4.button("Remove", key=f"remove_{item['name']}"):
            try:
                (DATA_DIR / item["name"]).unlink()
                st.success(f"Removed {item['name']}. Rebuild the index to update search results.")
                st.rerun()
            except OSError as error:
                st.error(f"Could not remove {item['name']}: {error}")
    st.markdown('<div class="section-head"><h2>Index management</h2></div>', unsafe_allow_html=True)
    if st.button("⟳  Rebuild FAISS index from PDFs", type="primary", key="rebuild_index"):
        if not items and not snapshot["faiss_ok"]:
            st.warning("Add at least one PDF before building the index.")
        elif any(item["error"] for item in items):
            st.error("One or more PDFs could not be read. Remove or replace unreadable files before rebuilding.")
        else:
            st.session_state.pop("ingestion_result", None)
            with st.status("Reading PDFs and generating Ollama embeddings…", expanded=True) as status:
                ok, log = rebuild_index()
                if ok:
                    status.update(label="Knowledge base rebuilt", state="complete")
                    st.session_state.ingestion_result = log or "Index built successfully."
                    st.rerun()
                else:
                    status.update(label="Index rebuild failed", state="error")
                    st.error("Ingestion failed. Check Ollama is running and nomic-embed-text is installed.")
                    st.code(log[-8000:] if log else "No ingestion output was captured.")
    if snapshot["faiss_error"]:
        st.caption(f"FAISS status: {snapshot['faiss_error']}")
    with st.expander("Ingestion guidance"):
        st.write("PDF text extraction and Ollama embeddings run locally. Scanned PDFs without selectable text may produce no chunks. Rebuild uses the existing `ingest.py` pipeline; the previous index is retained if ingestion fails before it is written.")


def render_history() -> None:
    st.markdown('<div class="eyebrow">YOUR RECENT QUESTIONS</div><h1>Chat history</h1>', unsafe_allow_html=True)
    if not st.session_state.conversations:
        st.info("Your conversations will appear here during this browser session.")
        if st.button("Start a conversation", type="primary"):
            navigate_to("AI Insurance Assistant")
        return
    for conversation in st.session_state.conversations:
        with st.container(border=True):
            col1, col2 = st.columns([5, 1])
            col1.markdown(f"**{html.escape(conversation['title'])}**")
            col1.caption(f"{len(conversation['messages']) // 2} question(s) · session-only history")
            if col2.button("Open", key=f"open_history_{conversation['id']}"):
                st.session_state.active_conversation = conversation["id"]
                navigate_to("AI Insurance Assistant")
            for message in conversation["messages"][-2:]:
                st.markdown(f"**{'You' if message['role'] == 'user' else 'INSUREAI'}:** {html.escape(message['content'][:300])}")


def render_support() -> None:
    st.markdown('<div class="eyebrow">WE’RE HERE TO HELP</div><h1>Contact support</h1>', unsafe_allow_html=True)
    st.markdown('<div class="assistant-note">INSUREAI is a local document assistant, not an insurance intermediary. For policy servicing, claims, or coverage decisions, contact the insurer listed on your policy documents.</div>', unsafe_allow_html=True)
    a, b = st.columns(2)
    with a:
        st.markdown('<div class="info-card"><div class="info-icon">▧</div><h3>Need help with this app?</h3><p>Check that Ollama is running, both required models are installed, and your PDF index has been built.</p><code>ollama serve</code><br><code>ollama pull llama3.2</code><br><code>ollama pull nomic-embed-text</code></div>', unsafe_allow_html=True)
    with b:
        st.markdown("<div class=\"info-card\"><div class=\"info-icon\">◎</div><h3>Need help with a policy?</h3><p>Use the contact details on the insurer's official website or policy schedule. Keep your policy number handy when contacting them.</p></div>", unsafe_allow_html=True)
    with st.expander("Troubleshooting"):
        st.write("If answers cannot be generated, verify that Ollama is installed and responding locally. If no sources appear, upload text-readable PDFs and rebuild the FAISS index. Avoid uploading confidential documents to shared devices.")


def render_settings(snapshot: dict[str, Any]) -> None:
    st.markdown('<div class="eyebrow">PREFERENCES & STATUS</div><h1>Settings</h1>', unsafe_allow_html=True)
    st.markdown('<div class="section-head"><h2>Local AI services</h2></div>', unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        st.markdown(f'<div class="info-card"><span class="badge {"success-badge" if snapshot["ollama_ok"] else ""}">{"CONNECTED" if snapshot["ollama_ok"] else "OFFLINE"}</span><h3>Ollama service</h3><p>{html.escape(snapshot["ollama_note"][:300])}</p><p><b>Chat model:</b> llama3.2<br><b>Embedding model:</b> nomic-embed-text</p></div>', unsafe_allow_html=True)
    with right:
        index_detail = snapshot["faiss_error"] or f"{len(snapshot['metadata'])} indexed chunks available."
        st.markdown(f'<div class="info-card"><span class="badge {"success-badge" if snapshot["faiss_ok"] else ""}">{"CONNECTED" if snapshot["faiss_ok"] else "NOT READY"}</span><h3>FAISS index</h3><p>{html.escape(index_detail)}</p><p>Index: <code>faiss_index/insurance.index</code></p></div>', unsafe_allow_html=True)
    render_calculators()
    with st.expander("Privacy and session data"):
        st.write("Uploaded documents and the FAISS index are stored in this project directory. Conversation history is held in Streamlit session state and is not saved to an insurer system. Follow your organisation's rules before uploading sensitive documents.")


def main() -> None:
    inject_styles()
    init_state()
    pending_page = st.session_state.pop("pending_navigation", None)
    if pending_page:
        st.session_state.navigation = pending_page
        st.session_state.main_navigation = next(
            f"{icon}  {label}" for icon, label in NAVIGATION if label == pending_page
        )
    st.session_state.backend = backend_snapshot()
    page = render_sidebar()
    snapshot = st.session_state.backend
    if page == "Dashboard":
        render_dashboard(snapshot)
    elif page == "Pricing Plans":
        render_pricing()
    elif page == "AI Insurance Assistant":
        render_chat(snapshot)
    elif page in PRODUCT_DETAILS:
        render_product_page(page)
    elif page == "Claims Assistant":
        render_claims()
    elif page == "Policy Comparison":
        render_comparison(snapshot)
    elif page == "Insurance Knowledge Base":
        render_knowledge_base(snapshot)
    elif page == "Chat History":
        render_history()
    elif page == "Contact Support":
        render_support()
    elif page == "Settings":
        render_settings(snapshot)
    else:
        st.info("This section is not available.")
    st.markdown('<div class="footer">INSUREAI · Informational guidance only · Always refer to your insurer and policy documents</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
