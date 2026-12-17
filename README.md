# Agentic Competitor & Market Research Assistant

An autonomous multi-step market and competitive intelligence agent built with **Gemini 2.5 Flash (`google-genai`)**, **Function Calling (Tool Use)**, **Pydantic v2 Structured Outputs**, **DuckDuckGo Search**, **BeautifulSoup4**, and a **Dark-Mode Streamlit Dashboard**.

---

<img width="1717" height="635" alt="image" src="https://github.com/user-attachments/assets/bdfd638e-07fc-4a20-903d-a9800cb2e685" />


## Architecture Overview

```text
+-----------------------------------------------------------------------------+
|                        Streamlit Dark-Mode Dashboard                        |
|   [Prompt & Presets]   [Matrix & Summary]   [SWOT 2x2]   [Live Tool Trace]  |
+--------------------------------------+--------------------------------------+
                                       |
                                       v
+-----------------------------------------------------------------------------+
|                   ResearchOrchestrator (agent/orchestrator.py)              |
|   Bounded ReAct Function-Calling Loop (gemini-2.5-flash, max_iterations=8)  |
|                                                                             |
|   Turn N: Model emits function_calls ---> Execute Local Python Tools        |
|           <--- Append types.Part.from_function_response(...) to contents    |
+--------------------------+------------------------------+-------------------+
                           |                              |
                           v                              v
        +----------------------------------+  +-------------------------------+
        |     search_web (agent/tools.py)  |  | fetch_webpage_text (tools.py) |
        |  DuckDuckGo live web discovery   |  | Requests + BeautifulSoup4     |
        |  Returns title, URL & snippet    |  | Handles 403/429/timeouts      |
        +----------------------------------+  +-------------------------------+
                                       |
                                       v
+-----------------------------------------------------------------------------+
|                    Structured Synthesizer (agent/synthesizer.py)            |
|   response_mime_type="application/json" + response_schema=MarketResearchReport
+--------------------------------------+--------------------------------------+
                                       |
                                       v
+-----------------------------------------------------------------------------+
|                    Exporters & Deliverables (utils/exporter.py)             |
|       Pandas DataFrame Matrix   |   Markdown Brief (.md)   |   JSON (.json) |
+-----------------------------------------------------------------------------+
```

---

## Project Structure

```text
agentic_market_researcher/
├── .streamlit/
│   └── config.toml             # Dark mode theme configuration
├── agent/
│   ├── __init__.py
│   ├── tools.py                # search_web & fetch_webpage_text with docstrings
│   ├── orchestrator.py         # Multi-turn Gemini function-calling loop + trace logger
│   └── synthesizer.py          # Structured Pydantic JSON synthesis pass
├── schemas/
│   ├── __init__.py
│   └── models.py               # Pydantic schemas for competitors, SWOT & report
├── utils/
│   ├── __init__.py
│   ├── demo_data.py            # Offline fallback trace & sample report
│   └── exporter.py             # Markdown & JSON report formatters
├── tests/
│   ├── __init__.py
│   └── test_agent.py           # Mocked unittest suite
├── app.py                      # Streamlit dark-mode dashboard
├── requirements.txt
└── README.md
```

---

## Quickstart & Local Setup

<img width="1710" height="617" alt="image" src="https://github.com/user-attachments/assets/d5e8ec88-6fcf-4d33-8c0b-5d09288aee94" />


1. **Create and activate a virtual environment (Python 3.10+):**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your Gemini API key (optional if using Demo Mode):**
   ```bash
   export GEMINI_API_KEY="your_google_ai_studio_api_key"
   ```
   Or create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_google_ai_studio_api_key
   ```

4. **Launch the Streamlit application:**
   ```bash
   streamlit run app.py
   ```

---

## Running the Automated Test Suite

Run all mocked unit tests (verifying multi-turn tool calling, `max_iterations` guardrails, HTTP 403/timeout error resilience, Pydantic schema validation, and Markdown/JSON exporters):

```bash
python -m unittest discover -s tests -v
```

---

## Sample Research Prompts

- `AI Code Editors: Cursor vs Windsurf vs GitHub Copilot`
- `Vector Databases: Pinecone vs Weaviate vs Qdrant`
- `AI Meeting Assistants: Otter.ai vs Fireflies.ai vs Granola`
- `Cloud Data Warehouses: Snowflake vs Databricks vs BigQuery`

Auethor:-
Kaif Ahmad Khan
