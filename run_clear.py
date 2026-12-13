from graph import graph
from report import save_brief

config = {"configurable": {"thread_id": "run-2"}}
start = {
    "role": "Data Analyst",
    "location": "Bangalore",
    "answers": "",
    "postings": [],
    "status": "",
    "attempts": 0,
    "stats": {},
    "brief": {},
}

result = graph.invoke(start, config)
print("PAUSED" if "__interrupt__" in result else "NO PAUSE")
print("KEYS IN RESULT:", sorted(result.keys()))
print("STATUS:", result.get("status"))
print("JOBS FOUND:", len(result.get("postings", [])))

brief = result.get("brief") or {}
print("OUTLOOK:", brief.get("hiring_outlook", "none"))

if brief:
    save_brief(result, "samples/clear_run")
else:
    print("No brief in the result, so nothing was saved.")