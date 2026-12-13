from typing import TypedDict


class ScoutState(TypedDict):
    role: str             # e.g. "Data Analyst"
    location: str         # e.g. "Bangalore"
    answers: str          # human's reply to clarifying questions
    postings: list[dict]  # jobs fetched from Adzuna, deduplicated
    status: str           # where we are, e.g. "intake", "searched"
    attempts: int         # how many searches have run so far
    stats: dict           # numbers computed in Python (stats.py)
    brief: dict           # the finished MarketBrief, as a plain dict