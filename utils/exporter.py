"""Export utilities converting MarketResearchReport and TraceSteps to Markdown, JSON, and DataFrames."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from schemas.models import MarketResearchReport, TraceStep


def competitors_to_dataframe(report: MarketResearchReport) -> pd.DataFrame:
    """Convert structured competitor profiles into a clean comparison pandas DataFrame."""
    rows: list[dict[str, Any]] = []
    for comp in report.competitors:
        rows.append(
            {
                "Competitor": comp.name,
                "Tagline": comp.tagline,
                "Target Audience": comp.target_audience,
                "Pricing Model": comp.pricing_model,
                "Starting Price": comp.starting_price,
                "Key Features": " • ".join(comp.key_features),
                "Top Pros": " • ".join(comp.pros),
                "Top Cons": " • ".join(comp.cons),
                "Sources": len(comp.source_urls),
            }
        )

    if not rows:
        return pd.DataFrame(
            columns=[
                "Competitor",
                "Tagline",
                "Target Audience",
                "Pricing Model",
                "Starting Price",
                "Key Features",
                "Top Pros",
                "Top Cons",
                "Sources",
            ]
        )
    return pd.DataFrame(rows)


def _escape_md_cell(text: str) -> str:
    """Escape pipe characters and newlines for clean Markdown table rendering."""
    return text.replace("|", "\\|").replace("\n", " ").strip()


def report_to_markdown(
    report: MarketResearchReport,
    trace: list[TraceStep] | None = None,
) -> str:
    """Render a complete executive brief in Markdown format."""
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    primary_name = report.competitors[0].name if report.competitors else "Primary Subject"

    lines: list[str] = [
        f"# Market & Competitive Intelligence Brief: {report.topic}",
        "",
        f"**Generated:** {generated_at} | **Competitors Analyzed:** {len(report.competitors)}",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        "",
        report.executive_summary.strip(),
        "",
        "## 2. Competitor Comparison Matrix",
        "",
    ]

    if report.competitors:
        lines.extend(
            [
                "| Competitor | Target Audience | Pricing Model | Starting Price | Core Differentiator |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for comp in report.competitors:
            top_feature = comp.key_features[0] if comp.key_features else comp.tagline
            lines.append(
                f"| **{_escape_md_cell(comp.name)}** "
                f"| {_escape_md_cell(comp.target_audience)} "
                f"| {_escape_md_cell(comp.pricing_model)} "
                f"| {_escape_md_cell(comp.starting_price)} "
                f"| {_escape_md_cell(top_feature)} |"
            )
        lines.append("")

    lines.extend(["## 3. Detailed Competitor Profiles", ""])
    for comp in report.competitors:
        lines.extend(
            [
                f"### {comp.name}",
                f"> *{comp.tagline}*",
                "",
                f"- **Target Audience:** {comp.target_audience}",
                f"- **Pricing Model:** {comp.pricing_model} ({comp.starting_price})",
                "",
                "**Key Features:**",
            ]
        )
        for feat in comp.key_features:
            lines.append(f"- {feat}")

        lines.extend(["", "**Strengths (Pros):**"])
        for pro in comp.pros:
            lines.append(f"- {pro}")

        lines.extend(["", "**Limitations (Cons):**"])
        for con in comp.cons:
            lines.append(f"- {con}")

        if comp.source_urls:
            lines.extend(["", "**Verified Sources:**"])
            for url in comp.source_urls:
                lines.append(f"- [{url}]({url})")
        lines.append("")

    swot = report.swot_for_primary
    lines.extend(
        [
            f"## 4. SWOT Analysis ({primary_name})",
            "",
            "### Strengths",
            *[f"- {item}" for item in swot.strengths],
            "",
            "### Weaknesses",
            *[f"- {item}" for item in swot.weaknesses],
            "",
            "### Opportunities",
            *[f"- {item}" for item in swot.opportunities],
            "",
            "### Threats",
            *[f"- {item}" for item in swot.threats],
            "",
            "## 5. Strategic Recommendations",
            "",
        ]
    )
    for idx, rec in enumerate(report.strategic_recommendations, start=1):
        lines.append(f"{idx}. {rec}")
    lines.append("")

    if trace:
        lines.extend(
            [
                "---",
                "",
                "## Appendix: Agent Tool-Call Execution Trace",
                "",
                "| Step | Action | Tool / Stage | Arguments | Latency (s) |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for step in trace:
            args_str = _escape_md_cell(json.dumps(step.tool_args, ensure_ascii=False))
            lines.append(
                f"| {step.step_num} "
                f"| `{step.action_type}` "
                f"| `{step.tool_name}` "
                f"| `{args_str}` "
                f"| {step.duration_sec:.2f}s |"
            )
        lines.append("")

    return "\n".join(lines)


def report_to_json(
    report: MarketResearchReport,
    trace: list[TraceStep] | None = None,
) -> str:
    """Serialize the validated report and optional trace into formatted JSON."""
    payload: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "report": report.model_dump(),
        "execution_trace": [step.model_dump() for step in (trace or [])],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)
