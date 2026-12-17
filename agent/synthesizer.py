"""Structured Pydantic JSON synthesis pass converting raw research notes into a report."""

from __future__ import annotations

import json
from google import genai
from google.genai import types

from schemas.models import MarketResearchReport, TraceStep

SYNTHESIZER_SYSTEM_PROMPT = """You are a Principal Strategy Consultant & Market Intelligence Analyst.
Transform the provided raw agent research notes and execution trace into a clean, deeply structured,
and objective MarketResearchReport JSON object.

Guidelines:
1. Extract every relevant competitor mentioned in the research notes into `competitors`.
2. Ground pricing, features, pros, cons, and source URLs strictly in the gathered research evidence. Never fabricate URLs.
3. For `swot_for_primary`, focus on the first-named product/company in the topic (or the primary market leader if the topic is a broad category).
4. Provide 4 to 6 concrete, actionable `strategic_recommendations` tailored to buyers, founders, or product leaders evaluating this space.
5. Ensure all fields conform strictly to the required JSON schema.
"""


def synthesize_report(
    client: genai.Client,
    topic: str,
    research_notes: str,
    trace: list[TraceStep] | None = None,
    model_name: str = "gemini-2.5-flash",
) -> MarketResearchReport:
    """Synthesize raw multi-step research notes into a validated `MarketResearchReport`.

    Args:
        client: Initialized `google.genai.Client` instance.
        topic: Original user research prompt.
        research_notes: Compiled research dossier from `ResearchOrchestrator`.
        trace: Optional list of `TraceStep` objects to surface verified URLs and tool context.
        model_name: Gemini model identifier (defaults to `gemini-2.5-flash`).

    Returns:
        A validated `MarketResearchReport` Pydantic instance.
    """
    trace_context = ""
    if trace:
        trace_summary = [
            {
                "step": step.step_num,
                "tool": step.tool_name,
                "args": step.tool_args,
                "preview": step.output_preview,
            }
            for step in trace
            if step.action_type == "tool_call"
        ]
        if trace_summary:
            trace_context = (
                "\n\n### Tool Call Audit Trail (for verifying source URLs and facts)\n"
                f"{json.dumps(trace_summary, indent=2, ensure_ascii=False)}"
            )

    user_prompt = (
        f"### Target Research Topic\n{topic.strip()}\n\n"
        f"### Compiled Agent Research Dossier\n{research_notes.strip()}"
        f"{trace_context}"
    )

    response = client.models.generate_content(
        model=model_name,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYNTHESIZER_SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=MarketResearchReport,
            temperature=0.1,
        ),
    )

    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, MarketResearchReport):
        return parsed
    if isinstance(parsed, dict):
        return MarketResearchReport.model_validate(parsed)

    raw_json = (getattr(response, "text", None) or "").strip()
    if not raw_json:
        raise ValueError("Synthesizer received an empty response from Gemini.")

    return MarketResearchReport.model_validate_json(raw_json)
