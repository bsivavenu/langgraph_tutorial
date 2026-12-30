"""Basic chatbot with LangGraph: START -> chat_node -> END.

Type a question at the prompt. Type exit, quit or bye to stop.
A SqliteSaver checkpointer saves the conversation history in chatbot.db, so it
is still there on the next run.
"""

import sqlite3
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

# read OPENAI_API_KEY from the .env file
load_dotenv()

model = ChatOpenAI(model='gpt-6-luna')

# the chat history is saved in this file, so it survives restarts
conn = sqlite3.connect('chatbot.db', check_same_thread=False)
checkpoint = SqliteSaver(conn)


class ChatState(TypedDict):
    # add_messages appends new messages instead of overwriting the list
    messages: Annotated[list[BaseMessage], add_messages]


def chat_node(state: ChatState):
    # all messages currently in the state
    messages = state['messages']
    response = model.invoke(messages)
    # return only the new message; the reducer appends it
    return {'messages': [response]}


def build_chatbot():
    graph = StateGraph(ChatState)

    # one node, run from start to end
    graph.add_node('chat_node', chat_node)
    graph.add_edge(START, 'chat_node')
    graph.add_edge('chat_node', END)

    return graph.compile(checkpointer=checkpoint)


def main():
    chat = build_chatbot()
    # the thread_id selects which saved conversation to continue
    config = {'configurable': {'thread_id': '1'}}

    while True:
        # wait for the user to type
        user_message = input('Type here: ')
        # stop on an exit word
        if user_message.strip().lower() in ['exit', 'quit', 'bye']:
            break
        # the checkpointer adds this message to the thread's saved history
        response = chat.invoke(
            {'messages': [HumanMessage(content=user_message)]},
            config=config,
        )
        print('AI:', response['messages'][-1].content)


if __name__ == '__main__':
    main()
