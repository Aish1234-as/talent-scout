from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

from state import ScoutState
from tools import search_jobs
from stats import compute_stats
from analyze import analyze_postings

MIN_POSTINGS = 3   # below this, we search again
MAX_SEARCHES = 3   # first try plus 2 retries


def clarify_question(role: str) -> str:
    # One place for the question text, so the pause and the run notes always match.
    return f"'{role}' could mean software, civil, or mechanical. Which one?"


def intake(state: ScoutState) -> dict:
    return {
        "role": state["role"].strip(),
        "location": state["location"].strip(),
        "status": "intake",
    }


def route(state: ScoutState) -> str:
    # A one-word role like "Engineer" is ambiguous, so we ask first.
    if len(state["role"].split()) < 2:
        return "clarify"
    return "search"


def ask_user(state: ScoutState) -> dict:
    # Nothing before interrupt() may have side effects, because this node reruns on resume.
    answer = interrupt({"question": clarify_question(state["role"])})
    return {"answers": answer, "status": "clarified"}


def search(state: ScoutState) -> dict:
    attempt = state.get("attempts", 0) + 1

    # First try uses the role plus the answer. Retries use only the role, which widens results.
    if attempt == 1:
        query = f"{state['role']} {state['answers']}".strip()
    else:
        query = state["role"]

    new_jobs = search_jobs.invoke({
        "title": query,
        "location": state["location"],
        "results": 10,
    })

    # Merge into existing postings, skipping duplicates by title and company.
    merged = list(state["postings"])
    seen = {(j["title"], j["company"]) for j in merged}
    for j in new_jobs:
        key = (j["title"], j["company"])
        if key not in seen:
            seen.add(key)
            merged.append(j)

    return {"postings": merged, "attempts": attempt, "status": "searched"}


def check_enough(state: ScoutState) -> str:
    if len(state["postings"]) >= MIN_POSTINGS:
        return "done"
    if state.get("attempts", 0) >= MAX_SEARCHES:
        return "done"  # give up and continue with what we have
    return "retry"


def analyze(state: ScoutState) -> dict:
    postings = state["postings"]

    # No data means no brief. Don't ask the LLM to write one from nothing.
    if not postings:
        return {"stats": {"postings_total": 0}, "brief": {}, "status": "no_postings"}

    stats = compute_stats(postings)
    brief = analyze_postings(state["role"], state["location"], postings)

    # Run notes come from state, never from the model.
    answered = bool(state["answers"])
    notes = brief.run_notes
    notes.questions_asked = [clarify_question(state["role"])] if answered else []
    notes.answers_given = [state["answers"]] if answered else []

    if len(postings) < MIN_POSTINGS:
        notes.assumptions.append(
            f"Only {len(postings)} postings found after {state['attempts']} searches, "
            "so this brief is based on limited data."
        )

    return {"stats": stats, "brief": brief.model_dump(), "status": "analyzed"}


builder = StateGraph(ScoutState)
builder.add_node("intake", intake)
builder.add_node("ask_user", ask_user)
builder.add_node("search", search)
builder.add_node("analyze", analyze)

builder.add_edge(START, "intake")
builder.add_conditional_edges("intake", route, {"clarify": "ask_user", "search": "search"})
builder.add_edge("ask_user", "search")
builder.add_conditional_edges("search", check_enough, {"retry": "search", "done": "analyze"})
builder.add_edge("analyze", END)

graph = builder.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "run-1"}}
    start = {"role": "Engineer", "location": "Bangalore", "answers": "",
             "postings": [], "status": "", "attempts": 0,
             "stats": {}, "brief": {}}

    result = graph.invoke(start, config)
    if "__interrupt__" in result:
        print("PAUSED:", result["__interrupt__"][0].value["question"])
        result = graph.invoke(Command(resume="software"), config)

    print("STATUS:", result["status"])
    print("SEARCHES RUN:", result["attempts"])
    print("JOBS FOUND:", len(result["postings"]))
    print("OUTLOOK:", result["brief"].get("hiring_outlook", "none"))