import streamlit as st
import requests

API_URL = "http://localhost:8000/answer"

st.set_page_config(page_title="Document QA", page_icon="📄", layout="centered")
st.title("📄 Document Question-Answering")
st.caption("Ask questions answered strictly from the reference documents.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("citations"):
            with st.expander("📚 Citations"):
                for c in msg["citations"]:
                    st.markdown(f"**[{c['doc_id']}] {c['title']}**")
                    st.markdown(f"> {c['snippet']}")
        if msg.get("confidence") is not None:
            st.caption(f"Confidence: {msg['confidence']:.2%}")

if prompt := st.chat_input("Ask a question about the documents..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching documents..."):
            try:
                resp = requests.post(API_URL, json={"question": prompt}, timeout=10)
                resp.raise_for_status()
                data = resp.json()
            except requests.exceptions.ConnectionError:
                st.error("Cannot connect to the backend. Make sure it is running on port 8000.")
                st.stop()
            except Exception as e:
                st.error(f"Error: {e}")
                st.stop()

        answer = data.get("answer", "")
        fallback = data.get("fallback", True)
        citations = data.get("citations", [])
        confidence = data.get("confidence")

        st.markdown(answer)

        if not fallback and citations:
            with st.expander("📚 Citations"):
                for c in citations:
                    st.markdown(f"**[{c['doc_id']}] {c['title']}**")
                    st.markdown(f"> {c['snippet']}")

        if confidence is not None:
            st.caption(f"Confidence: {confidence:.2%}")

    assistant_msg = {
        "role": "assistant",
        "content": answer,
        "citations": citations if not fallback else [],
        "confidence": confidence if not fallback else None,
    }
    st.session_state.messages.append(assistant_msg)
