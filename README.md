# langgraph_tutorial

Small, hands-on notebooks for learning [LangGraph](https://langchain-ai.github.io/langgraph/).

## Notebooks

| Notebook | What it shows | Needs API key |
| --- | --- | --- |
| [sequential_workflow.ipynb](sequential_workflow.ipynb) | Two steps in order: convert a temperature, then label it | No |
| [llm_qa_workflow.ipynb](llm_qa_workflow.ipynb) | A single LLM node that answers a question | Yes |
| [prompt_chaining_workflow.ipynb](prompt_chaining_workflow.ipynb) | Two chained LLM calls: blog outline, then blog | Yes |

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
