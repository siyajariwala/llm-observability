from dotenv import load_dotenv
from groq import Groq
import time
from tracer import watch
load_dotenv()

# Initialize the Groq client - use client to send requests to the Groq API
client = Groq()
# Define a function to call the Groq API with a question
@watch
def call_groq(question):
    return client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": question}],
    )
# Define a function to ask a question and get the response, wrapped with the watch decorator
def ask(question):
    return call_groq(question).choices[0].message.content

# Example usage
if __name__ == "__main__":
    print(ask("Say hi "))
    