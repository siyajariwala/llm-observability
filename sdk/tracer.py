import time
import requests

SERVER_URL = "http://127.0.0.1:8000/traces"


def send_trace(trace):
    try:
        requests.post(SERVER_URL, json=trace, timeout=2)
    except requests.exceptions.RequestException:
        print("[watch] could not send trace, continuing")

def watch(func):
    def wrapper(question, context=None):
        start = time.time()
        response = func(question,context)
        latency = time.time() - start
        trace = {
            "prompt": question,
            "context": context,
            "response": response.choices[0].message.content,
            "model": response.model,
            "latency_s": round(latency, 3),
            "tokens_in": response.usage.prompt_tokens,
            "tokens_out": response.usage.completion_tokens,
        }
        send_trace(trace)
        return response
    return wrapper