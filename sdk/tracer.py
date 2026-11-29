import time


def watch(func):
    def wrapper(question):
        start = time.time()
        response = func(question)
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
        return response
    return wrapper