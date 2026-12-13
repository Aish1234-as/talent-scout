# Talent Market Scout Agent

An AI agent that turns a hiring request (role and location) into an evidence-backed talent market brief: how many jobs are open, what they pay, which skills employers want, and how hard the role will be to hire.

Built with **LangGraph** (graph, state, human-in-the-loop pause) and **LangChain** (tool calling), using the **Adzuna** jobs API for real postings and **Google Gemini** for the written analysis.

## How it works

```
intake → is the request clear?
            ├── no  → ask the user a clarifying question (PAUSE) → search
            └── yes → search
search → enough postings?
            ├── no  → search again with a broader query (max 2 retries)
            └── yes → analyse
analyse → compute stats in Python → ask Gemini for the brief → END
```

- **Human-in-the-loop:** the graph pauses with `interrupt()` and resumes with `Command(resume=...)` on the same thread. A `MemorySaver` checkpointer keeps the paused state.
- **Numbers come from code, not the model:** the median pay, middle 50% range, pay-disclosure share, and skill counts are computed in `stats.py`. Gemini writes the summary and insights only.
- **Structured output:** the brief is defined by Pydantic models in `models.py` and validated before it is saved.
- **Outputs:** each run saves `brief.json` and a readable `brief.md`, including the run notes (questions asked, answers given, postings analysed, assumptions).

## Project structure

| File | Purpose |
|---|---|
| `state.py` | The typed shared state the graph passes between steps |
| `graph.py` | The LangGraph graph: nodes, routing, and the pause |
| `tools.py` | The Adzuna jobs API exposed as a LangChain `@tool` |
| `stats.py` | Pay statistics and skill counting (plain Python) |
| `analyze.py` | Sends postings to Gemini and returns a validated `MarketBrief` |
| `models.py` | Pydantic models for the brief |
| `report.py` | Saves the brief as JSON and Markdown |
| `run_clear.py` | Sample run: a clear request that skips the pause |
| `run_ambiguous.py` | Sample run: an ambiguous request that pauses for an answer |
| `samples/` | Output of the two sample runs |

## Setup

Requires Python 3.10 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac / Linux
pip install langgraph langchain-core langchain-google-genai requests python-dotenv pydantic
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

```bash
python run_clear.py       # clear request: Data Analyst, Bangalore
python run_ambiguous.py   # ambiguous request: Engineer, Bangalore (pauses, then resumes with "software")
python graph.py           # the same ambiguous flow, printed step by step
```

Each run makes a small number of Adzuna search calls and one Gemini call. Results are saved to `samples/`.

## Known limitations

- **Country is fixed to India.** `tools.py` searches Adzuna's India site only. A request like "Engineer, Texas" returns no postings, because Texas is not in India. A fix would add a country field to the intake step.
- **Free API quota is small.** The Adzuna free key allows only a limited number of calls, and the Gemini free tier has its own limits. When the quota runs out, the search returns no results, and the run continues with an empty set. The brief then says it had no postings. This can look like "no jobs exist" when the real cause is the quota.
- **Errors are caught, but only partly tested.** A network error, timeout, or HTTP error (such as 503 or 429) is caught in `tools.py` and returns an empty list. We observed a real 503 during testing and the graph recovered on the next run. Rate-limit handling has not been tested.
- **Small samples produce weak statistics.** With only two or three disclosed salaries, the quartiles are unreliable. The brief should tag these as low confidence, but this depends on the model following that instruction.
- **Skill matching uses a fixed list.** Only skills in `SKILL_ALIASES` are counted, so skills outside that list are missed.
- **Duplicates are matched by title and company.** Two different jobs with the same title and company are treated as one.
- **Run state is in memory.** `MemorySaver` keeps paused runs only while the program is running. A paused run cannot resume after the program restarts.
- **Salary currency is assumed.** Adzuna does not always state currency or period, so values are treated as annual INR.

## Possible next steps

- Add a country field to intake, so "Engineer, Texas" maps to the US Adzuna endpoint.
- Ask the user to approve the search plan before fetching (a second pause).
- Use a persistent checkpointer such as SQLite so paused runs survive a restart.
- Use a skill extractor (LLM or taxonomy) instead of a fixed alias list.
- Add a retry with backoff for rate-limit (429) responses.