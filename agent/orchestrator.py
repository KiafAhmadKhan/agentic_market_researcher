"""Multi-turn ReAct / Function-Calling orchestrator using google-genai."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from google import genai
from google.genai import types

from agent.tools import AVAILABLE_TOOLS, TOOL_REGISTRY
from schemas.models import TraceStep

ORCHESTRATOR_SYSTEM_PROMPT = """You are an autonomous Senior Market & Competitive Intelligence Research Agent.
Your objective is to conduct thorough, multi-step web research on the user's target market, startup, or product comparison query.

Research Methodology:
1. Decompose the query into focused search angles: official product features, pricing tiers, target audience, user pros/cons, and head-to-head comparisons.
2. Call `search_web` to discover authoritative sources (official pricing/docs pages, reputable reviews, developer/user discussions).
3. Call `fetch_webpage_text` on the most informative URLs to verify concrete facts, exact pricing numbers, and technical capabilities.
4. Adapt gracefully: if a webpage returns an HTTP 403/429 or timeout error, immediately pivot to another search result or refine your query.
5. Once you have gathered sufficient, well-verified evidence across all relevant competitors (typically 3 to 6 tool calls), stop calling tools and write a comprehensive, structured research dossier citing exact source URLs, pricing, features, pros, cons, and strategic observations.
"""


@dataclass
class ResearchSessionResult:
    """Container holding the raw research dossier and execution telemetry."""

    topic: str
    research_notes: str
    trace: list[TraceStep] = field(default_factory=list)
    total_duration_sec: float = 0.0
    iterations_used: int = 0
    hit_max_iterations: bool = False


class ResearchOrchestrator:
    """Executes a bounded multi-turn Gemini function-calling loop with step tracing."""

    def __init__(
        self,
        client: genai.Client,
        model_name: str = "gemini-2.5-flash",
        max_iterations: int = 8,
        tools: list[Callable[..., Any]] | None = None,
        on_step: Callable[[TraceStep], None] | None = None,
    ) -> None:
        if max_iterations < 1:
            raise ValueError("max_iterations must be at least 1.")

        self.client = client
        self.model_name = model_name
        self.max_iterations = max_iterations
        self.tools = tools if tools is not None else AVAILABLE_TOOLS
        self.tool_map: dict[str, Callable[..., Any]] = {
            getattr(fn, "__name__", str(idx)): fn for idx, fn in enumerate(self.tools)
        }
        if not self.tool_map:
            self.tool_map = dict(TOOL_REGISTRY)
        self.on_step = on_step

    @staticmethod
    def _format_preview(payload: Any, limit: int = 360) -> str:
        """Create a compact single-string preview for the UI execution trace."""
        if isinstance(payload, str):
            text = payload.strip()
        else:
            try:
                text = json.dumps(payload, ensure_ascii=False, default=str)
            except TypeError:
                text = str(payload)
        if len(text) <= limit:
            return text
        return f"{text[:limit]}... [+{len(text) - limit} chars]"

    def _emit_step(self, trace: list[TraceStep], step: TraceStep) -> None:
        trace.append(step)
        if self.on_step is not None:
            self.on_step(step)

    def _build_model_turn_content(self, response: Any) -> types.Content:
        """Extract the model's Content turn, preserving metadata or falling back cleanly."""
        candidates = getattr(response, "candidates", None)
        if (
            isinstance(candidates, list)
            and len(candidates) > 0
            and getattr(candidates[0], "content", None) is not None
        ):
            return candidates[0].content

        parts: list[types.Part] = []
        for fc in getattr(response, "function_calls", []) or []:
            fc_args = dict(fc.args) if getattr(fc, "args", None) else {}
            parts.append(types.Part.from_function_call(name=fc.name, args=fc_args))
        return types.Content(role="model", parts=parts)

    def run(self, topic: str) -> ResearchSessionResult:
        """Run the autonomous ReAct research loop for a given market topic."""
        session_start = time.perf_counter()
        trace: list[TraceStep] = []
        collected_observations: list[str] = []

        contents: list[types.Content] = [
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(
                        text=(
                            f"Conduct comprehensive competitive & market research on:\n\n"
                            f"{topic.strip()}\n\n"
                            "Use your web search and webpage scraping tools to gather verified "
                            "facts, pricing, features, strengths, weaknesses, and source URLs."
                        )
                    )
                ],
            )
        ]

        config = types.GenerateContentConfig(
            system_instruction=ORCHESTRATOR_SYSTEM_PROMPT,
            tools=self.tools,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.2,
        )

        step_counter = 0
        iterations_used = 0
        final_notes = ""
        hit_max_iterations = False

        for iteration in range(1, self.max_iterations + 1):
            iterations_used = iteration
            turn_start = time.perf_counter()

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config,
            )
            llm_latency = time.perf_counter() - turn_start

            function_calls = list(getattr(response, "function_calls", None) or [])

            if function_calls:
                contents.append(self._build_model_turn_content(response))
                function_response_parts: list[types.Part] = []

                for fc in function_calls:
                    step_counter += 1
                    tool_name = str(fc.name)
                    tool_args = dict(fc.args) if getattr(fc, "args", None) else {}

                    tool_start = time.perf_counter()
                    tool_fn = self.tool_map.get(tool_name)
                    if tool_fn is None:
                        tool_output: Any = (
                            f"ERROR [Unknown Tool]: Tool '{tool_name}' is not registered. "
                            f"Available tools: {list(self.tool_map.keys())}"
                        )
                    else:
                        try:
                            tool_output = tool_fn(**tool_args)
                        except Exception as exc:
                            tool_output = (
                                f"ERROR [Tool Execution Exception]: '{tool_name}' raised "
                                f"{type(exc).__name__}: {exc}. Adapt and try another approach."
                            )
                    tool_duration = round(time.perf_counter() - tool_start, 3)

                    preview = self._format_preview(tool_output)
                    collected_observations.append(
                        f"[{tool_name}({json.dumps(tool_args, default=str)})] -> {preview}"
                    )

                    self._emit_step(
                        trace,
                        TraceStep(
                            step_num=step_counter,
                            action_type="tool_call",
                            tool_name=tool_name,
                            tool_args=tool_args,
                            output_preview=preview,
                            duration_sec=tool_duration,
                        ),
                    )

                    function_response_parts.append(
                        types.Part.from_function_response(
                            name=tool_name,
                            response={"result": tool_output},
                        )
                    )

                contents.append(types.Content(role="user", parts=function_response_parts))
            else:
                step_counter += 1
                final_notes = (getattr(response, "text", None) or "").strip()
                if not final_notes and collected_observations:
                    final_notes = "\n".join(collected_observations)

                self._emit_step(
                    trace,
                    TraceStep(
                        step_num=step_counter,
                        action_type="research_complete",
                        tool_name=self.model_name,
                        tool_args={},
                        output_preview=self._format_preview(
                            final_notes or "Completed evidence gathering."
                        ),
                        duration_sec=round(llm_latency, 3),
                    ),
                )
                break
        else:
            hit_max_iterations = True
            step_counter += 1
            final_notes = (
                "Research stopped at maximum step guardrail. Accumulated tool evidence:\n\n"
                + "\n".join(collected_observations)
            )
            self._emit_step(
                trace,
                TraceStep(
                    step_num=step_counter,
                    action_type="max_iterations_reached",
                    tool_name="guardrail",
                    tool_args={"max_iterations": self.max_iterations},
                    output_preview=(
                        f"Reached max_iterations={self.max_iterations}. "
                        "Proceeding to structured synthesis with collected evidence."
                    ),
                    duration_sec=0.0,
                ),
            )

        total_duration = round(time.perf_counter() - session_start, 3)
        return ResearchSessionResult(
            topic=topic.strip(),
            research_notes=final_notes,
            trace=trace,
            total_duration_sec=total_duration,
            iterations_used=iterations_used,
            hit_max_iterations=hit_max_iterations,
        )
