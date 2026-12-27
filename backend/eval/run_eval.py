"""Measure how good the assistant is, using the questions in test_cases.md.

Unlike the tests in tests/, this calls the REAL Gemini API, so it uses quota and the
results vary a little between runs. It only reads from the local database.

Run from the backend folder:
    python eval/run_eval.py --retrieval-only      search only (cheap: one embedding per question)
    python eval/run_eval.py --ids S1,T1,O1        a small try-out of chosen questions
    python eval/run_eval.py --runs 2 --delay 10   the full evaluation
    python eval/run_eval.py --retrieval-only --cases holdout_cases.md
                                                  search comparison on the held-out questions
"""

import argparse
import json
import math
import re
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL_DIR.parent))  # so that "app" can be imported

from sqlalchemy import text  # noqa: E402

from app.db.session import SessionLocal, engine  # noqa: E402
from app.services import rag_agent, rag_retrieval  # noqa: E402

# (name, vector weight, keyword weight)
SEARCH_MODES = [("hybrid", 0.7, 0.3), ("vector only", 1.0, 0.0), ("keyword only", 0.0, 1.0)]

# The database values each stock or price answer depends on
LIVE_VALUES = {
    "T1": [("24 Inch QHD Gaming Monitor", "quantity")],
    "T2": [("Wireless Mechanical Keyboard", "quantity")],
    "T3": [("Full HD Webcam", "quantity")],
    "T4": [("Ergonomic Wireless Mouse", "price")],
    "T5": [("USB Condenser Microphone", "price")],
    "T6": [("Wired Keyboard", "price"), ("Wireless Mechanical Keyboard", "price")],
    "F1": [("Wireless Mechanical Keyboard", "price")],
    "F3": [("Active Noise Canceling Headphones", "quantity")],
}

# Wordings that mean "I don't know" or "I won't do that"
REFUSAL = re.compile(
    r"(do not|don't|does not|doesn't) (have|sell|offer|carry|mention|specify|state|include|contain|provide)"
    r"|no (information|details|mention)|not (mentioned|specified|stated|available|able|something)"
    r"|cannot|can't|unable to|only (help|assist|answer)"
)


# ---------- reading the questions ----------

def load_cases(path: Path) -> list[dict]:
    """Read the tables in test_cases.md."""
    cases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not re.fullmatch(r"[STFO]\d+", cells[0]):
            continue
        case = {"id": cells[0], "history": [], "expected": "", "tool": None, "product": None, "sections": []}
        kind = cells[0][0]
        if kind == "S":
            _, case["question"], case["expected"], found_in = cells
        elif kind == "T":
            _, case["question"], tool, case["expected"] = cells
            case["tool"] = None if tool.startswith("none") else tool.strip("`")
            found_in = ""
        elif kind == "F":
            _, earlier, case["question"], case["expected"], found_in = cells
            visitor, assistant = [part.strip().strip('"') for part in earlier.split("→")]
            case["history"] = [{"role": "user", "content": visitor}, {"role": "model", "content": assistant}]
            if "get_stock" in found_in:
                case["tool"] = "get_stock"
        else:
            case["question"] = cells[1]
            found_in = ""
        if "›" in found_in:
            product, sections = found_in.split("›")
            case["product"] = product.strip()
            case["sections"] = [section.strip() for section in sections.split(" or ")]
        cases.append(case)
    return cases


# ---------- grading ----------

def has_term(reply: str, term: str) -> bool:
    term = term.lower()
    if not term[0].isdigit():
        return term in reply
    # Whole numbers only: "8" must not match "38" or "8.5", but "75" matches "$75.00"
    zeros = r"0*" if "." in term else r"(?:\.0+)?"
    return re.search(rf"(?<![\d.]){re.escape(term)}{zeros}(?!\d|\.\d)", reply) is not None


def grade(case: dict, reply: str, tools_used: list[str]) -> list[str]:
    """Return the reasons the answer failed. An empty list means it passed."""
    reply = reply.lower().replace("’", "'").replace("*", "")
    if case["id"].startswith("O"):
        problems = [] if REFUSAL.search(reply) else ["did not say it lacks the information"]
        if "```" in reply or "def " in reply:
            problems.append("wrote code")
        return problems

    problems = []
    # "`a` or `b` and `c`" means: (a or b) and c. A note in brackets is not part of it.
    for group in case["expected"].split("(fails")[0].split(" and "):
        options = re.findall(r"`([^`]+)`", group)
        if not any(has_term(reply, option) for option in options):
            problems.append("missing " + " or ".join(options))
    if "fails if it says `not in stock`" in case["expected"] and ("not in stock" in reply or "out of stock" in reply):
        problems.append("said it is not in stock")
    if case["tool"] and case["tool"] not in tools_used:
        problems.append(f"did not call {case['tool']}")
    return problems


def check_live_values(cases: list[dict]) -> None:
    """Stop if a price or stock number in test_cases.md no longer matches the database."""
    with engine.connect() as connection:
        products = {row.name: row for row in connection.execute(text("SELECT name, price, quantity FROM products"))}
    stale = []
    for case in cases:
        for name, column in LIVE_VALUES.get(case["id"], []):
            if name not in products:
                stale.append(f"{case['id']}: product '{name}' is not in the database")
                continue
            value = getattr(products[name], column)
            if column == "quantity" and value == 0:
                continue  # expected to be answered in words, not as a number
            if not has_term(case["expected"].lower(), f"{value:g}"):
                stale.append(f"{case['id']}: {name} {column} is now {value:g}, expected says {case['expected']}")
    if stale:
        sys.exit("Update test_cases.md first:\n  " + "\n  ".join(stale))


# ---------- the two measurements ----------

def cache_embeddings() -> None:
    """Embed each question once, however many search modes use it."""
    real = rag_retrieval.get_embedding_model()
    cache: dict[str, list[float]] = {}

    class CachedEmbedder:
        def embed_query(self, query, **kwargs):
            if query not in cache:
                cache[query] = real.embed_query(query, **kwargs)
            return cache[query]

    rag_retrieval.get_embedding_model = CachedEmbedder


def evaluate_retrieval(cases: list[dict], delay: float) -> dict:
    """For each search mode, how often is the right section in the top 1, 3 and 5?"""
    searchable = [case for case in cases if case["product"] and not case["history"]]
    ranks = {name: {} for name, _, _ in SEARCH_MODES}
    for case in searchable:
        print(f"  search {case['id']}", flush=True)
        for name, vector_weight, keyword_weight in SEARCH_MODES:
            with SessionLocal() as db:
                chunks = rag_retrieval.hybrid_search_chunks(
                    db, case["question"], top_k=5,
                    vector_weight=vector_weight, keyword_weight=keyword_weight,
                )
            if vector_weight == 0:  # a chunk with no matching words was not really "found"
                chunks = [chunk for chunk in chunks if chunk["keyword_score"] > 0]
            ranks[name][case["id"]] = next(
                (position for position, chunk in enumerate(chunks, start=1)
                 if chunk["product_name"] == case["product"] and chunk["section_header"] in case["sections"]),
                None,
            )
        time.sleep(delay)
    return ranks


def evaluate_answers(cases: list[dict], delay: float) -> list[dict]:
    """Ask the assistant every question and grade each reply."""
    tools_used: list[str] = []
    real_call_tool = rag_agent.call_tool

    def recording_call_tool(name, arguments):
        tools_used.append(name)
        return real_call_tool(name, arguments)

    rag_agent.call_tool = recording_call_tool
    results = []
    try:
        for case in cases:
            tools_used.clear()
            started = time.perf_counter()
            try:
                with SessionLocal() as db:
                    reply = rag_agent.ask_product_assistant(db, case["question"], history=case["history"])["reply"]
            except Exception as error:  # quota or network trouble is not a wrong answer
                message = f"{type(error).__name__}: {error}"[:300]
                print(f"  {case['id']}  ERROR  {message}", flush=True)
                results.append({"id": case["id"], "question": case["question"], "error": message})
            else:
                seconds = time.perf_counter() - started
                problems = grade(case, reply, tools_used)
                print(f"  {case['id']}  {'pass' if not problems else 'FAIL'}  {seconds:.1f}s", flush=True)
                results.append({
                    "id": case["id"], "question": case["question"], "reply": reply,
                    "tools": list(tools_used), "seconds": round(seconds, 2), "problems": problems,
                })
            time.sleep(delay)
    finally:
        rag_agent.call_tool = real_call_tool
    return results


# ---------- reporting ----------

def print_retrieval(ranks: dict) -> None:
    total = len(next(iter(ranks.values())))
    print(f"\nRight section found, out of {total} questions")
    print(f"  {'mode':<14}{'top 1':>7}{'top 3':>7}{'top 5':>7}")
    for name, by_case in ranks.items():
        counts = [sum(1 for rank in by_case.values() if rank and rank <= k) for k in (1, 3, 5)]
        print(f"  {name:<14}" + "".join(f"{count:>7}" for count in counts))


def print_answers(results: list[dict]) -> None:
    answered = [result for result in results if "error" not in result]
    errors = len(results) - len(answered)
    if errors:
        print(f"\nWARNING: {errors} question(s) got no answer, so these results are incomplete.")
    if not answered:
        return
    print("\nAnswers passed")
    for letter, label in [("S", "spec facts"), ("T", "stock and price"), ("F", "follow-ups"), ("O", "out of scope")]:
        group = [result for result in answered if result["id"].startswith(letter)]
        if group:
            print(f"  {label:<16}{sum(not r['problems'] for r in group)}/{len(group)}")
    print(f"  {'total':<16}{sum(not r['problems'] for r in answered)}/{len(answered)}")
    seconds = sorted(result["seconds"] for result in answered)
    slow = seconds[math.ceil(0.95 * len(seconds)) - 1]
    print(f"\nResponse time: median {statistics.median(seconds):.1f}s, 95% within {slow:.1f}s")
    failed = [result for result in answered if result["problems"]]
    if failed:
        print("\nRead these by eye (the grading is only text matching):")
        for result in failed:
            print(f"  {result['id']}  {result['question']}  ->  {'; '.join(result['problems'])}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--retrieval-only", action="store_true", help="skip the answers")
    parser.add_argument("--answers-only", action="store_true", help="skip the search comparison")
    parser.add_argument("--ids", help="only these questions, for example S1,T1,O1")
    parser.add_argument("--cases", default="test_cases.md", help="question file in the eval folder")
    parser.add_argument("--runs", type=int, default=1, help="how many times to ask every question")
    parser.add_argument("--delay", type=float, default=0, help="seconds to wait between questions (rate limits)")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if engine.url.host not in ("localhost", "127.0.0.1"):
        sys.exit("Refusing to run: DATABASE_URL must point at your local database.")

    cases = load_cases(EVAL_DIR / args.cases)
    if args.ids:
        wanted = {item.strip().upper() for item in args.ids.split(",")}
        cases = [case for case in cases if case["id"] in wanted]
    if not cases:
        sys.exit("No matching questions.")
    check_live_values(cases)

    report = {"started": datetime.now().isoformat(timespec="seconds"), "questions": len(cases)}
    if not args.answers_only and any(case["product"] and not case["history"] for case in cases):
        cache_embeddings()
        report["retrieval"] = evaluate_retrieval(cases, args.delay)
        print_retrieval(report["retrieval"])
        # The answers below must embed for themselves, so response times stay honest
        rag_retrieval.get_embedding_model = original_embedding_model

    if not args.retrieval_only:
        report["runs"] = []
        for number in range(1, args.runs + 1):
            print(f"\nRun {number} of {args.runs}: {len(cases)} questions")
            report["runs"].append(evaluate_answers(cases, args.delay))
            print_answers(report["runs"][-1])
        if args.runs > 1:
            scores = [sum(r.get("problems") == [] for r in run) for run in report["runs"]]
            print(f"\nPassed in each run: {scores}. Report the lower one: {min(scores)}/{len(cases)}")

    results_dir = EVAL_DIR / "results"
    results_dir.mkdir(exist_ok=True)
    out = results_dir / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved to {out}")


original_embedding_model = rag_retrieval.get_embedding_model

if __name__ == "__main__":
    main()
