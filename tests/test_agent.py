"""Mocked unit test suite covering orchestrator loops, guardrails, tools, schemas, and exports."""

from __future__ import annotations

import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import requests

from agent.orchestrator import ResearchOrchestrator
from agent.synthesizer import synthesize_report
from agent.tools import fetch_webpage_text, search_web
from schemas.models import (
    CompetitorProfile,
    MarketResearchReport,
    SWOTAnalysis,
)
from utils.demo_data import get_demo_research_bundle
from utils.exporter import competitors_to_dataframe, report_to_json, report_to_markdown


def _make_function_call_response(name: str, args: dict) -> SimpleNamespace:
    """Create a lightweight mock Gemini response containing a single function call."""
    fc = SimpleNamespace(name=name, args=args)
    return SimpleNamespace(
        function_calls=[fc],
        text=None,
        candidates=[],
    )


def _make_text_response(text: str, parsed: object = None) -> SimpleNamespace:
    """Create a lightweight mock Gemini response containing final text or parsed schema."""
    return SimpleNamespace(
        function_calls=[],
        text=text,
        parsed=parsed,
        candidates=[],
    )


class TestAgentOrchestratorAndPipeline(unittest.TestCase):
    """Comprehensive tests for multi-turn tool use, guardrails, error handling, and exports."""

    def test_multiturn_function_calling_loop(self) -> None:
        """Verify two-turn ReAct execution: tool call turn followed by final synthesis notes."""
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            _make_function_call_response(
                "mock_search",
                {"query": "Cursor vs Windsurf pricing"},
            ),
            _make_text_response(
                "Dossier: Cursor Pro is $20/mo and Windsurf Pro is $15/mo."
            ),
        ]

        def mock_search(query: str) -> list[dict[str, str]]:
            return [{"title": "Pricing", "url": "https://example.com", "snippet": query}]

        orchestrator = ResearchOrchestrator(
            client=mock_client,
            max_iterations=5,
            tools=[mock_search],
        )
        result = orchestrator.run("Cursor vs Windsurf")

        self.assertEqual(mock_client.models.generate_content.call_count, 2)
        self.assertFalse(result.hit_max_iterations)
        self.assertEqual(result.iterations_used, 2)
        self.assertIn("Cursor Pro is $20/mo", result.research_notes)

        self.assertEqual(len(result.trace), 2)
        self.assertEqual(result.trace[0].action_type, "tool_call")
        self.assertEqual(result.trace[0].tool_name, "mock_search")
        self.assertEqual(result.trace[0].tool_args, {"query": "Cursor vs Windsurf pricing"})
        self.assertEqual(result.trace[1].action_type, "research_complete")

        # Confirm conversation contents passed on turn 2 include user prompt, model call, and tool response
        second_call_kwargs = mock_client.models.generate_content.call_args_list[1].kwargs
        contents_sent = second_call_kwargs["contents"]
        self.assertEqual(len(contents_sent), 3)
        self.assertEqual(contents_sent[0].role, "user")
        self.assertEqual(contents_sent[1].role, "model")
        self.assertEqual(contents_sent[2].role, "user")

    def test_max_iterations_guardrail_enforced(self) -> None:
        """Verify orchestrator terminates cleanly when model keeps requesting tools past max_iterations."""
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = _make_function_call_response(
            "loop_tool",
            {"q": "endless"},
        )

        def loop_tool(q: str) -> str:
            return f"Result for {q}"

        orchestrator = ResearchOrchestrator(
            client=mock_client,
            max_iterations=3,
            tools=[loop_tool],
        )
        result = orchestrator.run("Infinite loop test")

        self.assertTrue(result.hit_max_iterations)
        self.assertEqual(result.iterations_used, 3)
        self.assertEqual(mock_client.models.generate_content.call_count, 3)
        self.assertEqual(result.trace[-1].action_type, "max_iterations_reached")
        self.assertIn("maximum step guardrail", result.research_notes)

    def test_graceful_tool_exception_and_http_error_handling(self) -> None:
        """Verify orchestrator catches tool exceptions and tools handle HTTP 403/timeout gracefully."""
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            _make_function_call_response("exploding_tool", {"target": "bad"}),
            _make_text_response("Recovered after tool failure."),
        ]

        def exploding_tool(target: str) -> str:
            raise RuntimeError(f"Connection reset for {target}")

        orchestrator = ResearchOrchestrator(
            client=mock_client,
            max_iterations=4,
            tools=[exploding_tool],
        )
        result = orchestrator.run("Resilience test")

        self.assertFalse(result.hit_max_iterations)
        self.assertEqual(result.trace[0].action_type, "tool_call")
        self.assertIn("ERROR [Tool Execution Exception]", result.trace[0].output_preview)
        self.assertEqual(result.research_notes, "Recovered after tool failure.")

        # Direct HTTP 403 and Timeout tests on fetch_webpage_text
        with patch("agent.tools.requests.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.status_code = 403
            mock_get.return_value = mock_resp
            err_403 = fetch_webpage_text("https://blocked-site.example.com/pricing")
            self.assertIn("ERROR [HTTP 403 Forbidden]", err_403)

            mock_get.side_effect = requests.exceptions.Timeout("Timed out")
            err_timeout = fetch_webpage_text("https://slow-site.example.com")
            self.assertIn("ERROR [Timeout]", err_timeout)

        # Direct exception handling test on search_web
        with patch("agent.tools.DDGS") as mock_ddgs:
            mock_ddgs.return_value.__enter__.side_effect = RuntimeError("DDG rate limit")
            search_res = search_web("test query")
            self.assertEqual(len(search_res), 1)
            self.assertIn("error", search_res[0])

    def test_pydantic_validation_synthesizer_and_markdown_exporter(self) -> None:
        """Verify Pydantic MarketResearchReport schema, synthesizer parsing, and Markdown/JSON export."""
        demo_report, demo_trace, _ = get_demo_research_bundle("AI Code Editors Benchmark")

        # Validate round-trip JSON serialization and Pydantic v2 validation
        raw_json = demo_report.model_dump_json()
        revalidated = MarketResearchReport.model_validate_json(raw_json)
        self.assertEqual(revalidated.topic, "AI Code Editors Benchmark")
        self.assertEqual(len(revalidated.competitors), 3)
        self.assertIsInstance(revalidated.competitors[0], CompetitorProfile)
        self.assertIsInstance(revalidated.swot_for_primary, SWOTAnalysis)

        # Verify synthesize_report consumes raw JSON response cleanly
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = _make_text_response(
            text=raw_json,
            parsed=None,
        )
        synthesized = synthesize_report(
            client=mock_client,
            topic="AI Code Editors Benchmark",
            research_notes="Sample notes",
            trace=demo_trace,
        )
        self.assertEqual(synthesized.topic, "AI Code Editors Benchmark")
        self.assertEqual(len(synthesized.competitors), 3)

        # Verify DataFrame, Markdown, and JSON exporters
        df = competitors_to_dataframe(synthesized)
        self.assertEqual(len(df), 3)
        self.assertIn("Competitor", df.columns)

        md_output = report_to_markdown(synthesized, demo_trace)
        self.assertIn("# Market & Competitive Intelligence Brief: AI Code Editors Benchmark", md_output)
        self.assertIn("## 1. Executive Summary", md_output)
        self.assertIn("## 2. Competitor Comparison Matrix", md_output)
        self.assertIn("## 4. SWOT Analysis (Cursor)", md_output)
        self.assertIn("## Appendix: Agent Tool-Call Execution Trace", md_output)

        json_output = report_to_json(synthesized, demo_trace)
        parsed_bundle = json.loads(json_output)
        self.assertIn("report", parsed_bundle)
        self.assertEqual(len(parsed_bundle["execution_trace"]), len(demo_trace))


if __name__ == "__main__":
    unittest.main()
