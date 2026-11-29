from dotenv import load_dotenv
from groq import Groq
import time

load_dotenv()
# Wrapper: goes around any function that returns a Groq response
def watch(func):
    def wrapper(question):
        start = time.time()
        response = func(question)      # the original function runs here
        latency = time.time() - start
        trace = {
            "prompt": question,
            "response": response.choices[0].message.content,
            "model": response.model,
            "latency_s": round(latency, 3),
            "tokens_in": response.usage.prompt_tokens,
            "tokens_out": response.usage.completion_tokens,
        }
        print(trace)
        return response                # hand back exactly what the original returned
    return wrapper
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
    