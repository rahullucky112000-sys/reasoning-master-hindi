#!/usr/bin/env python3
"""Validate Hindi reasoning questions and stage them in Supabase.

Required environment:
  SUPABASE_URL
  SUPABASE_SERVICE_ROLE_KEY (server-side secret; never commit or expose it)

Input: UTF-8 JSONL, one question object per line.
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, urllib.error, urllib.request, uuid
from collections import Counter

CATEGORIES = {
    "Number Series", "Coding-Decoding", "Blood Relations", "Direction Test",
    "Analogy", "Classification", "Mathematical Reasoning", "Verbal Reasoning",
    "Logical Reasoning", "Puzzles", "Non-Verbal Reasoning", "Missing Numbers",
}
DIFFICULTIES = {"easy", "medium", "hard"}

def norm(value: str) -> str:
    return " ".join(value.casefold().split())

def validate(obj: dict, line: int) -> tuple[dict | None, list[str]]:
    errors = []
    category = obj.get("category")
    difficulty = obj.get("difficulty", "medium")
    question = obj.get("question_hi")
    options = obj.get("options")
    answer = obj.get("correct_option")
    explanation = obj.get("explanation_hi")
    if category not in CATEGORIES: errors.append("unknown category")
    if difficulty not in DIFFICULTIES: errors.append("difficulty must be easy/medium/hard")
    if not isinstance(question, str) or len(question.strip()) < 5: errors.append("question_hi is missing/too short")
    if not isinstance(options, list) or len(options) != 4 or not all(isinstance(x, str) and x.strip() for x in options):
        errors.append("options must contain exactly four non-empty strings")
    elif len({norm(x) for x in options}) != 4: errors.append("options must be distinct")
    if isinstance(answer, bool) or not isinstance(answer, int) or answer not in range(4):
        errors.append("correct_option must be an integer from 0 to 3")
    if not isinstance(explanation, str) or len(explanation.strip()) < 8:
        errors.append("explanation_hi is missing/too short")
    if errors: return None, [f"line {line}: {e}" for e in errors]
    canonical = category + "|" + question.strip()
    digest = hashlib.md5(canonical.encode("utf-8")).hexdigest()
    return {
        "batch_id": None, "category": category, "difficulty": difficulty,
        "question_hi": question.strip(), "options": options,
        "correct_option": answer, "explanation_hi": explanation.strip(),
        "duplicate_hash": digest, "source_type": "imported",
        "validation_status": "valid", "validation_errors": [],
        "review_status": "pending",
    }, []

def validate_connection_config(url: str, key: str) -> tuple[str, str]:
    """Normalize and validate HTTP header configuration without revealing secrets."""
    url, key = (url or "").strip(), (key or "").strip()
    if not url or not key:
        raise ValueError("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in repository secrets.")
    for label, value in (("SUPABASE_URL", url), ("SUPABASE_SERVICE_ROLE_KEY", key)):
        try:
            value.encode("ascii")
        except UnicodeEncodeError as exc:
            raise ValueError(
                f"{label} contains non-ASCII characters at character position {exc.start}. "
                "Re-copy the exact value; do not include labels, quotes, or extra text."
            ) from None
    if any(ch in key for ch in "\r\n\t"):
        raise ValueError("SUPABASE_SERVICE_ROLE_KEY contains a line break or tab.")
    if not url.startswith("https://"):
        raise ValueError("SUPABASE_URL must start with https://.")
    return url.rstrip("/"), key


def post_rows(url: str, key: str, rows: list[dict]) -> None:
    endpoint = url.rstrip("/") + "/rest/v1/question_import_staging?on_conflict=duplicate_hash"
    body = json.dumps(rows, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(endpoint, data=body, method="POST", headers={
        "apikey": key, "Authorization": "Bearer " + key,
        "Content-Type": "application/json", "Prefer": "resolution=ignore-duplicates,return=minimal",
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status not in (200, 201, 204):
                raise RuntimeError(f"Supabase returned HTTP {response.status}")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"Supabase HTTP {exc.code}: {detail}") from exc

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSONL question file")
    parser.add_argument("--dry-run", action="store_true", help="validate only; do not upload")
    parser.add_argument("--batch-id", help="reuse a UUID batch id; otherwise generate one")
    parser.add_argument("--chunk-size", type=int, default=500)
    args = parser.parse_args()
    if not 1 <= args.chunk_size <= 500: parser.error("--chunk-size must be 1..500")
    batch_id = str(uuid.UUID(args.batch_id)) if args.batch_id else str(uuid.uuid4())
    valid, errors, seen = [], [], set()
    with open(args.input, encoding="utf-8") as stream:
        for number, raw in enumerate(stream, 1):
            if not raw.strip(): continue
            try: obj = json.loads(raw)
            except json.JSONDecodeError as exc:
                errors.append(f"line {number}: invalid JSON ({exc.msg})"); continue
            if not isinstance(obj, dict):
                errors.append(f"line {number}: each line must be a JSON object"); continue
            row, row_errors = validate(obj, number)
            if row_errors: errors.extend(row_errors); continue
            if row["duplicate_hash"] in seen:
                errors.append(f"line {number}: duplicate question inside this file"); continue
            seen.add(row["duplicate_hash"])
            row["batch_id"] = batch_id
            valid.append(row)
    print(f"Batch: {batch_id}")
    print(f"Valid rows: {len(valid)} | Rejected rows: {len(errors)}")
    print("Category counts:", dict(Counter(r["category"] for r in valid)))
    for error in errors: print("ERROR:", error)
    if errors: return 2
    if args.dry_run:
        print("Dry run only. Nothing was uploaded.")
        return 0
    try:
        url, key = validate_connection_config(
            os.getenv("SUPABASE_URL", ""),
            os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    for start in range(0, len(valid), args.chunk_size):
        post_rows(url, key, valid[start:start + args.chunk_size])
        print(f"Staged {min(start + args.chunk_size, len(valid))}/{len(valid)}")
    print("Upload requests completed. Duplicate hashes already present in staging are safely ignored. Rows remain pending human review; none are published automatically.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
