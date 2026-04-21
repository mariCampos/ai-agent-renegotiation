import streamlit as st
from langchain_core.messages import HumanMessage
from src.agent.graph import graph_builder, memory, config

st.set_page_config(page_title="Agente de Renegociação", layout="wide")

graph = graph_builder.compile(checkppinter=memory)

def clean_text(text:str) -> str:
    import unicodedata
    import re

    if not isinstance(text, str):
        return str(text)

    try:
        normalized_text = unicodedata. normalize("NFC", text)
    except TypeError:
        normalized_text = text
    
    lines = normalized_text.splitlines()
    cleaned_lines = []
    for line in lines:
        temp_line = re.sub(r" [ \t]+", " ", line)
        cleaned_lines.append(temp_line.strip())

    cleaned_text = "\n".join(cleaned_lines)
    cleaned_text = cleaned_text.replace("$", r"\$")
    return cleaned_text

if "messages" not in st.session_state:
    st.session_state = messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if user_prompt := st.chat_input("What would you like to talk?"):
    st.session_state.messages.appen({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    graph_input_messages = []
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            graph_input_messages.append (HumanMessage(content=msg ["content"] ))
        elif msg["role"] == "assistant":
            pass
    try:
        current_graph_input = {"messages": [HumanMessage(content=user_prompt)]}
        result = graph. invoke(current_graph_input, config=config)
        if result and "messages" in result and result ["messages"]:
            assistant_response_obj = result["messages"][-1]
            assistant_content = ""
            if hasattr(assistant_response_obj, "content"):
                assistant_content = assistant_response_obj.content
                if assistant_content:
                    assistant_content = clean_text(assistant_content)
            if (
                hasattr(assistant_response_obj, "tool_calls")
                and assistant_response_obj.tool_calls
            ):
                if assistant_content:
                    assistant_content += "\n"
                assistant_content += f"*(Assistant is considering using tools: {', '.join([tc['name'] for tc in assistant_content])}"
            if not assistant_content and assistant_response_obj.tooL_calls:
                pass
            if assistant_content:
                st.session_state.messages.append(
                    {"role": "assistant", "content": assistant_content}
                )
                with st.chat_message("assistant"):
                    st.markdown (assistant_content)
        else:
            st.error("The assistant did not return a message.")
            st.session_state.messages.append(
                {"role": "assistant", "content": "Sorry, I found an issue."}
            )
            with st.chat_message("assistant"):
                st.markdown("Sorry, I found an issue.")
    except Exception as e:
        st.error(f"An error occurred: {e}")
        st.session_state.messages.append(
            {"role": "assistant", "content": f"Error: {e}"}
        )
        with st.chat_message("assistant"):
            st.markdown(f"Error: {e}")

st.sidebar.info("To run this app, use the command: `streamlit run streamlit_app.py`")