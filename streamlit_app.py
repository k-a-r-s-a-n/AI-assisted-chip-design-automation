"""Streamlit entrypoint — professional UI, no retry slider, Gemini 3.6 Flash verifier."""
from __future__ import annotations

import os
import uuid

import streamlit as st
from dotenv import load_dotenv

from app.orchestrator import Orchestrator
from app.tools.subprocess_safe import tool_available
from app.ui.styles import inject_css
from app.ui.ui_components import (
    hero_header, info_card, agent_status_panel,
    tool_availability_panel, render_attempt,
)

load_dotenv()

st.set_page_config(
    page_title="Adversarial Verilog Pipeline",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()

for key, default in [
    ("run_dir", None), ("pipeline_result", None),
    ("running", False), ("last_status", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

mock_mode = os.environ.get("MOCK_MODE", "false").lower() == "true"

with st.sidebar:
    st.markdown(
        '<h2 style="background: linear-gradient(135deg, #7C3AED 0%, #EC4899 100%); '
        '-webkit-background-clip: text; -webkit-text-fill-color: transparent; '
        'font-weight: 800; margin-bottom: 1.5rem;">⚡ Control Panel</h2>',
        unsafe_allow_html=True,
    )

    st.markdown("##### ⚙️ Options")
    mock_mode = st.checkbox(
        "🔧 Mock mode",
        value=mock_mode,
        help="Run offline with canned outputs — no API calls made",
    )
    enable_synth = st.checkbox(
        "📊 Yosys synthesis",
        value=True,
        help="Run resource-estimate synthesis (informational only)",
    )

    st.markdown("---")

    st.markdown(
        '<div style="padding: 0.85rem 1rem; background: rgba(124, 58, 237, 0.08); '
        'border-left: 3px solid #7C3AED; border-radius: 8px; margin: 1rem 0;">'
        '<div style="font-size: 0.75rem; font-weight: 600; color: #A78BFA; '
        'text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.35rem;">'
        'Auto-Repair Policy</div>'
        '<div style="font-size: 0.8rem; color: #D4D4D8; line-height: 1.5;">'
        '1 initial attempt + up to 1 targeted repair. Fail-fast on unrecoverable errors.'
        '</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown("##### 🔧 Toolchain")
    tool_availability_panel({
        "iverilog":  tool_available("iverilog"),
        "verilator": tool_available("verilator"),
        "yosys":     tool_available("yosys"),
        "make":      tool_available("make"),
    })

    st.markdown("##### 🤖 Agents")
    designer_ready = bool(os.environ.get("GROQ_API_KEY")) or mock_mode
    verifier_ready = bool(os.environ.get("GEMINI_API_KEY")) or mock_mode
    agent_status_panel(
        designer_ok=designer_ready,
        verifier_ok=verifier_ready,
        mock_mode=mock_mode,
    )

hero_header(
    "Adversarial Verilog Pipeline",
    "Designer <b>(Groq / GPT-OSS 120B)</b> writes RTL from your spec. "
    "Verifier <b>(Google Gemini 3.6 Flash)</b> independently writes a Cocotb "
    "testbench — without ever seeing the Designer's code. Independent "
    "verification reduces shared-model bias.",
)

if not designer_ready and not mock_mode:
    st.warning("⚠ **GROQ_API_KEY** not set — enable Mock mode or add key to `.env`")
if not verifier_ready and not mock_mode:
    st.warning("⚠ **GEMINI_API_KEY** not set — enable Mock mode or add key to `.env`")

st.markdown("##### 📝 Hardware Specification")
spec = st.text_area(
    label="spec_input",
    label_visibility="collapsed",
    height=140,
    placeholder=(
        "Describe your hardware design in plain English...\n\n"
        "Example: A 2-input AND gate with inputs a, b and output y.\n"
        "Example: A 4-bit synchronous up-counter with active-high reset."
    ),
    key="spec_input",
)

col_run, col_status = st.columns([1, 3])
with col_run:
    run_clicked = st.button(
        "🚀 Run Pipeline",
        type="primary",
        disabled=st.session_state.running,
        use_container_width=True,
    )
with col_status:
    if st.session_state.running:
        st.markdown(
            '<div style="padding: 0.6rem 1rem; background: rgba(96, 165, 250, 0.1); '
            'border-radius: 12px; color: #60A5FA; font-weight: 500;">'
            '◐ Pipeline running — this may take 20-60 seconds...</div>',
            unsafe_allow_html=True,
        )

if run_clicked and spec.strip():
    st.session_state.running = True
    run_id = uuid.uuid4().hex[:8]
    run_dir = os.path.join("/tmp/verilog_pipeline_runs", run_id)
    st.session_state.run_dir = run_dir

    orch = Orchestrator(
    run_dir=run_dir,
    mock_mode=mock_mode,
    enable_synthesis=enable_synth,
)
    with st.spinner("⚡ Running adversarial pipeline..."):
        result = orch.run(spec)

    st.session_state.pipeline_result = result
    st.session_state.last_status = result.final_status
    st.session_state.running = False
    st.rerun()

elif run_clicked and not spec.strip():
    st.error("Please enter a hardware specification before running.")

result = st.session_state.pipeline_result
if result is not None:
    st.markdown("---")

    if result.final_status == "PASS":
        st.markdown(
            '<div style="padding: 1.5rem 2rem; background: linear-gradient(135deg, '
            'rgba(34,197,94,0.15) 0%, rgba(19,19,26,0.6) 100%); '
            'border: 1px solid rgba(74,222,128,0.4); border-radius: 16px; '
            'margin: 1rem 0; animation: fadeInUp 0.5s ease-out;">'
            '<div style="display: flex; align-items: center; gap: 1rem;">'
            '<div style="font-size: 2.5rem;">✅</div>'
            '<div>'
            '<div style="font-size: 1.5rem; font-weight: 700; color: #4ADE80;">'
            'Pipeline succeeded</div>'
            '<div style="font-size: 0.9rem; color: #9CA3AF; margin-top: 0.25rem;">'
            'All stages passed — RTL + testbench + lint + compile + simulation</div>'
            '</div></div></div>',
            unsafe_allow_html=True,
        )
    else:
        reason = getattr(result, "failure_reason", "") or "See attempt logs below."
        st.markdown(
            f'<div style="padding: 1.5rem 2rem; background: linear-gradient(135deg, '
            f'rgba(239,68,68,0.15) 0%, rgba(19,19,26,0.6) 100%); '
            f'border: 1px solid rgba(248,113,113,0.4); border-radius: 16px; '
            f'margin: 1rem 0; animation: fadeInUp 0.5s ease-out;">'
            f'<div style="display: flex; align-items: center; gap: 1rem;">'
            f'<div style="font-size: 2.5rem;">❌</div>'
            f'<div>'
            f'<div style="font-size: 1.5rem; font-weight: 700; color: #F87171;">'
            f'Pipeline failed</div>'
            f'<div style="font-size: 0.9rem; color: #D4D4D8; margin-top: 0.25rem;">'
            f'{reason}</div>'
            f'</div></div></div>',
            unsafe_allow_html=True,
        )

    total_time = sum(a.execution_time_seconds for a in result.attempts)
    m1, m2, m3, m4 = st.columns(4)
    with m1: info_card("Attempts", str(len(result.attempts)), "Runs made")
    with m2: info_card("Total time", f"{total_time:.1f}s", "End-to-end")
    with m3: info_card("Status", result.final_status,
                        "Pass" if result.final_status == "PASS" else "Fail")
    with m4: info_card("Agents", "1-2", "Designer + Verifier")

    st.markdown("### 📋 Attempt Details")
    for i, record in enumerate(result.attempts, start=1):
        render_attempt(record, i)

    if result.audit_json_path and os.path.exists(result.audit_json_path):
        st.markdown("---")
        with open(result.audit_json_path) as f:
            audit_json = f.read()
        col_a, col_b = st.columns([1, 2])
        with col_a:
            st.download_button(
                "📥 Download full audit report (JSON)",
                audit_json,
                file_name=f"audit_report_{uuid.uuid4().hex[:6]}.json",
                mime="application/json",
                use_container_width=True,
            )
        with col_b:
            st.caption(
                "The audit contains every prompt, response, tool command, "
                "and output — with all secrets redacted."
            )

st.markdown("---")
st.markdown(
    '<div style="text-align: center; color: #6B7280; font-size: 0.8rem; '
    'padding: 1rem 0;">'
    '⚡ Simulation correctness ≠ silicon correctness · '
    'Yosys stats are resource estimates only</div>',
    unsafe_allow_html=True,
)
