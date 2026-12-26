#!/usr/bin/env python3
"""Upload a compressed question-bank package to a public Supabase Storage bucket."""
from __future__ import annotations
import gzip, json, os, sys, urllib.error, urllib.request
from pathlib import Path
BUCKET = "question-bank"

def request(url: str, key: str, method: str, body=None, headers=None):
    h = {"apikey": key, "Authorization": "Bearer " + key}
    h.update(headers or {})
    req = urllib.request.Request(url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Storage returned HTTP {exc.code}: {detail}") from None

def main():
    root = Path(sys.argv[1])
    base = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["total_questions"] == 1_200_000
    assert len(manifest["categories"]) == 12
    assert all(n == 100_000 for n in manifest["categories"].values())
    bucket_url = base + "/storage/v1/bucket"
    try:
        request(bucket_url, key, "POST", json.dumps({
            "id": BUCKET, "name": BUCKET, "public": True,
            "file_size_limit": 10_000_000,
            "allowed_mime_types": ["application/json"]
        }).encode(), {"Content-Type": "application/json"})
        print("Created public question-bank bucket.")
    except RuntimeError as exc:
        if "HTTP 409" not in str(exc) and "BucketAlreadyExists" not in str(exc):
            raise
        request(bucket_url + "/" + BUCKET, key, "PUT", json.dumps({
            "public": True, "file_size_limit": 10_000_000,
            "allowed_mime_types": ["application/json"]
        }).encode(), {"Content-Type": "application/json"})
        print("Verified existing question-bank bucket is public.")
    files = [manifest_path] + sorted(root.glob("*/*.json.gz"))
    expected = 121
    if len(files) != expected:
        raise RuntimeError(f"Expected {expected} package files, found {len(files)}")
    for i, path in enumerate(files, 1):
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        is_gzip = path.suffix == ".gz"
        headers = {
            "Content-Type": "application/json",
            "Cache-Control": "public, max-age=3600, s-maxage=86400",
            "x-upsert": "true",
        }
        if is_gzip:
            headers["Content-Encoding"] = "gzip"
        request(base + f"/storage/v1/object/{BUCKET}/{rel}", key, "POST", data, headers)
        print(f"Uploaded {i}/{expected}: {rel} ({len(data)} bytes)")
    public = base + f"/storage/v1/object/public/{BUCKET}/manifest.json"
    public_req = urllib.request.Request(public, method="GET")
    with urllib.request.urlopen(public_req, timeout=60) as response:
        status, body = response.status, response.read()
    check = json.loads(body)
    if status != 200 or check["total_questions"] != 1_200_000:
        raise RuntimeError("Public manifest verification failed.")
    print(f"Verified public manifest: {check['total_questions']:,} questions; {len(check['shards'])} shards.")
    sample = check["shards"][0]
    sample_url = base + f"/storage/v1/object/public/{BUCKET}/" + sample["path"]
    sample_req = urllib.request.Request(sample_url, method="GET")
    with urllib.request.urlopen(sample_req, timeout=60) as response:
        encoding = response.headers.get("Content-Encoding", "")
        sample_body = response.read()
    if sample_body.startswith(b"\x1f\x8b"):
        decoded_sample = gzip.decompress(sample_body)
    else:
        # HTTP clients may transparently decompress Content-Encoding: gzip.
        decoded_sample = sample_body
    sample_rows = json.loads(decoded_sample)
    if len(sample_rows) != sample["count"]:
        raise RuntimeError("Public shard content/count verification failed.")
    print(f"Verified public gzip shard: {sample['path']} ({len(sample_rows):,} rows).")
    print(f"Public bank URL: {public}")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Question-bank upload failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
