from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from frontend.api_client import APIClientError, BackendClient

st.set_page_config(page_title="Task & Notes Agent", layout="wide")

st.title("Task & Notes Agent")
st.caption(
    "Lightweight agent backed by FastAPI, Gemini native function calling, and JSON task storage. "
    "Reminders are saved as task descriptions without scheduling OS notifications."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_error" not in st.session_state:
    st.session_state.last_error = None

client = BackendClient()

col_chat, col_tasks = st.columns([2, 1])

with col_chat:
    st.subheader("Chat")

    for entry in st.session_state.messages:
        with st.chat_message(entry["role"]):
            st.write(entry["content"])
            if entry.get("role") == "assistant" and entry.get("trace"):
                with st.expander("Execution Trace", expanded=False):
                    for step in entry["trace"]:
                        st.markdown(f"**Step {step.get('step')} — `{step.get('tool')}`**")
                        st.json(
                            {
                                "arguments": step.get("arguments", {}),
                                "result": step.get("result", {}),
                            }
                        )

    with st.form(key="chat_form", clear_on_submit=True):
        user_input = st.text_input(
            "Prompt",
            placeholder="e.g., Remind me to review the PR at 4 PM and list my current tasks.",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("Send")

    if submitted:
        cleaned = (user_input or "").strip()
        if not cleaned:
            st.warning("Please enter a prompt before sending.")
        else:
            st.session_state.last_error = None
            st.session_state.messages.append({"role": "user", "content": cleaned})
            try:
                response = client.send_message(cleaned)
                answer = response.get("answer", "")
                trace = response.get("trace", [])
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer, "trace": trace}
                )
                st.rerun()
            except APIClientError as exc:
                st.session_state.last_error = str(exc)
                st.error(st.session_state.last_error)

    if st.session_state.last_error:
        st.error(st.session_state.last_error)

with col_tasks:
    st.subheader("Saved Tasks")
    if st.button("Refresh Tasks"):
        st.rerun()

    try:
        tasks = client.get_tasks()
        if not tasks:
            st.info("No tasks saved yet.")
        else:
            for task in tasks:
                task_id = task.get("id", "")
                title = task.get("title", "")
                st.markdown(f"- **`{task_id}`** — {title}")
    except APIClientError as exc:
        st.error(str(exc))