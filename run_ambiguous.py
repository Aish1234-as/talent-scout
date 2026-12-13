from langgraph.types import Command
from graph import graph
from report import save_brief

config = {"configurable": {"thread_id": "run-3"}}
start = {
    "role": "Engineer",
    "location": "Bangalore",
    "answers": "",
    "postings": [],
    "status": "",
    "attempts": 0,
    "stats": {},
    "brief": {},
}

result = graph.invoke(start, config)
if "__interrupt__" in result:
    print("PAUSED:", result["__interrupt__"][0].value["question"])
    result = graph.invoke(Command(resume="software"), config)

print("STATUS:", result.get("status"))
print("JOBS FOUND:", len(result.get("postings", [])))
print("OUTLOOK:", (result.get("brief") or {}).get("hiring_outlook", "none"))

if result.get("brief"):
    save_brief(result, "samples/ambiguous_run")