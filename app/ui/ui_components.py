"""Reusable Streamlit UI widgets — professional dark theme edition.
No nested expanders (Streamlit forbids them).
"""
from __future__ import annotations

import streamlit as st


def status_pill(status: str, label: str = "") -> str:
    status_map = {
        "PASS":        ("status-pass",    "✓", "PASS"),
        "FAIL":        ("status-fail",    "✕", "FAIL"),
        "WARNING":     ("status-warning", "⚠", "WARNING"),
        "PENDING":     ("status-pending", "○", "PENDING"),
        "IN_PROGRESS": ("status-running", "◐", "RUNNING"),
        "RUNNING":     ("status-running", "◐", "RUNNING"),
    }
    css_class, icon, text = status_map.get(status, ("status-pending", "○", status))
    display_label = label or text
    return (
        f'<span class="status-pill {css_class}">'
        f'<span>{icon}</span><span>{display_label}</span></span>'
    )


def status_badge(label: str, status: str) -> None:
    pill = status_pill(status)
    st.markdown(
        f'<div style="display:flex; align-items:center; gap:0.75rem; margin:0.5rem 0;">'
        f'<span style="font-weight:600; color:#E4E4E7;">{label}</span>{pill}</div>',
        unsafe_allow_html=True,
    )


def hero_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<h1 class="hero-title">{title}</h1>'
        f'<p class="hero-subtitle">{subtitle}</p>',
        unsafe_allow_html=True,
    )


def info_card(title: str, value: str, caption: str = "") -> None:
    caption_html = f'<div class="card-caption">{caption}</div>' if caption else ""
    st.markdown(
        f'<div class="custom-card">'
        f'<div class="card-title">{title}</div>'
        f'<div class="card-value">{value}</div>'
        f'{caption_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def agent_status_panel(designer_ok: bool, verifier_ok: bool,
                        mock_mode: bool) -> None:
    c1, c2, c3 = st.columns(3)
    with c1:
        info_card("Designer", "● Ready" if designer_ok else "○ No key",
                   "Groq / GPT-OSS 120B")
    with c2:
        info_card("Verifier", "● Ready" if verifier_ok else "○ No key",
                   "Google Gemini 3.6 Flash Exp")
    with c3:
        info_card("Mode", "🔧 MOCK" if mock_mode else "🌐 LIVE",
                   "Offline" if mock_mode else "Real APIs")


def tool_availability_panel(tools: dict) -> None:
    cols = st.columns(len(tools))
    for col, (name, available) in zip(cols, tools.items()):
        with col:
            status = "PASS" if available else "FAIL"
            label = "Found" if available else "Missing"
            st.markdown(
                f'<div style="text-align:center; padding:0.5rem;">'
                f'<div style="font-size:0.75rem; color:#9CA3AF; margin-bottom:0.4rem; '
                f'text-transform:uppercase; letter-spacing:0.05em;">{name}</div>'
                f'{status_pill(status, label)}</div>',
                unsafe_allow_html=True,
            )


def pipeline_stepper(stages: list) -> None:
    step_html = '<div class="stepper">'
    for name, status in stages:
        if status == "PASS":
            klass, symbol = "step completed", "✓"
        elif status == "FAIL":
            klass, symbol = "step failed", "✕"
        elif status in ("IN_PROGRESS", "RUNNING"):
            klass, symbol = "step active", "◐"
        else:
            klass, symbol = "step", "○"
        step_html += (
            f'<div class="{klass}">'
            f'<div class="step-circle">{symbol}</div>'
            f'<div class="step-label">{name}</div>'
            f'</div>'
        )
    step_html += '</div>'
    st.markdown(step_html, unsafe_allow_html=True)


def _prompt_toggle_area(agent_name: str, prompt_text: str, key: str) -> None:
    if not prompt_text:
        return
    if prompt_text == "(reused from previous attempt)":
        st.info("↻ Reused from previous attempt")
        return
    show = st.toggle(f"👁 Show prompt sent to {agent_name}",
                      key=key, value=False)
    if show:
        st.text_area(
            label=f"{agent_name} prompt",
            value=prompt_text[:3000],
            height=200,
            key=f"{key}_text",
            label_visibility="collapsed",
        )


def render_attempt(record, index: int) -> None:
    is_repair = record.attempt_number > 1
    label_text = f"Attempt {record.attempt_number}"
    if is_repair:
        label_text += " · Repair"

    with st.expander(f"{label_text}  —  {record.final_status}",
                     expanded=(record.final_status == "FAIL")):
        st.markdown(
            f'<div class="attempt-header">'
            f'<div class="attempt-number">{record.attempt_number}</div>'
            f'<div style="flex:1;">'
            f'<div style="font-weight:600; color:#E4E4E7;">'
            f'{"Repair attempt" if is_repair else "Initial generation"}</div>'
            f'<div style="font-size:0.8rem; color:#9CA3AF;">'
            f'Completed in {record.execution_time_seconds:.1f}s</div>'
            f'</div>'
            f'{status_pill(record.final_status)}'
            f'</div>',
            unsafe_allow_html=True,
        )

        stages = [
            ("Lint",       record.lint_status),
            ("Compile",    record.compile_status),
            ("Simulation", record.simulation_status),
            ("Synthesis",  record.yosys_status),
        ]
        pipeline_stepper(stages)

        if record.error_category:
            st.markdown(
                f'<div style="padding:0.75rem 1rem; background:rgba(239,68,68,0.1); '
                f'border-left:3px solid #EF4444; border-radius:8px; margin:0.5rem 0;">'
                f'<span style="color:#F87171; font-weight:600;">Error category:</span> '
                f'<code style="color:#FCA5A5;">{record.error_category}</code>'
                f'</div>',
                unsafe_allow_html=True,
            )

        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "🎨 Designer RTL", "🧪 Verifier Test",
            "🔍 Lint", "⚙️ Compile", "▶ Simulation", "📊 Yosys",
        ])

        with tab1:
            st.caption("Agent A — Groq / GPT-OSS 120B")
            _prompt_toggle_area("Designer", record.designer_prompt,
                                 key=f"designer_prompt_{index}_{record.attempt_number}")
            st.code(record.sanitized_verilog or "(no output)", language="verilog")
            if record.sanitized_verilog:
                st.download_button(
                    "⬇ Download design.v",
                    record.sanitized_verilog,
                    file_name="design.v",
                    mime="text/plain",
                    key=f"dl_v_{index}_{record.attempt_number}",
                    help="The generated Verilog RTL.",
                )

        with tab2:
            st.caption("Agent B — Google Gemini 3.6 Flash Exp")
            _prompt_toggle_area("Verifier", record.verifier_prompt,
                                 key=f"verifier_prompt_{index}_{record.attempt_number}")
            st.code(record.sanitized_testbench or "(no output)", language="python")
            if record.sanitized_testbench:
                st.download_button(
                    "⬇ Download test_design.py",
                    record.sanitized_testbench,
                    file_name="test_design.py",
                    mime="text/plain",
                    key=f"dl_tb_{index}_{record.attempt_number}",
                    help="Independent Cocotb testbench — generated from spec only.",
                )

        with tab3:
            st.text(record.lint_output or "(no output)")

        with tab4:
            st.text(record.compile_output or "(no output)")

        with tab5:
            st.text(record.simulation_output or "(no output)")

        with tab6:
            st.text(record.yosys_output or "(no output)")

        if record.repair_prompt:
            show_repair = st.toggle(
                "🔧 Show repair prompt sent to agent(s)",
                key=f"repair_toggle_{index}_{record.attempt_number}",
                value=False,
            )
            if show_repair:
                st.text_area(
                    label="Repair prompt",
                    value=record.repair_prompt,
                    height=200,
                    key=f"repair_text_{index}_{record.attempt_number}",
                    label_visibility="collapsed",
                )