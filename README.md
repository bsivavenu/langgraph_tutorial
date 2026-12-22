# langgraph_tutorial

Small, hands-on notebooks for learning [LangGraph](https://langchain-ai.github.io/langgraph/). They build up from a simple sequential graph to parallel workflows that use LLMs.

## Notebooks

| Notebook | What it shows | Needs API key |
| --- | --- | --- |
| [sequential_workflow.ipynb](sequential_workflow.ipynb) | Two steps in order: convert a temperature, then label it | No |
| [llm_qa_workflow.ipynb](llm_qa_workflow.ipynb) | A single LLM node that answers a question | Yes |
| [prompt_chaining_workflow.ipynb](prompt_chaining_workflow.ipynb) | Two chained LLM calls: blog outline, then blog | Yes |
| [employees_analytics_workflow.ipynb](employees_analytics_workflow.ipynb) | Parallel workflow: yearly salary, bonus and project rating computed side by side, then summarized | No |
| [essay_workflow.ipynb](essay_workflow.ipynb) | Parallel LLM workflow: three judges score an essay (language, analysis, clarity), then feedback is summarized and scores averaged. Uses structured output and a list reducer | Yes |

## Concepts covered

- **Sequential workflow:** nodes run one after another.
- **Prompt chaining:** the output of one LLM call feeds the next.
- **Parallel workflow:** fan-out from `START` to independent nodes, fan-in to a combining node.
- **Structured output:** a Pydantic schema forces the model to return typed fields.
- **Reducers:** `Annotated[list, operator.add]` merges values written by parallel nodes.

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

## Notes

- The graph diagram in `employees_analytics_workflow.ipynb` is drawn by an online service, so it needs internet.
- The notebooks use the model name `gpt-6-luna`; change it to any chat model your key can access.
