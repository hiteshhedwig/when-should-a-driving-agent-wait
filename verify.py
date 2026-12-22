"""Offline integrity and result check. Does not contact a provider."""

import hashlib
from decimal import Decimal

from collect import LIMIT, LOG, RESULTS, read_rows, spent
from evaluate import validated
from study import OUT, ROOT


def check():
    for manifest in ["plan.sha256", "shift.sha256", "audit.sha256", "outputs.sha256"]:
        for line in (OUT / manifest).read_text().splitlines():
            expected, name = line.split(maxsplit=1)
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Checksum mismatch in {name}")
    records = read_rows(RESULTS)
    starts = read_rows(LOG)
    attempts = [r["attempt"] for r in starts]
    if (
        attempts != list(range(1, len(starts) + 1))
        or sorted(r["attempt"] for r in records) != attempts
    ):
        raise ValueError("Incomplete or inconsistent journal")
    if spent(starts, records) > LIMIT:
        raise ValueError("Budget exceeded")
    if any(not Decimal(r["cost"]).is_finite() or Decimal(r["cost"]) < 0 for r in records):
        raise ValueError("Invalid charge")
    decisions = validated(include_shift=True, include_audit=True)
    if len(decisions) != 12160:
        raise ValueError("Missing decisions")
    print("All archived requests and study outputs verified.")


if __name__ == "__main__":
    check()
