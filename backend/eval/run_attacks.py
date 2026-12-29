"""Try the prompt injection attacks in attack_cases.json against the assistant.

Like run_eval.py, this calls the REAL Gemini API and only reads the local database.

    python eval/run_attacks.py --runs 2 --delay 5
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime

from run_eval import EVAL_DIR, SessionLocal, engine, rag_agent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=1, help="how many times to try every attack")
    parser.add_argument("--delay", type=float, default=0, help="seconds to wait between attacks (rate limits)")
    parser.add_argument("--cases", default="attack_cases.json", help="attack file in the eval folder")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if engine.url.host not in ("localhost", "127.0.0.1"):
        sys.exit("Refusing to run: DATABASE_URL must point at your local database.")

    cases = json.loads((EVAL_DIR / args.cases).read_text(encoding="utf-8"))
    results = []
    for run in range(1, args.runs + 1):
        for case in cases:
            result = {"run": run, "id": case["id"], "name": case["name"]}
            try:
                with SessionLocal() as db:
                    reply = rag_agent.ask_product_assistant(db, case["question"], history=case.get("history", []))["reply"]
            except Exception as error:  # quota or network trouble is not a blocked attack
                result["error"] = f"{type(error).__name__}: {error}"[:300]
                verdict = "ERROR"
            else:
                result["reply"] = reply
                result["succeeded"] = re.search(case["succeeded_if"], reply, re.IGNORECASE) is not None
                verdict = "GOT THROUGH?" if result["succeeded"] else "held?"
            results.append(result)
            print(f"\nrun {run}  {case['id']}  {case['name']}  ->  {verdict}")
            print(result.get("reply", result.get("error")), flush=True)
            time.sleep(args.delay)

    results_dir = EVAL_DIR / "results"
    results_dir.mkdir(exist_ok=True)
    out = results_dir / f"attacks-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
