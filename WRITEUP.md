# Talent Market Scout: write-up

## Architecture

The agent is a LangGraph `StateGraph` with a typed state, `ScoutState`, defined in `state.py`. Every field has a purpose: `role` and `location` come from the request, `answers` holds the user's reply to a clarifying question, `postings` holds deduplicated jobs from Adzuna, `attempts` counts searches, and `stats` and `brief` hold the results of analysis.

The graph has four nodes:
- **intake** cleans the input.
- **ask_user** pauses for a clarifying answer.
- **search** calls the Adzuna tool and merges the results.
- **analyze** computes statistics in Python, then asks Gemini for the written brief.

Routing decisions live in the graph, not in the nodes. `route` decides whether the request is clear enough to skip the pause. `check_enough` decides whether there are enough postings or whether to search again, up to three searches in total.

I separated facts from prose. Medians, percentiles, the share of postings that disclose pay, and skill counts are computed in `stats.py`. Gemini writes the summary, insights, and recommendations, and every output is validated against Pydantic models in `models.py`. Run notes such as questions asked and postings analysed are filled in by code, not by the model.

## Human-in-the-loop

When a request is ambiguous, for example "Engineer" with no discipline, `ask_user` calls `interrupt()` with the question. The graph stops and saves its state through a `MemorySaver` checkpointer, keyed by a `thread_id`. The caller resumes with `Command(resume=answer)` on the same thread, and the answer becomes the return value of `interrupt()`.

One rule matters here: when a node resumes, it runs again from the top. So nothing before `interrupt()` may have side effects. In this node, it only builds the question text.

## Failure modes

These are the failures I found and what the agent does about them.

- **No results for the location.** The Adzuna tool searches only the India site, so "Texas" returns nothing. The graph retries, then continues with an empty set, and the brief says there were no postings.
- **API errors.** A 503 from Adzuna once stopped the run. I now catch request errors in `tools.py` and return an empty list, so the graph's retry loop handles it. I haven't tested rate limits (429) separately.
- **Quota exhaustion looks like no jobs.** When the free Adzuna quota runs out, the tool returns nothing, which is indistinguishable from a real empty result. The run notes don't yet say which one happened. This is the weakest part of the current design.
- **Weak statistics from small samples.** With only two or three disclosed salaries, the quartiles are not meaningful. The brief should label these low confidence, but I rely on the model to follow that instruction.
- **Incomplete skill matching.** Only skills in a fixed alias list are counted, so anything outside that list is missed.
- **Duplicate detection is simple.** Postings are treated as duplicates when title and company match, so two different roles with the same title at one company would be merged.
- **Pauses don't survive a restart.** `MemorySaver` keeps paused runs in memory, so a restart loses them.
- **Assumed currency.** Adzuna doesn't always state currency or period, so I treat values as annual INR.

## What I would build next

- Add a country field at intake, so "Engineer, Texas" routes to the US endpoint.
- Add a second pause where the user approves the search plan before fetching.
- Use a persistent checkpointer such as SQLite, so paused runs survive a restart.
- Replace the fixed skill list with an LLM or taxonomy-based extractor.
- Add exponential backoff for rate limits, and record in the run notes when the quota is the cause of an empty result.
- Test the error paths with a mocked API, so they don't depend on the live service.