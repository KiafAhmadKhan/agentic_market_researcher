"""Strict Pydantic v2 schemas for competitor profiling, SWOT analysis, and execution traces."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class CompetitorProfile(BaseModel):
    """Structured profile for a single competitor or product in the analyzed market."""

    name: str = Field(
        ...,
        description="Official name of the product, company, or platform.",
    )
    tagline: str = Field(
        ...,
        description="Concise one-line positioning statement or value proposition.",
    )
    target_audience: str = Field(
        ...,
        description="Primary customer segment, team size, or developer persona.",
    )
    pricing_model: str = Field(
        ...,
        description="Billing structure (e.g., Freemium, Per-seat subscription, Usage-based, Enterprise).",
    )
    starting_price: str = Field(
        ...,
        description="Entry-level paid tier price or free tier summary (e.g., '$20/user/mo', 'Free / $15/mo Pro').",
    )
    key_features: list[str] = Field(
        default_factory=list,
        description="Top 3 to 6 signature capabilities and technical differentiators.",
    )
    pros: list[str] = Field(
        default_factory=list,
        description="Notable strengths, user praise, or competitive advantages.",
    )
    cons: list[str] = Field(
        default_factory=list,
        description="Known limitations, pricing friction, or recurring user complaints.",
    )
    source_urls: list[str] = Field(
        default_factory=list,
        description="Verified source URLs referenced while researching this competitor.",
    )


class SWOTAnalysis(BaseModel):
    """Four-quadrant strategic SWOT breakdown for the primary subject or market leader."""

    strengths: list[str] = Field(
        default_factory=list,
        description="Internal capabilities, moats, and core advantages.",
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="Internal product gaps, cost constraints, or vulnerabilities.",
    )
    opportunities: list[str] = Field(
        default_factory=list,
        description="External market trends, underserved segments, or expansion vectors.",
    )
    threats: list[str] = Field(
        default_factory=list,
        description="External competitive pressures, platform risks, or commoditization threats.",
    )


class MarketResearchReport(BaseModel):
    """Complete structured deliverable synthesized from multi-step agent research."""

    topic: str = Field(
        ...,
        description="The user's original market, startup, or product comparison prompt.",
    )
    executive_summary: str = Field(
        ...,
        description="Concise, high-signal 2-3 paragraph synthesis of market landscape and key takeaways.",
    )
    competitors: list[CompetitorProfile] = Field(
        default_factory=list,
        description="Structured profiles of all major competitors evaluated.",
    )
    swot_for_primary: SWOTAnalysis = Field(
        ...,
        description="SWOT analysis focused on the primary product/company or category leader.",
    )
    strategic_recommendations: list[str] = Field(
        default_factory=list,
        description="Actionable, evidence-backed strategic recommendations for product positioning or buying decisions.",
    )


class TraceStep(BaseModel):
    """Single telemetry record capturing one step in the ReAct tool-use execution loop."""

    step_num: int = Field(..., description="1-indexed sequential step counter.")
    action_type: str = Field(
        ...,
        description="Step category: 'tool_call', 'research_complete', or 'max_iterations_reached'.",
    )
    tool_name: str = Field(
        ...,
        description="Name of the invoked tool or model stage.",
    )
    tool_args: dict[str, Any] = Field(
        default_factory=dict,
        description="Arguments passed to the tool call.",
    )
    output_preview: str = Field(
        ...,
        description="Truncated preview of the tool output or model reasoning.",
    )
    duration_sec: float = Field(
        ...,
        description="Wall-clock execution time for this step in seconds.",
    )
