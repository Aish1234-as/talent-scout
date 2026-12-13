from typing import Literal
from pydantic import BaseModel, Field


class Insight(BaseModel):
    text: str = Field(description="One finding about the market, in plain English")
    confidence: Literal["high", "medium", "low"]
    postings_count: int = Field(description="How many postings support this finding")


class Recommendations(BaseModel):
    suggested_title: str
    salary_band: str = Field(description="For example '8-10 lakh per year', or 'not enough data'")
    top_skills: list[str] = Field(description="Skills to lead the job description with")


class RunNotes(BaseModel):
    questions_asked: list[str]
    answers_given: list[str]
    postings_analysed: int
    assumptions: list[str]


class MarketBrief(BaseModel):
    summary: str = Field(description="2 to 3 sentences on the market for this role and location")
    insights: list[Insight]
    recommendations: Recommendations
    hiring_outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str = Field(description="One line explaining the outlook")
    run_notes: RunNotes