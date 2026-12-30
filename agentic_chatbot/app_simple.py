"""Streamlit UI for the chatbot.

Run: uv run streamlit run agentic_chatbot/app_simple.py
"""

import uuid

import streamlit as st
from langchain_core.messages import HumanMessage

from chatbot_workflow import build_chatbot


@st.cache_resource
def get_chatbot():
    return build_chatbot()


chat = get_chatbot()
st.title('LangGraph Chatbot')

if 'thread_id' not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

config = {'configurable': {'thread_id': st.session_state.thread_id}}

for message in chat.get_state(config).values.get('messages', []):
    with st.chat_message(message.type):   # 'human' or 'ai'
        st.markdown(message.content)


if user_message := st.chat_input('Type here'):
    with st.chat_message('human'):
        st.markdown(user_message)

    # Two ways to show the reply.
    # Keep one option active and the other commented out.

    # Option 1: streaming (the reply appears piece by piece)
    with st.chat_message('ai'):
        # 'messages' mode yields the reply in pieces as the model writes it
        stream = chat.stream(
            {'messages': [HumanMessage(content=user_message)]},
            config=config,
            stream_mode='messages',
        )
        st.write_stream(chunk.content for chunk, metadata in stream)

    # Option 2: no streaming (the whole reply appears at once)
    # with st.chat_message('ai'):
    #     with st.spinner('Thinking...'):
    #         response = chat.invoke(
    #             {'messages': [HumanMessage(content=user_message)]},
    #             config=config,
    #         )
    #     st.markdown(response['messages'][-1].content)
