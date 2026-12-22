"""Paid collection for the frozen study. Running without --live is a dry run."""

import argparse
import json
import os
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from urllib import error, request

from audit_cases import checks
from shift import shifted
from study import ACTIONS, MODELS, OUT, cases

D = Decimal
LIMIT = D("1.00")
PILOT = D("0.032")  # conservative allowance, including early formatting failures
PRICES = {"gpt": (D("0.4"), D("1.6")), "gemini": (D("0.1"), D("0.4"))}  # per million
LOG = OUT / "requests.jsonl"
RESULTS = OUT / "responses.jsonl"
URL = "https://openrouter.ai/api/v1/"


def reserve(model):
    prompt, output = PRICES[model]
    # Contents are fixed English prompts under 2,000 bytes; allow overhead for schema.
    return (3000 * prompt + 40 * output) / 1000000


def verify_prices():
    with request.urlopen(URL + "models", timeout=25) as res:
        pricing = {r["id"]: r["pricing"] for r in json.load(res)["data"]}
    for name, model in MODELS.items():
        rates = pricing[model]
        actual = tuple(D(rates[k]) * 1000000 for k in ("prompt", "completion"))
        if any(price > cap for price, cap in zip(actual, PRICES[name])) or D(
            rates.get("request", "0")
        ):
            raise RuntimeError("Unexpected model price. Stopping before paid requests.")


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(case, key):
    req = request.Request(
        URL + "chat/completions",
        data=case.body(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    charge = reserve(case.model)
    try:
        with request.build_opener(NoRedirect).open(req, timeout=45) as res:
            r = json.load(res)
        if "error" in r:
            return {"error": str(r["error"].get("code", "api")), "cost": str(charge)}
        usage = r["usage"]
        amount = D(str(usage["cost"]))
        if amount.is_finite() and amount >= 0:
            charge = amount
        else:
            raise ValueError("no charge")
        choice = r["choices"][0]
        action = json.loads(choice["message"]["content"])["action"]
        if choice.get("finish_reason") != "stop" or action not in ACTIONS:
            raise ValueError("bad answer")
        return dict(
            action=action,
            cost=str(charge),
            served=r["model"],
            provider=r.get("provider"),
            created=r["created"],
            input_tokens=usage["prompt_tokens"],
            output_tokens=usage["completion_tokens"],
        )
    except error.HTTPError as exc:
        # No completions on rejected requests. Do not log body or headers.
        return dict(
            error=str(exc.code),
            cost="0" if exc.code in (400, 401, 402, 403, 404, 429) else str(charge),
        )
    except Exception as exc:
        return dict(error=type(exc).__name__, cost=str(charge))


def read_rows(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def spent(starts, answers):
    costs = {s["attempt"]: D(s["reserve"]) for s in starts}
    for a in answers:
        costs[a["attempt"]] = D(a["cost"])
    return PILOT + sum(costs.values())


def append(file, row):
    file.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
    file.flush()
    os.fsync(file.fileno())


def collect(args):
    starts = read_rows(LOG)
    answers = read_rows(RESULTS)
    if answers and not starts:
        raise RuntimeError("Missing local budget journal. Refusing new calls.")
    previous = {(r["style"], r["sha256"]) for r in answers if "action" in r}
    total = spent(starts, answers)
    source = {"shifted": shifted, "audit": checks}.get(args.style, lambda: cases(args.style))()
    jobs = [c for c in source if (c.style, c.digest()) not in previous]
    print("Outstanding", len(jobs), "budget used or reserved, incl. pilot USD", total, flush=True)
    if not args.live or not jobs:
        return
    verify_prices()
    key = (
        Path(os.environ.get("OPENROUTER_KEY_FILE", str(Path.home() / "openrouter_key_safedrive")))
        .read_text()
        .strip()
    )
    if not key.startswith("sk-or-") or len(key.split()) != 1:
        raise RuntimeError("Invalid API key format")
    jobs = jobs[: args.count]
    pending = {}
    attempted = completed = failures = 0
    halt = False
    with LOG.open("a") as log, RESULTS.open("a") as results, ThreadPoolExecutor(
        args.workers
    ) as pool:
        while pending or (not halt and attempted < len(jobs)):
            while not halt and len(pending) < args.workers and attempted < len(jobs):
                c = jobs[attempted]
                hold = reserve(c.model)
                if total + hold > LIMIT:
                    if not pending:
                        print("Budget reached.")
                        halt = True
                    break
                attempt = len(starts) + attempted + 1
                append(log, dict(attempt=attempt, sha256=c.digest(), reserve=str(hold)))
                total += hold
                attempted += 1
                pending[pool.submit(fetch, c, key)] = (c, attempt)
            if not pending:
                break
            for future in wait(pending, return_when=FIRST_COMPLETED).done:
                c, attempt = pending.pop(future)
                answer = future.result()
                total += D(answer["cost"]) - reserve(c.model)
                append(results, dict(**asdict(c), attempt=attempt, sha256=c.digest(), **answer))
                completed += 1
                if "error" in answer:
                    failures += 1
                    print("Error", c.model, answer["error"], flush=True)
                    if (
                        answer["error"] in ("400", "401", "402", "403", "404", "429")
                        or failures >= 6
                    ):
                        halt = True
                if D(answer["cost"]) > reserve(c.model):
                    print("Unexpected price, stopping.")
                    halt = True
                if completed % 100 == 0 or completed <= 4:
                    print(
                        completed,
                        c.model,
                        answer.get("input_tokens"),
                        answer.get("output_tokens"),
                        "USD",
                        answer["cost"],
                        "incl pending reserves",
                        total,
                        flush=True,
                    )
    print("Attempts", completed, "errors", failures, "budget used or reserved USD", total)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", action="store_true")
    p.add_argument("--style", choices=["main", "alternate", "shifted", "audit"], default="main")
    p.add_argument("--workers", type=int, default=6, choices=range(1, 13))
    p.add_argument("--count", type=int, default=10000)
    args = p.parse_args()
    if args.count < 1:
        p.error("count must be positive")
    OUT.mkdir(exist_ok=True)
    if args.live:
        import fcntl

        with (OUT / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            collect(args)
    else:
        collect(args)
