"""Score the chatbot on a few questions with LangSmith.

How it works:
1. A dataset holds the questions and their expected answers.
2. target() asks the chatbot each question.
3. Two evaluators score every reply:
   contains_answer  simple text match, free but easy to fool
   llm_judge        a second LLM call that checks the meaning
4. LangSmith saves the replies and scores as an experiment.

Run from the project root (needs OPENAI_API_KEY and LANGSMITH_API_KEY in .env):
    uv run python agentic_chatbot/evaluate_chatbot.py
"""

import uuid

from langchain_openai import ChatOpenAI
from langsmith import Client
from pydantic import BaseModel

from chatbot_workflow import build_chatbot

# the dataset's name in LangSmith
DATASET_NAME = 'chatbot-basics'

# question, and a word the answer must contain
QUESTIONS = [
    ('What is the capital of India?', 'Delhi'),
    ('What is 12 multiplied by 8?', '96'),
    ('Which planet is known as the Red Planet?', 'Mars'),
]

# the chatbot being tested; its MemorySaver keeps tests out of chatbot.db
chat = build_chatbot()


class Grade(BaseModel):
    """The judge's verdict on one reply."""

    # reason comes first, so the judge explains before it decides
    reason: str
    correct: bool


# with_structured_output makes the judge return a Grade, not free text
judge = ChatOpenAI(model='gpt-6-luna').with_structured_output(Grade)


def target(inputs):
    """Ask the chatbot one question, in a new conversation.

    inputs is one example's question: {'question': ...}
    """
    # a new thread_id, so earlier questions do not affect this one
    config = {'configurable': {'thread_id': str(uuid.uuid4())}}
    result = chat.invoke({'messages': [('human', inputs['question'])]}, config)
    return {'answer': result['messages'][-1].content}


def contains_answer(outputs, reference_outputs):
    """Return True if the expected word is in the reply.

    outputs comes from target(); reference_outputs is the expected answer.
    """
    # lower() makes the match ignore capital letters
    return reference_outputs['answer'].lower() in outputs['answer'].lower()


def llm_judge(inputs, outputs, reference_outputs):
    """Ask an LLM whether the reply is correct.

    Returns the score with the judge's reason, shown as a comment.
    """
    grade = judge.invoke(
        'You are grading a chatbot reply.\n'
        f"Question: {inputs['question']}\n"
        f"Expected answer: {reference_outputs['answer']}\n"
        f"Chatbot reply: {outputs['answer']}\n"
        'Mark it correct only if the reply gives the expected answer and '
        'does not contradict it. Give a short reason.'
    )
    return {'key': 'llm_judge', 'score': grade.correct,
            'comment': grade.reason}


def main():
    """Create the dataset if needed, then run the evaluation."""
    client = Client()

    # create the dataset on the first run only
    if not client.has_dataset(dataset_name=DATASET_NAME):
        client.create_dataset(DATASET_NAME)
        client.create_examples(
            dataset_name=DATASET_NAME,
            examples=[
                {'inputs': {'question': q}, 'outputs': {'answer': a}}
                for q, a in QUESTIONS
            ],
        )

    # runs target on every example, then scores each reply
    client.evaluate(
        target,
        data=DATASET_NAME,
        evaluators=[contains_answer, llm_judge],
        experiment_prefix='chatbot',
    )


if __name__ == '__main__':
    main()
