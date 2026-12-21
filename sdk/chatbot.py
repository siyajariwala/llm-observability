from dotenv import load_dotenv
from groq import Groq
import time
from tracer import watch
load_dotenv()
from pathlib import Path
# Initialize the Groq client - use client to send requests to the Groq API
client = Groq()
POLICY = (Path(__file__).parent / "policy.txt").read_text()
# Define a function to call the Groq API with a question
@watch
def call_groq(question,context):
    return client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "system",
             "content": "Answer using ONLY this policy. If the answer is not in it, say you don't know.\n\n" + context},
            {"role": "user", "content": question},
        ],
    )
# Define a function to ask a question and get the response, wrapped with the watch decorator
def ask(question):
    return call_groq(question, POLICY).choices[0].message.content

# Example usage
if __name__ == "__main__":
    print(ask("Is there anything required for returning a product?")) 
    