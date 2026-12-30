"""Streamlit chatbot with a sidebar of past conversations, like ChatGPT.

Run from the project root (needs OPENAI_API_KEY in .env):
    uv run streamlit run agentic_chatbot/app_threads.py

How it works:
- The graph in chatbot_workflow.py saves each conversation under a thread_id,
  using a MemorySaver checkpointer. Messages are read from the checkpointer,
  so there is no second copy to keep up to date.
- Streamlit reruns this whole script after every click or message, so anything
  that must survive a rerun is kept in st.session_state:
    thread_id     the conversation that is open now
    chat_threads  the thread_ids created in this browser session

Limits: refreshing the browser clears the sidebar list, and restarting the app
clears the saved conversations, because MemorySaver keeps them in memory.
"""

import uuid

import streamlit as st
from langchain_core.messages import HumanMessage

from chatbot_workflow import build_chatbot


# cache_resource builds the graph once. Without it, every rerun would create
# a new MemorySaver and the conversation history would be lost.
@st.cache_resource
def get_chatbot():
    """Return the compiled chatbot graph."""
    return build_chatbot()


def generate_thread_id():
    """Return a new unique id for a conversation."""
    return str(uuid.uuid4())


def add_thread(thread_id):
    """Add a conversation to the sidebar list, if it is not there already."""
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)


def reset_chat():
    """Start a new, empty conversation."""
    st.session_state['thread_id'] = generate_thread_id()
    add_thread(st.session_state['thread_id'])


def load_conversations(thread_id):
    """Return the messages the checkpointer has saved for a conversation."""
    state = chat.get_state(config={'configurable': {'thread_id': thread_id}})
    return state.values.get('messages', [])


chat = get_chatbot()

# ---------- page and session setup ----------
st.title('LangGraph Chatbot')

# these run only on the first load of a browser session
if 'thread_id' not in st.session_state:
    st.session_state['chat_threads'] = []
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
