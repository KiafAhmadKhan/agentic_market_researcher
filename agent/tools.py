"""Web search and webpage scraping tools exposed to Gemini Function Calling."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS

DEFAULT_HEADERS: dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

NOISE_TAGS: tuple[str, ...] = (
    "script",
    "style",
    "nav",
    "footer",
    "header",
    "aside",
    "noscript",
    "iframe",
    "svg",
    "form",
)


def search_web(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    """Search the live web using DuckDuckGo and return structured search results.

    Use this tool to discover competitor websites, pricing pages, product reviews,
    feature comparisons, and recent market news.

    Args:
        query: Specific search query string (e.g., "Cursor AI editor pricing features 2025").
        max_results: Maximum number of search results to return (clamped between 1 and 10).

    Returns:
        A list of dictionaries, each containing 'title', 'url', and 'snippet' keys.
        If the search encounters a rate limit or network error, returns a single-element
        list containing an 'error' description so the agent can retry with a refined query.
    """
    cleaned_query = (query or "").strip()
    if not cleaned_query:
        return [{"error": "Empty search query provided. Supply a non-empty search string."}]

    safe_limit = max(1, min(int(max_results), 10))

    try:
        results: list[dict[str, Any]] = []
        with DDGS() as ddgs:
            raw_hits = ddgs.text(cleaned_query, max_results=safe_limit)
            for hit in raw_hits or []:
                results.append(
                    {
                        "title": str(hit.get("title", "")).strip(),
                        "url": str(hit.get("href") or hit.get("url") or "").strip(),
                        "snippet": str(hit.get("body") or hit.get("snippet") or "").strip(),
                    }
                )

        if not results:
            return [
                {
                    "warning": (
                        f"No web results returned for '{cleaned_query}'. "
                        "Try broader or alternative keywords."
                    )
                }
            ]
        return results

    except Exception as exc:
        return [
            {
                "error": (
                    f"Web search failed for query '{cleaned_query}': "
                    f"{type(exc).__name__}: {exc}. Try reformulating the query."
                )
            }
        ]


def fetch_webpage_text(url: str, max_chars: int = 4000) -> str:
    """Fetch a webpage via HTTP GET and extract clean, readable main text content.

    Use this tool after `search_web` to inspect pricing tables, documentation,
    product landing pages, and detailed comparison articles.

    Args:
        url: Full HTTP or HTTPS URL of the webpage to scrape.
        max_chars: Maximum number of characters to return from the cleaned page text.

    Returns:
        Cleaned plain-text content extracted from the HTML page, truncated to `max_chars`.
        If the URL blocks bots (HTTP 403/429), times out, or fails to load, returns a
        descriptive ERROR string so the agent can choose an alternative URL.
    """
    cleaned_url = (url or "").strip()
    parsed = urlparse(cleaned_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return f"ERROR [Invalid URL]: '{cleaned_url}' is not a valid HTTP/HTTPS URL."

    safe_max_chars = max(500, min(int(max_chars), 15000))

    try:
        response = requests.get(
            cleaned_url,
            headers=DEFAULT_HEADERS,
            timeout=10,
            allow_redirects=True,
        )

        if response.status_code == 403:
            return (
                f"ERROR [HTTP 403 Forbidden]: Access blocked by {cleaned_url}. "
                "Do not retry this URL; select another source from search results."
            )
        if response.status_code == 429:
            return (
                f"ERROR [HTTP 429 Too Many Requests]: Rate-limited by {cleaned_url}. "
                "Skip this domain and fetch a different source URL."
            )
        if response.status_code >= 400:
            return (
                f"ERROR [HTTP {response.status_code}]: Failed to retrieve {cleaned_url}. "
                "Try an alternative search result."
            )

        content_type = response.headers.get("Content-Type", "").lower()
        if "text/html" not in content_type and "application/xhtml" not in content_type and content_type:
            return (
                f"ERROR [Unsupported Content-Type '{content_type}']: "
                f"{cleaned_url} is not an HTML webpage."
            )

        soup = BeautifulSoup(response.text, "html.parser")
        for tag_name in NOISE_TAGS:
            for element in soup.find_all(tag_name):
                element.decompose()

        raw_text = soup.get_text(separator="\n")
        lines = [re.sub(r"\s+", " ", line).strip() for line in raw_text.splitlines()]
        non_empty_lines = [line for line in lines if line]
        cleaned_text = "\n".join(non_empty_lines)

        if not cleaned_text:
            return (
                f"ERROR [Empty Content]: No readable text could be extracted from {cleaned_url} "
                "(page may require JavaScript rendering). Try another URL."
            )

        if len(cleaned_text) > safe_max_chars:
            return (
                f"{cleaned_text[:safe_max_chars]}\n\n"
                f"... [Truncated at {safe_max_chars} chars from {cleaned_url}]"
            )
        return cleaned_text

    except requests.exceptions.Timeout:
        return (
            f"ERROR [Timeout]: Request to {cleaned_url} timed out after 10 seconds. "
            "Try a faster or alternative source URL."
        )
    except requests.exceptions.TooManyRedirects:
        return f"ERROR [TooManyRedirects]: Redirect loop encountered at {cleaned_url}."
    except requests.exceptions.RequestException as exc:
        return (
            f"ERROR [Network Failure]: Could not fetch {cleaned_url} "
            f"({type(exc).__name__}: {exc}). Choose another source."
        )


AVAILABLE_TOOLS = [search_web, fetch_webpage_text]

TOOL_REGISTRY: dict[str, Any] = {
    "search_web": search_web,
    "fetch_webpage_text": fetch_webpage_text,
}
