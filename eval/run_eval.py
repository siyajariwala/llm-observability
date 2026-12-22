import json
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))      # so we can import server.checker
load_dotenv(ROOT / ".env")         # must happen before importing the checker

from server.checker import check_answer

POLICY = (ROOT / "sdk" / "policy.txt").read_text()
dataset = json.loads((Path(__file__).parent / "dataset.json").read_text())

results = []
for ex in dataset:
    out = check_answer(POLICY, ex["answer"], ex["question"])
    results.append({**ex, "predicted": out["verdict"], "reason": out["reason"]})
    status = "OK  " if out["verdict"] == ex["label"] else "MISS"
    print(f'{status} id={ex["id"]} expected={ex["label"]} got={out["verdict"]}  ({ex["note"]})')

correct = sum(r["predicted"] == r["label"] for r in results)
print(f"\naccuracy: {correct}/{len(results)}")

(Path(__file__).parent / "results.json").write_text(json.dumps(results, indent=2))