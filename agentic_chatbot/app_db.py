"""Streamlit chatbot whose conversations are saved in chatbot.db.

Run from the project root (needs OPENAI_API_KEY in .env):
    uv run streamlit run agentic_chatbot/app_db.py
"""

import uuid

import streamlit as st
from langchain_core.messages import HumanMessage

from chatbot_db_workflow import build_chatbot

chat = st.cache_resource(build_chatbot)()


def reset_chat():
    """Start a new, empty conversation."""
    st.session_state['thread_id'] = str(uuid.uuid4())
    st.session_state['chat_threads'].append(st.session_state['thread_id'])


def load_thread_ids():
    """Return the thread_ids saved in the database, oldest activity first."""
    thread_ids = []

    # list(None) gives every checkpoint of every conversation, newest first
    for checkpoint in chat.checkpointer.list(None):
        thread_id = checkpoint.config['configurable']['thread_id']

        # one conversation has many checkpoints, so add its id only once
        if thread_id not in thread_ids:
            thread_ids.append(thread_id)

    # flip the list so the most recently used conversation is last
    thread_ids.reverse()
    return thread_ids


def load_conversations(thread_id):
    """Return the messages the checkpointer has saved for a conversation."""
    state = chat.get_state(config={'configurable': {'thread_id': thread_id}})
    return state.values.get('messages', [])


# ---------- page and session setup ----------
st.title('LangGraph Chatbot')

# these run only on the first load of a browser session
if 'thread_id' not in st.session_state:
    st.session_state['chat_threads'] = load_thread_ids()
    reset_chat()

# ---------- sidebar ----------
st.sidebar.title("My conversations")

# start a new chat only if the current one has messages (avoids empty chats)
if (st.sidebar.button('New chat')
        and load_conversations(st.session_state['thread_id'])):
    reset_chat()

# one button per conversation, newest first; the title is the first question
for thread_id in st.session_state['chat_threads'][::-1]:
    messages = load_conversations(thread_id)
    if messages and st.sidebar.button(messages[0].content[:30], key=thread_id):
        st.session_state['thread_id'] = thread_id

# ---------- conversation ----------
# the checkpointer holds the messages of the open conversation
history = load_conversations(st.session_state['thread_id'])

for message in history:
    with st.chat_message(message.type):  # 'human' or 'ai'
        st.markdown(message.content)

if user_message := st.chat_input('Type here'):
    with st.chat_message('human'):
        st.markdown(user_message)

    # thread_id tells the checkpointer which conversation this belongs to
    config = {'configurable': {'thread_id': st.session_state['thread_id']}}

    with st.chat_message('ai'):
        # 'messages' mode yields the reply in pieces as the model writes it.
        # The graph saves both the question and the reply in the checkpointer.
        stream = chat.stream(
            {'messages': [HumanMessage(content=user_message)]},
            config=config,
            stream_mode='messages',
        )
        st.write_stream(chunk.content for chunk, metadata in stream)

    # first exchange of a chat: redraw so the sidebar shows its title
    if not history:
        st.rerun()
