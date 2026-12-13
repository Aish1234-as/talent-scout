import json
from pathlib import Path


def render_markdown(result: dict) -> str:
    brief = result.get("brief", {})
    stats = result.get("stats", {})
    pay = stats.get("pay", {})
    lines = []

    lines.append(f"# Market brief: {result['role']}, {result['location']}\n")

    lines.append("## Summary\n")
    lines.append(brief.get("summary", "No brief was produced.") + "\n")

    lines.append("## Numbers (computed in code, not by the model)\n")
    lines.append(f"- Postings analysed: {stats.get('postings_total', 0)}")
    if pay.get("median") is not None:
        lines.append(f"- Median pay: {pay['median']:,} per year (midpoint of each disclosed range)")
    if "middle_50_low" in pay:
        lines.append(f"- Middle 50% of pay: {pay['middle_50_low']:,} to {pay['middle_50_high']:,}")
    lines.append(f"- Postings that disclose pay: {pay.get('share_disclosed', 0):.0%}")
    lines.append("")
    lines.append("Top skills (number of postings mentioning each):\n")
    for skill, count in stats.get("top_skills", []):
        lines.append(f"- {skill}: {count}")
    lines.append("")

    lines.append("## Insights\n")
    for i in brief.get("insights", []):
        lines.append(f"- **[{i['confidence'].upper()}]** {i['text']} *(based on {i['postings_count']} postings)*")
    lines.append("")

    rec = brief.get("recommendations", {})
    lines.append("## Recommendations\n")
    lines.append(f"- Suggested job title: {rec.get('suggested_title', '')}")
    lines.append(f"- Salary band: {rec.get('salary_band', '')}")
    lines.append(f"- Lead the job description with: {', '.join(rec.get('top_skills', []))}")
    lines.append("")

    lines.append("## Hiring outlook\n")
    lines.append(f"**{brief.get('hiring_outlook', '')}**: {brief.get('outlook_reason', '')}\n")

    notes = brief.get("run_notes", {})
    lines.append("## Run notes\n")
    lines.append(f"- Postings analysed: {notes.get('postings_analysed', 0)}")
    lines.append(f"- Searches run: {result.get('attempts', 0)}")
    for q, a in zip(notes.get("questions_asked", []), notes.get("answers_given", [])):
        lines.append(f"- Asked: {q}  Answer given: {a}")
    for a in notes.get("assumptions", []):
        lines.append(f"- Assumption: {a}")
    lines.append("")

    return "\n".join(lines)


def save_brief(result: dict, folder: str = "samples/run") -> None:
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    (out / "brief.json").write_text(
        json.dumps(result.get("brief", {}), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out / "brief.md").write_text(render_markdown(result), encoding="utf-8")
    print(f"Saved brief to {out}")