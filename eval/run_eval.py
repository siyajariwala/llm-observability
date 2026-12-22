import json
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))      # so we can import server.checker
load_dotenv(ROOT / ".env")         # must happen before importing the checker

import groq
from server.checker import check_answer

POLICY = (ROOT / "sdk" / "policy.txt").read_text()
HERE = Path(__file__).parent
dataset = json.loads((HERE / "dataset.json").read_text())
results_path = HERE / "results.json"

# Resume from saved progress, unless you pass --fresh
done = {}
if results_path.exists() and "--fresh" not in sys.argv:
    done = {r["id"]: r for r in json.loads(results_path.read_text())}

for ex in dataset:
    if ex["id"] in done:
        continue
    try:
        out = check_answer(POLICY, ex["answer"], ex["question"])
    except groq.RateLimitError:
        print(f"\nGroq daily limit reached at id={ex['id']}. Progress saved; run again later to continue.")
        break
    done[ex["id"]] = {**ex, "predicted": out["verdict"], "reason": out["reason"]}
    results_path.write_text(json.dumps(list(done.values()), indent=2))

results = [done[ex["id"]] for ex in dataset if ex["id"] in done]
for r in results:
    status = "OK  " if r["predicted"] == r["label"] else "MISS"
    print(f'{status} id={r["id"]} expected={r["label"]} got={r["predicted"]}  ({r["note"]})')

correct = sum(r["predicted"] == r["label"] for r in results)
print(f"\naccuracy: {correct}/{len(results)} (of {len(dataset)} examples)")