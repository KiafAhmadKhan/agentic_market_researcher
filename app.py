"""Dark-mode Streamlit dashboard for the Agentic Competitor & Market Research Assistant."""

from __future__ import annotations

import json
import os

import streamlit as st
from dotenv import load_dotenv
from google import genai

from agent.orchestrator import ResearchOrchestrator
from agent.synthesizer import synthesize_report
from schemas.models import MarketResearchReport, TraceStep
from utils.demo_data import DEFAULT_DEMO_TOPIC, get_demo_research_bundle
from utils.exporter import (
    competitors_to_dataframe,
    report_to_json,
    report_to_markdown,
)

load_dotenv()

SAMPLE_PRESETS: list[str] = [
    "AI Code Editors: Cursor vs Windsurf vs GitHub Copilot",
    "Vector Databases: Pinecone vs Weaviate vs Qdrant",
    "AI Meeting Assistants: Otter.ai vs Fireflies.ai vs Granola",
    "Cloud Data Warehouses: Snowflake vs Databricks vs BigQuery",
]

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2.5rem;
    }
    .hero-badge {
        display: inline-block;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.03em;
        background: rgba(56, 189, 248, 0.14);
        color: #38BDF8;
        border: 1px solid rgba(56, 189, 248, 0.35);
        margin-bottom: 0.5rem;
    }
    .swot-card {
        background-color: #111827;
        border: 1px solid #1F2937;
        border-radius: 0.75rem;
        padding: 1.15rem 1.25rem;
        height: 100%;
        margin-bottom: 1rem;
    }
    .swot-strengths { border-top: 3px solid #10B981; }
    .swot-weaknesses { border-top: 3px solid #F59E0B; }
    .swot-opportunities { border-top: 3px solid #38BDF8; }
    .swot-threats { border-top: 3px solid #EF4444; }
    .price-pill {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 0.4rem;
        font-size: 0.82rem;
        font-weight: 600;
        background: rgba(16, 185, 129, 0.14);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
</style>
"""


def _init_session_state() -> None:
    if "prompt_input" not in st.session_state:
        st.session_state["prompt_input"] = DEFAULT_DEMO_TOPIC
    if "report" not in st.session_state:
        st.session_state["report"] = None
    if "trace" not in st.session_state:
        st.session_state["trace"] = []
    if "total_duration" not in st.session_state:
        st.session_state["total_duration"] = 0.0
    if "run_mode" not in st.session_state:
        st.session_state["run_mode"] = ""


def _render_sidebar() -> tuple[str, bool, int]:
    with st.sidebar:
        st.markdown("## ⚙️ Agent Configuration")

        env_key = os.getenv("GEMINI_API_KEY", "")
        api_key = st.text_input(
            "GEMINI_API_KEY",
            value=env_key,
            type="password",
            placeholder="XYX",
            help="Auto-loaded from .env if present. Not required when Demo Mode is enabled.",
        )

        demo_mode = st.toggle(
            "Demo Mode (Offline Sample Run)",
            value=not bool(env_key),
            help="Run a realistic pre-recorded multi-step agent trace without an API key or internet access.",
        )

        max_steps = st.slider(
            "Max Agent Steps",
            min_value=3,
            max_value=10,
            value=8,
            help="Hard guardrail limiting maximum ReAct reasoning/tool turns.",
        )

        st.divider()
        st.markdown("### 💡 Sample Research Presets")
        for idx, preset in enumerate(SAMPLE_PRESETS):
            if st.button(preset, key=f"preset_{idx}", use_container_width=True):
                st.session_state["prompt_input"] = preset
                st.rerun()

        st.divider()
        st.caption(
            "Model: `gemini-2.5-flash` · SDK: `google-genai` · "
            "Tools: DuckDuckGo Search + BeautifulSoup4"
        )

    return api_key.strip(), demo_mode, max_steps


def _render_swot_quadrant(title: str, css_modifier: str, items: list[str]) -> None:
    bullet_html = "".join(f"<li>{item}</li>" for item in items) if items else "<li>No items noted.</li>"
    st.markdown(
        f"""
        <div class="swot-card {css_modifier}">
            <h4 style="margin-top:0; margin-bottom:0.65rem;">{title}</h4>
            <ul style="margin-bottom:0; padding-left:1.2rem; line-height:1.55;">
                {bullet_html}
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_results(
    report: MarketResearchReport,
    trace: list[TraceStep],
    total_duration: float,
    run_mode: str,
) -> None:
    tool_calls_count = sum(1 for step in trace if step.action_type == "tool_call")
    unique_sources = {
        url for comp in report.competitors for url in comp.source_urls if url.strip()
    }

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Competitors Analyzed", len(report.competitors))
    m2.metric("Agent Tool Calls", tool_calls_count)
    m3.metric("Verified Sources", len(unique_sources))
    m4.metric("Execution Time", f"{total_duration:.2f}s", delta=run_mode, delta_color="off")

    # Export Bar
    md_content = report_to_markdown(report, trace)
    json_content = report_to_json(report, trace)
    safe_slug = "".join(c if c.isalnum() else "_" for c in report.topic.lower()).strip("_")[:48] or "report"

    exp_col1, exp_col2, _ = st.columns([1.4, 1.4, 3.2])
    with exp_col1:
        st.download_button(
            label="📄 Download Markdown Brief (.md)",
            data=md_content,
            file_name=f"{safe_slug}_brief.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with exp_col2:
        st.download_button(
            label="🗂️ Download Structured Data (.json)",
            data=json_content,
            file_name=f"{safe_slug}_data.json",
            mime="application/json",
            use_container_width=True,
        )

    tab1, tab2, tab3 = st.tabs(
        [
            "📊 Comparison Matrix & Executive Summary",
            "🎯 SWOT & Strategy",
            "🔍 Live Agent Tool-Call Trace",
        ]
    )

    with tab1:
        st.subheader("Executive Summary")
        st.info(report.executive_summary)

        st.subheader("Competitor Comparison Matrix")
        df = competitors_to_dataframe(report)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.subheader("Competitor Deep-Dive Cards")
        cols = st.columns(2)
        for idx, comp in enumerate(report.competitors):
            with cols[idx % 2]:
                with st.container(border=True):
                    header_left, header_right = st.columns([2.2, 1.3])
                    with header_left:
                        st.markdown(f"#### {comp.name}")
                        st.caption(comp.tagline)
                    with header_right:
                        st.markdown(
                            f'<div style="text-align:right;"><span class="price-pill">{comp.starting_price}</span></div>',
                            unsafe_allow_html=True,
                        )

                    st.markdown(f"**Target Audience:** {comp.target_audience}")
                    st.markdown(f"**Pricing Model:** {comp.pricing_model}")

                    st.markdown("**Key Features:**")
                    for feat in comp.key_features:
                        st.markdown(f"- {feat}")

                    p_col, c_col = st.columns(2)
                    with p_col:
                        st.markdown("**Pros:**")
                        for pro in comp.pros:
                            st.markdown(f"- ✅ {pro}")
                    with c_col:
                        st.markdown("**Cons:**")
                        for con in comp.cons:
                            st.markdown(f"- ⚠️ {con}")

                    if comp.source_urls:
                        links_md = " · ".join(f"[Source {i + 1}]({u})" for i, u in enumerate(comp.source_urls))
                        st.markdown(f"**Sources:** {links_md}")

    with tab2:
        primary_subject = report.competitors[0].name if report.competitors else report.topic
        st.subheader(f"SWOT Analysis — {primary_subject}")

        swot = report.swot_for_primary
        row1_col1, row1_col2 = st.columns(2)
        with row1_col1:
            _render_swot_quadrant("💪 Strengths", "swot-strengths", swot.strengths)
        with row1_col2:
            _render_swot_quadrant("🩹 Weaknesses", "swot-weaknesses", swot.weaknesses)

        row2_col1, row2_col2 = st.columns(2)
        with row2_col1:
            _render_swot_quadrant("🚀 Opportunities", "swot-opportunities", swot.opportunities)
        with row2_col2:
            _render_swot_quadrant("🛡️ Threats", "swot-threats", swot.threats)

        st.divider()
        st.subheader("Strategic Recommendations")
        for idx, rec in enumerate(report.strategic_recommendations, start=1):
            st.markdown(f"**{idx}.** {rec}")

    with tab3:
        st.subheader("Autonomous ReAct Tool-Call Execution Trace")
        st.caption(
            "Every search query, scraped URL, error recovery pivot, and synthesis turn executed by the agent."
        )

        if not trace:
            st.warning("No trace steps recorded for this session.")
        else:
            for step in trace:
                icon = (
                    "🔎"
                    if step.tool_name == "search_web"
                    else "🌐"
                    if step.tool_name == "fetch_webpage_text"
                    else "🛑"
                    if step.action_type == "max_iterations_reached"
                    else "🧠"
                )
                label = (
                    f"Step {step.step_num} · {icon} `{step.tool_name}` "
                    f"({step.action_type}) — {step.duration_sec:.2f}s"
                )
                with st.expander(label, expanded=(step.step_num <= 2)):
                    c1, c2 = st.columns([1, 3])
                    with c1:
                        st.markdown(f"**Action Type:** `{step.action_type}`")
                        st.markdown(f"**Latency:** `{step.duration_sec:.3f}s`")
                    with c2:
                        st.markdown("**Tool Arguments:**")
                        st.code(json.dumps(step.tool_args, indent=2), language="json")
                    st.markdown("**Output Preview:**")
                    st.text(step.output_preview)


def main() -> None:
    st.set_page_config(
        page_title="Agentic Market Researcher",
        page_icon="🧭",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    _init_session_state()

    api_key, demo_mode, max_steps = _render_sidebar()

    st.markdown('<span class="hero-badge">GEMINI 2.5 FLASH · AUTONOMOUS RESEARCH AGENT</span>', unsafe_allow_html=True)
    st.title("Agentic Competitor & Market Research Assistant")
    st.markdown(
        "Enter a product comparison, startup niche, or market domain. The agent autonomously plans web searches, "
        "scrapes live pages, adapts around blocked URLs, and synthesizes a structured executive brief."
    )

    prompt = st.text_area(
        "Research Target or Market Question",
        key="prompt_input",
        height=85,
        placeholder="e.g., AI Code Editors: Cursor vs Windsurf vs GitHub Copilot",
    )

    col_run, col_mode_info = st.columns([1.4, 3.6])
    with col_run:
        run_clicked = st.button("🚀 Run Research Agent", type="primary", use_container_width=True)
    with col_mode_info:
        if demo_mode:
            st.caption("🟡 **Offline Demo Mode active** — uses built-in sample trace & structured report.")
        else:
            st.caption("🟢 **Live Research Mode active** — executes real-time DuckDuckGo searches & web scraping.")

    if run_clicked:
        cleaned_prompt = (prompt or "").strip()
        if not cleaned_prompt:
            st.error("Please enter a target product, startup, or market domain before running the agent.")
        elif demo_mode:
            with st.status("Running Offline Demo Simulation...", expanded=True) as status:
                st.write("Loading simulated multi-turn tool-call trace...")
                report, trace, total_duration = get_demo_research_bundle(cleaned_prompt)
                st.write(f"Loaded {len(trace)} execution trace steps and validated Pydantic schema.")
                status.update(label="Demo Research Complete!", state="complete", expanded=False)

            st.session_state["report"] = report
            st.session_state["trace"] = trace
            st.session_state["total_duration"] = total_duration
            st.session_state["run_mode"] = "Offline Demo"
        else:
            if not api_key:
                st.error("Missing `GEMINI_API_KEY`. Enter your key in the sidebar or toggle Demo Mode.")
            else:
                try:
                    client = genai.Client(api_key=api_key)

                    with st.status("Autonomous Agent Researching Market...", expanded=True) as status:

                        def handle_step(step: TraceStep) -> None:
                            if step.action_type == "tool_call":
                                st.write(
                                    f"**Step {step.step_num}:** `{step.tool_name}` "
                                    f"with `{json.dumps(step.tool_args)}` ({step.duration_sec:.2f}s)"
                                )
                            elif step.action_type == "max_iterations_reached":
                                st.warning(
                                    f"**Step {step.step_num}:** Reached max step limit ({max_steps}); "
                                    "synthesizing gathered evidence."
                                )
                            else:
                                st.write(
                                    f"**Step {step.step_num}:** Evidence collection complete "
                                    f"({step.duration_sec:.2f}s)."
                                )

                        orchestrator = ResearchOrchestrator(
                            client=client,
                            model_name="gemini-2.5-flash",
                            max_iterations=max_steps,
                            on_step=handle_step,
                        )
                        session_result = orchestrator.run(cleaned_prompt)

                        st.write("Synthesizing structured Pydantic report via `gemini-2.5-flash`...")
                        report = synthesize_report(
                            client=client,
                            topic=cleaned_prompt,
                            research_notes=session_result.research_notes,
                            trace=session_result.trace,
                            model_name="gemini-2.5-flash",
                        )
                        status.update(
                            label=f"Research Complete ({session_result.total_duration_sec:.2f}s)!",
                            state="complete",
                            expanded=False,
                        )

                    st.session_state["report"] = report
                    st.session_state["trace"] = session_result.trace
                    st.session_state["total_duration"] = session_result.total_duration_sec
                    st.session_state["run_mode"] = "Live Gemini Agent"

                except Exception as exc:
                    st.error(f"Agent execution failed: {type(exc).__name__}: {exc}")

    if st.session_state["report"] is not None:
        st.divider()
        _render_results(
            report=st.session_state["report"],
            trace=st.session_state["trace"],
            total_duration=st.session_state["total_duration"],
            run_mode=st.session_state["run_mode"],
        )


if __name__ == "__main__":
    main()

