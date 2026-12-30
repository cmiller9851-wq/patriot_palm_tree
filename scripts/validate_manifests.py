#!/usr/bin/env python3
"""Structural validation for patriot_palm_tree manifests.

Fail-closed checks only: every tracked JSON file parses, required
manifest fields are present, payment-policy invariants hold, and no
path contains invisible/format Unicode characters (the stray
word-joiner workflow directory class of bug).

This validates structure only. It does not verify any settlement,
payment, receivable, buyout, or counterparty claim in the manifests.
"""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = {
    "manifest.json": ("protocol", "sovereign_authority"),
    "MASTER_TRUST_MANIFEST.json": ("fraud_filters", "inflow_policy", "authority"),
    "patriot_settlement_manifest.json": (
        "protocol_metadata",
        "settlement_terms",
        "forensic_anchor",
    ),
}

POLICY = {
    "fraud_filters": "ENABLED",
    "inflow_policy": "ALLOW_LEGITIMATE_ONLY",
}


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    json_files = sorted(
        p for p in ROOT.rglob("*.json") if ".git" not in p.parts
    )
    if not json_files:
        fail("no JSON manifests found")
    parsed: dict[str, object] = {}
    for path in json_files:
        rel = path.relative_to(ROOT).as_posix()
        try:
            parsed[rel] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            fail(f"{rel} does not parse as JSON: {exc}")

    for rel, fields in REQUIRED.items():
        doc = parsed.get(rel)
        if not isinstance(doc, dict):
            fail(f"{rel} missing or not a JSON object")
        for field in fields:
            if field not in doc:
                fail(f"{rel} missing required field {field!r}")

    trust = parsed["MASTER_TRUST_MANIFEST.json"]
    assert isinstance(trust, dict)
    for field, expected in POLICY.items():
        if trust.get(field) != expected:
            fail(f"MASTER_TRUST_MANIFEST.json {field} must be {expected!r}")

    # No invisible/format characters in any tracked path component.
    for path in ROOT.rglob("*"):
        if ".git" in path.parts:
            continue
        for part in path.relative_to(ROOT).parts:
            for char in part:
                if unicodedata.category(char) == "Cf":
                    fail(
                        "invisible format character "
                        f"U+{ord(char):04X} in path {path.relative_to(ROOT)}"
                    )

    print(
        f"OK: {len(json_files)} JSON files parse; required fields and "
        "policy invariants hold; no invisible-char paths. "
        "Structural validation only - no settlement/payment claim verified."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
