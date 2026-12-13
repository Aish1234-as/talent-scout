import os
import requests
from dotenv import load_dotenv
from langchain_core.tools import tool

load_dotenv()

ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/in/search/1"


@tool
def search_jobs(title: str, location: str, results: int = 20) -> list[dict]:
    """Search real job postings in India by job title and location.
    Use this to fetch current postings for a role."""
    params = {
        "app_id": os.environ["ADZUNA_APP_ID"],
        "app_key": os.environ["ADZUNA_APP_KEY"],
        "what": title,
        "where": location,
        "results_per_page": results,
    }

    try:
        response = requests.get(ADZUNA_URL, params=params, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        # Never crash the graph on an API problem. Return nothing and let the caller decide.
        print(f"[tools] Adzuna request failed: {e}")
        return []

    jobs = response.json().get("results", [])
    return [
        {
            "title": j.get("title"),
            "company": (j.get("company") or {}).get("display_name"),
            "location": (j.get("location") or {}).get("display_name"),
            "salary_min": j.get("salary_min"),
            "salary_max": j.get("salary_max"),
            "created": j.get("created"),
            "description": (j.get("description") or "")[:500],
        }
        for j in jobs
    ]