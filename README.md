# langgraph_tutorial

Small, hands-on notebooks for learning [LangGraph](https://langchain-ai.github.io/langgraph/). They build up from a simple sequential graph to parallel, conditional and iterative workflows that use LLMs, then a chatbot with persistence.

## Notebooks

| Notebook | What it shows | Needs API key |
| --- | --- | --- |
| [1. sequential_workflow.ipynb](1.%20sequential_workflow.ipynb) | Two steps in order: convert a temperature, then label it | No |
| [2. llm_qa_workflow.ipynb](2.%20llm_qa_workflow.ipynb) | A single LLM node that answers a question | Yes |
| [3. prompt_chaining_workflow.ipynb](3.%20prompt_chaining_workflow.ipynb) | Two chained LLM calls: blog outline, then blog | Yes |
| [4. employees_analytics_workflow.ipynb](4.%20employees_analytics_workflow.ipynb) | Parallel workflow: yearly salary, bonus and project rating computed side by side, then summarized | No |
| [5. essay_workflow.ipynb](5.%20essay_workflow.ipynb) | Parallel LLM workflow: three judges score an essay (language, analysis, clarity), then feedback is summarized and scores averaged. Uses structured output and a list reducer | Yes |
| [6. content_moderation.ipynb](6.%20content_moderation.ipynb) | Conditional routing: approve, review or reject a post, first with keyword rules, then with an LLM | For the LLM part |
| [7. Review_workflow.ipynb](7.%20Review_workflow.ipynb) | Conditional routing: thank a positive review, or diagnose a negative one and then write a reply | Yes |
| [8. Iterative_workflow.ipynb](8.%20Iterative_workflow.ipynb) | Loop: write a Facebook post, evaluate it and rewrite it until it is approved or the iteration limit is reached | Yes |
| [9. chatbot_workflow.ipynb](agentic_chatbot/9.%20chatbot_workflow.ipynb) ([script](agentic_chatbot/chatbot_workflow.py)) | A basic chatbot: one LLM node over a list of messages, run in an input loop. Remembers the conversation with a `MemorySaver` checkpointer and a `thread_id`, and inspects the saved state and its history | Yes |
| [10. fault_tolerance_time_travel.ipynb](agentic_chatbot/10.%20fault_tolerance_time_travel.ipynb) | Resume a failed run, replay or change an old checkpoint and update state, with three examples (numbers, food delivery, trip booking), plus notes on production use | No |

## Concepts covered

- **Sequential workflow:** nodes run one after another.
- **Prompt chaining:** the output of one LLM call feeds the next.
- **Parallel workflow:** fan-out from `START` to independent nodes, fan-in to a combining node.
- **Conditional routing:** `add_conditional_edges` picks the next node from the state.
- **Iterative workflow:** an edge back to an earlier node creates a loop, with a limit on iterations.
- **Persistence:** a checkpointer saves the state at each step under a `thread_id`.
- **Short-term memory:** a conversation is remembered within its thread.
- **Fault tolerance:** `invoke(None, config)` resumes a failed run from the last saved step.
- **Time travel:** run again from an old checkpoint, or change it with `update_state` to create a new branch.
- **Chat state:** a list of messages merged with the `add_messages` reducer.
- **Structured output:** a Pydantic schema forces the model to return typed fields.
- **Reducers:** `Annotated[list, operator.add]` merges values written by parallel nodes or appends them across loop iterations.

## Setup

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

For the LLM notebooks, create a `.env` file in the project root (it is ignored by git):

```
OPENAI_API_KEY=your-key-here
```

Then open a notebook in VS Code and select the `.venv` kernel.

## Run the chatbot

All of these need the `.env` file above.

```bash
# in the terminal
uv run python agentic_chatbot/chatbot_workflow.py

# as a simple web app
uv run streamlit run agentic_chatbot/app_simple.py

# web app with a sidebar of past conversations
uv run streamlit run agentic_chatbot/app_threads.py

# web app that saves conversations in a SQLite database
uv run streamlit run agentic_chatbot/app_db.py
```

The first three forget conversations when they are stopped. `app_db.py` uses
[chatbot_db_workflow.py](agentic_chatbot/chatbot_db_workflow.py), a `SqliteSaver`
version of the chatbot, and keeps them in `chatbot.db`. That script also runs in
the terminal:

```bash
uv run python agentic_chatbot/chatbot_db_workflow.py
```

## Evaluate the chatbot

[evaluate_chatbot.py](agentic_chatbot/evaluate_chatbot.py) tests the chatbot from
`chatbot_workflow.py` with [LangSmith](https://docs.smith.langchain.com/). It asks
three questions and scores each reply in two ways: a text match, and an LLM that
judges whether the answer is correct.

Add your LangSmith key to `.env`, next to the OpenAI key:

```
LANGSMITH_API_KEY=your-langsmith-key
```

Then run:

```bash
uv run python agentic_chatbot/evaluate_chatbot.py
```

The terminal prints a link to the results. The questions are uploaded to a
dataset named `chatbot-basics` on the first run only.

## Notes

- The graph diagram in `4. employees_analytics_workflow.ipynb` is drawn by an online service, so it needs internet.
- The notebooks use the model name `gpt-6-luna`; change it to any chat model your key can access.
