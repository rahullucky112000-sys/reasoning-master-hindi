#!/usr/bin/env python3
"""Package a validated JSONL bank into deterministic, compressed category shards."""
from __future__ import annotations
import argparse, gzip, json
from collections import defaultdict
from pathlib import Path

def package(source: Path, output: Path, shard_size: int = 10000) -> dict:
    if shard_size < 1:
        raise ValueError("shard_size must be positive")
    grouped = defaultdict(list)
    with source.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or not row.get("category"):
                raise ValueError(f"Invalid question row at line {line_no}")
            grouped[row["category"]].append(row)
    if not grouped:
        raise ValueError("Question bank is empty")
    output.mkdir(parents=True, exist_ok=True)
    shards, total = [], 0
    for category in sorted(grouped):
        rows = grouped[category]
        for part, start in enumerate(range(0, len(rows), shard_size), 1):
            batch = rows[start:start + shard_size]
            name = f"{part:02d}.json.gz"
            path = output / category_slug(category) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(batch, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            with path.open("wb") as raw:
                with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as gz:
                    gz.write(payload)
            size = path.stat().st_size
            shards.append({"category": category, "path": f"{category_slug(category)}/{name}",
                           "count": len(batch), "compressed_bytes": size})
            total += len(batch)
    manifest = {"schema_version": 1, "total_questions": total, "shard_size": shard_size,
                "categories": {k: len(v) for k, v in sorted(grouped.items())},
                "compressed_bytes": sum(x["compressed_bytes"] for x in shards), "shards": shards}
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest

def category_slug(category: str) -> str:
    return category.lower().replace(" ", "-").replace("/", "-")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("dist/question-bank"))
    parser.add_argument("--shard-size", type=int, default=10000)
    args = parser.parse_args()
    result = package(args.input, args.output, args.shard_size)
    print(f"Packaged {result['total_questions']:,} questions into {len(result['shards'])} gzip shards")
    print(f"Compressed question data: {result['compressed_bytes']:,} bytes")
    for category, count in result["categories"].items():
        print(f"{category}: {count:,}")

if __name__ == "__main__":
    main()
