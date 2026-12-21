import os
import time
import requests

SERVER_URL = "http://127.0.0.1:8000/traces"


def send_trace(trace):
    url = os.getenv("WATCH_SERVER_URL", SERVER_URL)
    headers = {}
    api_key = os.getenv("WATCH_API_KEY")
    if api_key:
        headers["x-api-key"] = api_key
    try:
        requests.post(url, json=trace, headers=headers, timeout=2)
    except requests.exceptions.RequestException as e:
        print(f"[watch] could not send trace ({type(e).__name__}), continuing")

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