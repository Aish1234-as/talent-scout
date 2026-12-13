import os
import streamlit as st

for _key in ("GOOGLE_API_KEY", "GEMINI_API_KEY"):
    if _key in st.secrets:
        os.environ[_key] = st.secrets[_key]

from langgraph.types import Command

from graph import graph
from report import render_markdown

st.set_page_config(page_title="Talent Market Scout", page_icon="📊")
st.title("Talent Market Scout")
st.write("Enter a hiring request to get a market brief: pay, skills, demand and outlook.")

# Keep the paused run's thread id and question between reruns.
if "thread_id" not in st.session_state:
    st.session_state.thread_id = None
if "question" not in st.session_state:
    st.session_state.question = None
if "result" not in st.session_state:
    st.session_state.result = None


def start_run(role: str, location: str) -> None:
    thread_id = f"ui-{role}-{location}".replace(" ", "-").lower()
    config = {"configurable": {"thread_id": thread_id}}
    start = {
        "role": role, "location": location, "answers": "",
        "postings": [], "status": "", "attempts": 0,
        "stats": {}, "brief": {},
    }
    result = graph.invoke(start, config)
    st.session_state.thread_id = thread_id
    st.session_state.result = None
    if "__interrupt__" in result:
        st.session_state.question = result["__interrupt__"][0].value["question"]
    else:
        st.session_state.question = None
        st.session_state.result = result


def resume_run(answer: str) -> None:
    config = {"configurable": {"thread_id": st.session_state.thread_id}}
    result = graph.invoke(Command(resume=answer), config)
    st.session_state.question = None
    st.session_state.result = result


with st.form("request"):
    role = st.text_input("Role", placeholder="e.g. Data Analyst")
    location = st.text_input("Location (India only)", placeholder="e.g. Bangalore")
    submitted = st.form_submit_button("Run")

if submitted and role.strip() and location.strip():
    with st.spinner("Searching postings and writing the brief..."):
        start_run(role.strip(), location.strip())

# If the graph paused, ask the clarifying question and collect the answer.
if st.session_state.question:
    st.info(st.session_state.question)
    answer = st.text_input("Your answer", key="answer")
    if st.button("Continue"):
        if answer.strip():
            with st.spinner("Resuming..."):
                resume_run(answer.strip())
            st.rerun()

result = st.session_state.result
if result:
    brief = result.get("brief") or {}
    st.subheader("Result")
    st.write(f"Status: {result.get('status')} · Postings found: {len(result.get('postings', []))}")
    if brief:
        st.markdown(render_markdown(result))
    else:
        st.warning("No brief was produced, usually because no postings were found. Try a different location or check your API quota.")