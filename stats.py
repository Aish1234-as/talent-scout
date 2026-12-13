import re
import statistics
from collections import Counter

# Map the spellings we see in postings to one standard name.
SKILL_ALIASES = {
    "python": "Python",
    "sql": "SQL",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "excel": "Excel",
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "tableau": "Tableau",
    "pandas": "pandas",
    "machine learning": "Machine Learning",
    "langchain": "LangChain",
    "langgraph": "LangGraph",
}


def find_skills(text: str) -> set[str]:
    text = text.lower()
    found = set()
    for alias, standard in SKILL_ALIASES.items():
        # \b makes sure "sql" doesn't match inside "postgresql" by accident.
        if re.search(r"\b" + re.escape(alias) + r"\b", text):
            found.add(standard)
    return found


def compute_stats(postings: list[dict]) -> dict:
    total = len(postings)

    # Pay: use the midpoint of each posting's range when it discloses pay.
    midpoints = []
    for j in postings:
        lo, hi = j.get("salary_min"), j.get("salary_max")
        if lo and hi:
            midpoints.append((lo + hi) / 2)
        elif lo or hi:
            midpoints.append(lo or hi)

    pay = {"disclosed": len(midpoints), "share_disclosed": round(len(midpoints) / total, 2) if total else 0}
    if len(midpoints) >= 2:
        q1, _, q3 = statistics.quantiles(midpoints, n=4)
        pay["median"] = round(statistics.median(midpoints))
        pay["middle_50_low"] = round(q1)
        pay["middle_50_high"] = round(q3)
    elif midpoints:
        pay["median"] = round(midpoints[0])

    # Skills: count each skill at most once per posting.
    skill_counts = Counter()
    for j in postings:
        text = f"{j.get('title', '')} {j.get('description', '')}"
        skill_counts.update(find_skills(text))

    return {
        "postings_total": total,
        "pay": pay,
        "top_skills": skill_counts.most_common(10),
    }


if __name__ == "__main__":
    fake = [
        {"title": "Data Analyst", "company": "Acme", "salary_min": 800000,
         "salary_max": 1000000, "description": "SQL, Excel, Python, dashboards."},
        {"title": "Data Analyst", "company": "Globex", "salary_min": None,
         "salary_max": None, "description": "Power BI, SQL, stakeholder reporting."},
        {"title": "Junior Data Analyst", "company": "Initech", "salary_min": 500000,
         "salary_max": 700000, "description": "Python, pandas, SQL, Postgres."},
    ]
    print(compute_stats(fake))