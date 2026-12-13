import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from models import MarketBrief

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
structured_llm = llm.with_structured_output(MarketBrief)

BATCH_SIZE = 200      # above this many postings, split into batches
SAMPLE_SIZE = 50      # postings sent per batch to keep requests small

CONFIDENCE_RULES = """Confidence rules (apply exactly):
- high: at least 10 postings support the insight, and the evidence is consistent.
- medium: 5 to 9 postings support the insight, or the evidence is mixed.
- low: fewer than 5 postings support the insight."""


def _compact(postings: list[dict]) -> list[dict]:
    return [
        {
            "title": j["title"],
            "company": j["company"],
            "salary_min": j["salary_min"],
            "salary_max": j["salary_max"],
            "description": j["description"],
        }
        for j in postings[:SAMPLE_SIZE]
    ]


def _prompt(role: str, location: str, postings: list[dict], note: str = "") -> str:
    return f"""You are a talent market analyst.
Write a market brief for hiring a '{role}' in '{location}'.

Rules:
- Use ONLY the job postings below. Do not invent numbers or companies.
- Every postings_count must match postings you can see in the data.
- If a salary is null, the posting did not disclose pay. Say so instead of guessing.
- Salaries are in the local currency, usually per year.
{CONFIDENCE_RULES}
{note}
Postings (JSON):
{json.dumps(_compact(postings), indent=2)}
"""


def analyze_postings(role: str, location: str, postings: list[dict]) -> MarketBrief:
    if len(postings) <= BATCH_SIZE:
        brief = structured_llm.invoke(_prompt(role, location, postings))
    else:
        # Large result sets: analyse each batch separately, then merge the insights.
        batches = [postings[i:i + BATCH_SIZE] for i in range(0, len(postings), BATCH_SIZE)]
        partials = []
        for n, batch in enumerate(batches, start=1):
            note = f"This is batch {n} of {len(batches)}. Only these postings are visible to you."
            partials.append(structured_llm.invoke(_prompt(role, location, batch, note)))

        # Merge: keep the first batch's summary and recommendations, combine all insights.
        brief = partials[0]
        brief.insights = [i for p in partials for i in p.insights]
        brief.summary = (
            f"{brief.summary} This brief covers {len(postings)} postings "
            f"analysed in {len(batches)} batches."
        )

    # Facts about the run come from code, never from the model.
    brief.run_notes.postings_analysed = len(postings)
    brief.run_notes.questions_asked = []
    brief.run_notes.answers_given = []
    return brief


if __name__ == "__main__":
    # Fake postings for testing, so this uses no Adzuna calls.
    fake = [
        {"title": "Data Analyst", "company": "Acme", "salary_min": 800000,
         "salary_max": 1000000, "description": "SQL, Excel, Python, dashboards."},
        {"title": "Data Analyst", "company": "Globex", "salary_min": None,
         "salary_max": None, "description": "Power BI, SQL, stakeholder reporting."},
        {"title": "Junior Data Analyst", "company": "Initech", "salary_min": 500000,
         "salary_max": 700000, "description": "Python, pandas, SQL."},
    ]
    brief = analyze_postings("Data Analyst", "Bangalore", fake)
    print(brief.model_dump_json(indent=2))