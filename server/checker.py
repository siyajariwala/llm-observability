from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq()

JUDGE_PROMPT = """You are checking an AI answer against a source document.

Source document:
{context}

AI answer:
{response}

Is every factual claim in the answer supported by the source document?
Reply with exactly one word on the first line: SUPPORTED or UNSUPPORTED.
On the second line, give a one sentence reason."""


def check_answer(context, response):
    result = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{
            "role": "user",
            "content": JUDGE_PROMPT.format(context=context, response=response),
        }],
    )
    text = result.choices[0].message.content.strip()
    first_line = text.splitlines()[0].strip().upper()

    if first_line.startswith("UNSUPPORTED"):
        verdict = "unsupported"
    elif first_line.startswith("SUPPORTED"):
        verdict = "supported"
    else:
        verdict = "unclear"  # the judge didn't follow the format
    return {"verdict": verdict, "reason": text}