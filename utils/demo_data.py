"""Offline sample execution trace and MarketResearchReport for Demo Mode."""

from __future__ import annotations

from schemas.models import (
    CompetitorProfile,
    MarketResearchReport,
    SWOTAnalysis,
    TraceStep,
)

DEFAULT_DEMO_TOPIC = "AI Code Editors: Cursor vs Windsurf vs GitHub Copilot"


def get_demo_research_bundle(
    custom_topic: str | None = None,
) -> tuple[MarketResearchReport, list[TraceStep], float]:
    """Return a realistic pre-built report, tool-call trace, and latency for offline testing.

    Args:
        custom_topic: Optional user prompt; if provided and different from the default
            sample topic, preserves the structured AI Code Editors demo analysis while
            tagging the requested topic header.

    Returns:
        Tuple of `(MarketResearchReport, list[TraceStep], total_duration_sec)`.
    """
    active_topic = (custom_topic or "").strip() or DEFAULT_DEMO_TOPIC

    trace: list[TraceStep] = [
        TraceStep(
            step_num=1,
            action_type="tool_call",
            tool_name="search_web",
            tool_args={
                "query": "Cursor vs Windsurf vs GitHub Copilot pricing features comparison",
                "max_results": 5,
            },
            output_preview=(
                '[{"title": "Cursor - The AI Code Editor Pricing", "url": "https://www.cursor.com/pricing", '
                '"snippet": "Hobby Free, Pro $20/mo, Business $40/user/mo with Composer & multi-file edits."}, '
                '{"title": "Windsurf Editor by Codeium", "url": "https://windsurf.com/pricing", ...}]'
            ),
            duration_sec=0.84,
        ),
        TraceStep(
            step_num=2,
            action_type="tool_call",
            tool_name="fetch_webpage_text",
            tool_args={"url": "https://www.cursor.com/pricing", "max_chars": 4000},
            output_preview=(
                "Cursor Pricing: Hobby (Free) - 2000 completions, 50 slow premium requests. "
                "Pro ($20/month) - Unlimited completions, 500 fast premium requests, Cursor Tab, "
                "Composer multi-file agentic editing. Business ($40/user/month) - Enforced privacy mode, SAML SSO..."
            ),
            duration_sec=1.12,
        ),
        TraceStep(
            step_num=3,
            action_type="tool_call",
            tool_name="fetch_webpage_text",
            tool_args={"url": "https://windsurf.com/pricing", "max_chars": 4000},
            output_preview=(
                "Windsurf Pricing: Free tier with Cascade flows and autocomplete. "
                "Pro ($15/month) - Prompt credits, Cascade multi-step agentic coding, deep codebase indexing. "
                "Teams ($30/user/month) - Centralized billing, admin analytics, automated zero-data-retention..."
            ),
            duration_sec=0.97,
        ),
        TraceStep(
            step_num=4,
            action_type="tool_call",
            tool_name="fetch_webpage_text",
            tool_args={"url": "https://github.com/features/copilot/plans", "max_chars": 4000},
            output_preview=(
                "ERROR [HTTP 403 Forbidden]: Access blocked by https://github.com/features/copilot/plans. "
                "Do not retry this URL; select another source from search results."
            ),
            duration_sec=0.41,
        ),
        TraceStep(
            step_num=5,
            action_type="tool_call",
            tool_name="search_web",
            tool_args={
                "query": "GitHub Copilot Free Pro Business Enterprise pricing plans documentation",
                "max_results": 5,
            },
            output_preview=(
                '[{"title": "About billing for GitHub Copilot - GitHub Docs", '
                '"url": "https://docs.github.com/en/copilot/about-github-copilot/subscription-plans-for-github-copilot", '
                '"snippet": "Copilot Free (2,000 completions/mo), Copilot Pro ($10/mo), Business ($19/user/mo), Enterprise ($39/user/mo)."}]'
            ),
            duration_sec=0.76,
        ),
        TraceStep(
            step_num=6,
            action_type="tool_call",
            tool_name="fetch_webpage_text",
            tool_args={
                "url": "https://docs.github.com/en/copilot/about-github-copilot/subscription-plans-for-github-copilot",
                "max_chars": 4000,
            },
            output_preview=(
                "Subscription plans for GitHub Copilot: Copilot Free includes 2,000 code completions and 50 chat messages/month. "
                "Copilot Pro ($10 USD/month) unlocks unlimited completions, multi-file Copilot Edits, and multi-model access "
                "(Claude, Gemini, GPT). Copilot Business ($19/user/month) adds IP indemnity and policy controls..."
            ),
            duration_sec=1.05,
        ),
        TraceStep(
            step_num=7,
            action_type="research_complete",
            tool_name="gemini-2.5-flash",
            tool_args={},
            output_preview=(
                "Verified pricing, agentic editing workflows (Composer vs Cascade vs Copilot Edits), "
                "IDE lock-in tradeoffs, and enterprise governance across Cursor, Windsurf, and GitHub Copilot."
            ),
            duration_sec=1.45,
        ),
    ]

    competitors = [
        CompetitorProfile(
            name="Cursor",
            tagline="AI-first code editor forked from VS Code with deep multi-file Composer agents.",
            target_audience="Individual developers, startups, and fast-moving product engineering teams.",
            pricing_model="Freemium + Tiered Subscription (Individual & Per-Seat Business)",
            starting_price="Free / $20/mo (Pro) / $40/user/mo (Business)",
            key_features=[
                "Cursor Tab predictive next-edit and multi-line diff autocomplete",
                "Composer multi-file agentic editing with terminal command execution",
                "Custom codebase RAG indexing with @Docs, @Codebase, and @Web context pins",
                "Multi-model routing across frontier LLMs (Claude, Gemini, GPT)",
            ],
            pros=[
                "Industry-leading multi-file refactor velocity and tab-prediction ergonomics",
                "Seamless migration path for existing VS Code extensions and keybindings",
                "Rapid shipping cadence for agentic coding workflows",
            ],
            cons=[
                "Requires adopting a standalone VS Code fork rather than staying inside JetBrains/Neovim",
                "Fast premium request quotas can deplete quickly during heavy agent loops",
            ],
            source_urls=[
                "https://www.cursor.com/pricing",
                "https://www.cursor.com/features",
            ],
        ),
        CompetitorProfile(
            name="Windsurf",
            tagline="Agentic IDE by Codeium powered by Cascade flows and deep repository awareness.",
            target_audience="Full-stack developers and cost-conscious engineering teams seeking agentic IDEs.",
            pricing_model="Freemium + Credit-Based Tiered Subscription",
            starting_price="Free / $15/mo (Pro) / $30/user/mo (Teams)",
            key_features=[
                "Cascade collaborative agent combining codebase search, edits, and terminal actions",
                "Supercomplete intent-aware next-action prediction beyond cursor position",
                "Real-time awareness of terminal errors, linter diagnostics, and live previews",
                "Zero-data-retention defaults on Teams and Enterprise tiers",
            ],
            pros=[
                "Undercuts Cursor on individual Pro ($15 vs $20) and Team ($30 vs $40) pricing",
                "Strong deep-context retrieval across large monorepos out of the box",
                "Polished UI/UX with inline diff previews and persistent memories",
            ],
            cons=[
                "Flow/prompt credit consumption can feel opaque on complex debugging sessions",
                "Smaller third-party community ecosystem compared to Cursor and GitHub Copilot",
            ],
            source_urls=[
                "https://windsurf.com/pricing",
                "https://windsurf.com/editor",
            ],
        ),
        CompetitorProfile(
            name="GitHub Copilot",
            tagline="Ubiquitous AI pair programmer deeply integrated across GitHub and major IDEs.",
            target_audience="Enterprise organizations, GitHub-centric teams, and multi-IDE developers.",
            pricing_model="Freemium + Individual & Enterprise Per-Seat Licensing",
            starting_price="Free / $10/mo (Pro) / $19/user/mo (Business)",
            key_features=[
                "Native extensions across VS Code, JetBrains IDEs, Visual Studio, Xcode, and Neovim",
                "Copilot Edits and Workspace agentic task execution integrated with GitHub Issues & PRs",
                "Multi-model selector (Claude, Gemini, OpenAI) inside Copilot Chat",
                "Enterprise IP indemnity, audit logs, and organization-wide policy governance",
            ],
            pros=[
                "Lowest entry price ($10/mo Pro, $19/seat Business) and broad enterprise procurement approval",
                "Zero IDE switching required—works natively inside JetBrains and Visual Studio",
                "Tightest integration with GitHub Pull Requests, Actions, and code review",
            ],
            cons=[
                "Multi-file autonomous refactoring lags slightly behind Cursor Composer and Windsurf Cascade",
                "Deeper repository-wide indexing often requires GitHub Enterprise tier",
            ],
            source_urls=[
                "https://docs.github.com/en/copilot/about-github-copilot/subscription-plans-for-github-copilot",
            ],
        ),
    ]

    swot_primary = SWOTAnalysis(
        strengths=[
            "Best-in-class developer ergonomics via Cursor Tab and multi-file Composer workflows.",
            "Frictionless onboarding for VS Code users with one-click extension and settings import.",
            "Model-agnostic architecture enabling instant adoption of top reasoning and coding LLMs.",
        ],
        weaknesses=[
            "Forked IDE architecture creates downstream rebase overhead against upstream VS Code releases.",
            "Usage-based fast-request caps create billing friction for power users running long agent loops.",
            "No native support for JetBrains, Xcode, or Visual Studio ecosystems.",
        ],
        opportunities=[
            "Expand into autonomous background PR agents, automated test generation, and CI triage.",
            "Strengthen enterprise governance, self-hosted VPC deployment, and SOC2/HIPAA compliance controls.",
            "Introduce usage analytics dashboards quantifying engineering velocity ROI for CTO buyers.",
        ],
        threats=[
            "Microsoft and GitHub bundling Copilot Free and native agentic edits directly into upstream VS Code.",
            "Aggressive price compression from Windsurf ($15/mo) and open-source extensions (Cline, Continue).",
            "Upstream VS Code proprietary extension marketplace restrictions affecting third-party forks.",
        ],
    )

    executive_summary = (
        "The AI code editor market has bifurcated into standalone AI-native VS Code forks (Cursor, Windsurf) "
        "and incumbent multi-IDE extensions led by GitHub Copilot. While autocomplete is now table stakes "
        "across all three platforms—including generous free tiers—competitive differentiation centers on "
        "multi-file agentic execution, repository-wide context indexing, and enterprise governance.\n\n"
        "Cursor commands the strongest mindshare among high-velocity startups due to its predictive Cursor Tab "
        "and Composer workflows ($20/mo Pro), whereas Windsurf challenges directly on price ($15/mo Pro) and "
        "tightly integrated Cascade agentic flows. Meanwhile, GitHub Copilot ($10/mo Pro, $19/seat Business) "
        "remains the default enterprise standard thanks to native JetBrains/Visual Studio support, IP indemnity, "
        "and deep integration with GitHub Pull Requests."
    )

    recommendations = [
        "Adopt Cursor Pro/Business for TypeScript/Python product teams standardized on VS Code where multi-file refactoring speed outweighs per-seat cost.",
        "Select Windsurf for cost-sensitive startups seeking an agentic IDE experience at a 25% lower seat cost than Cursor.",
        "Standardize on GitHub Copilot Business/Enterprise for organizations with heterogeneous IDEs (JetBrains, Visual Studio, Xcode) or strict procurement/IP indemnity requirements.",
        "Evaluate hybrid rollouts: provision GitHub Copilot org-wide for baseline PR review and IDE coverage while granting Cursor/Windsurf licenses to core feature teams.",
    ]

    report = MarketResearchReport(
        topic=active_topic,
        executive_summary=executive_summary,
        competitors=competitors,
        swot_for_primary=swot_primary,
        strategic_recommendations=recommendations,
    )

    total_duration = round(sum(step.duration_sec for step in trace), 3)
    return report, trace, total_duration
