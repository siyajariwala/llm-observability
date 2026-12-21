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

def parse_verdict(text):
    lines = text.strip().splitlines()
    if not lines:
        return "unclear"  # empty reply: don't crash, don't guess
    first_line = lines[0].strip().upper()
    if first_line.startswith("UNSUPPORTED"):
        return "unsupported"
    if first_line.startswith("SUPPORTED"):
        return "supported"
    return "unclear"  # the judge didn't follow the format

def check_answer(context, response):
    result = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{
            "role": "user",
            "content": JUDGE_PROMPT.format(context=context, response=response),
        }],
    )
    text = (result.choices[0].message.content or "").strip()
    return {"verdict": parse_verdict(text), "reason": text}