import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from models import MarketBrief

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
structured_llm = llm.with_structured_output(MarketBrief)

MAX_POSTINGS_TO_SEND = 50


def analyze_postings(role: str, location: str, postings: list[dict]) -> MarketBrief:
    # Send only the fields the model needs, and cap the size to keep the request small.
    compact = [
        {
            "title": j["title"],
            "company": j["company"],
            "salary_min": j["salary_min"],
            "salary_max": j["salary_max"],
            "description": j["description"],
        }
        for j in postings[:MAX_POSTINGS_TO_SEND]
    ]

    prompt = f"""You are a talent market analyst.
Write a market brief for hiring a '{role}' in '{location}'.

Rules:
- Use ONLY the job postings below. Do not invent numbers or companies.
- Every postings_count must match postings you can see in the data.
- If a salary is null, the posting did not disclose pay. Say so instead of guessing.
- Salaries are in the local currency, usually per year.

Postings (JSON):
{json.dumps(compact, indent=2)}
"""
    brief = structured_llm.invoke(prompt)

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