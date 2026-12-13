# Talent Market Scout Agent

An AI agent that turns a hiring request (role and location) into an evidence-backed talent market brief: how many jobs are open, what they pay, which skills employers want, and how hard the role will be to hire.

Built with **LangGraph** (graph, state, human-in-the-loop pause) and **LangChain** (tool calling), using the **Adzuna** jobs API for real postings and **Google Gemini** for the written analysis. A simple **Streamlit** web page lets you run the agent in a browser.

## How it works

```
intake → is the request clear?
            ├── no  → ask the user a clarifying question (PAUSE) → search
            └── yes → search
search → enough postings?
            ├── no  → search again (max 2 retries)
            └── yes → analyse
analyse → compute stats in Python → ask Gemini for the brief → END
```

- **Human-in-the-loop:** the graph pauses with `interrupt()` and resumes with `Command(resume=...)` on the same thread. A `MemorySaver` checkpointer keeps the paused state.
- **Numbers come from code, not the model:** the median pay, middle 50% range, pay-disclosure share, skill counts, recent-posting share, and top employers are computed in `stats.py`. Gemini writes the summary and insights only.
- **Structured output:** the brief is defined by Pydantic models in `models.py` and validated before it is saved.
- **Outputs:** each run saves `brief.json` and a readable `brief.md`, including the run notes (questions asked, answers given, postings analysed, assumptions).

## Project structure

| File | Purpose |
|---|---|
| `state.py` | The typed shared state the graph passes between steps |
| `graph.py` | The LangGraph graph: nodes, routing, and the pause |
| `tools.py` | The Adzuna jobs API exposed as a LangChain `@tool` |
| `stats.py` | Pay statistics, skill counting, and demand metrics (plain Python) |
| `analyze.py` | Sends postings to Gemini and returns a validated `MarketBrief` |
| `models.py` | Pydantic models for the brief |
| `report.py` | Saves the brief as JSON and Markdown |
| `app.py` | Streamlit web page for running the agent in a browser |
| `run_clear.py` | Sample run: a clear request that skips the pause |
| `run_ambiguous.py` | Sample run: an ambiguous request that pauses for an answer |
| `samples/` | Output of the sample runs |

## Setup

Requires Python 3.10 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac / Linux
pip install langgraph langchain-core langchain-google-genai requests python-dotenv pydantic streamlit
```

Create a file named `.env` in the project folder (copy `.env.example` and fill in the values):

```
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
GOOGLE_API_KEY=your_gemini_api_key
```

- Adzuna keys: register free at https://developer.adzuna.com
- Gemini key: create one free at https://aistudio.google.com

Never commit `.env`. It is listed in `.gitignore`.

## How to run

### Web page (recommended)

```bash
streamlit run app.py
```

Your browser opens at http://localhost:8501. Enter a role and a location (India only), then click **Run**.

- A one-word role such as "Engineer" triggers the clarifying question. Type your answer in the box that appears, then click **Continue**.
- Stop the server with Ctrl + C in the terminal.

### Terminal

```bash
python run_clear.py       # clear request: Data Analyst, Bangalore
python run_ambiguous.py   # ambiguous request: Engineer, Bangalore (pauses, then resumes with "software")
python graph.py           # the same ambiguous flow, printed step by step
```

Each run makes a small number of Adzuna search calls and one Gemini call. Results are saved to `samples/`.

## Confidence rules

Every insight in the brief has a confidence tag, applied by the model using these rules:

- **High:** at least 10 postings support the insight, and the evidence is consistent.
- **Medium:** 5 to 9 postings support the insight, or the evidence is mixed.
- **Low:** fewer than 5 postings support the insight.

The rules are written into the prompt in `analyze.py`. They are not checked by code after the model responds, so a reviewer should spot-check the postings count in each insight.

## Demand metrics

`stats.py` computes two demand figures in code: the share of postings from the last 30 days (using the `created` date), and the top five hiring employers by posting count.

## Batching

When there are more than 200 postings, `analyze.py` splits them into batches of 200, analyses each batch, and merges the insights. This path is written but has not been tested with live data.

## Known limitations

- **Country is fixed to India.** `tools.py` searches Adzuna's India site only. A request like "Engineer, Texas" returns no postings, because Texas is not in India. A fix would add a country field to the intake step.
- **The model does not choose tool calls.** The graph calls `search_jobs` directly. Binding the tool to Gemini with `bind_tools` is the planned next step.
- **Retries do not broaden the search.** Retries drop the user's answer but keep the same location and dates.
- **Free API quota is small.** The Adzuna free key allows only a limited number of calls, and the Gemini free tier has its own limits. When the quota runs out, the search returns no results, and the brief says it had no postings. This can look like "no jobs exist" when the real cause is the quota.
- **Errors are caught, but only partly tested.** A network error, timeout, or HTTP error (such as 503 or 429) is caught in `tools.py` and returns an empty list. A real 503 was observed during testing and the graph recovered on the next run. Rate-limit (429) handling has not been tested.
- **Hourly salaries are not converted.** Values are treated as annual INR.
- **Small samples produce weak statistics.** With only two or three disclosed salaries, the quartiles are unreliable. The confidence rules are meant to flag this, but they depend on the model following the prompt.
- **Skill matching uses a fixed list.** Only skills in `SKILL_ALIASES` are counted, so skills outside that list are missed.
- **Duplicates are matched by title and company.** Two different jobs with the same title and company are treated as one.
- **Run state is in memory.** `MemorySaver` keeps paused runs only while the program is running. A paused run cannot resume after the program restarts, and a web page session that is closed loses its paused run.

## Possible next steps

- Bind the search tool to Gemini with `bind_tools`, so the model proposes the queries while the graph controls the loop.
- Add a search plan (title variants, target count) and broaden retries by widening the location.
- Add a country field to intake, so "Engineer, Texas" maps to the US Adzuna endpoint.
- Ask the user to approve the search plan before fetching (a second pause).
- Use a persistent checkpointer such as SQLite so paused runs survive a restart.
- Use a skill extractor (LLM or taxonomy) instead of a fixed alias list.
- Add a retry with backoff for rate-limit (429) responses, and record in the run notes when the quota caused an empty result.
- Test the error and batch paths with a mocked API.