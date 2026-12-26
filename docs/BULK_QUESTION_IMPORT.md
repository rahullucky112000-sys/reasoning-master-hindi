# Bulk question import

This is the controlled ingestion path for the 1,000,000+ question goal. It deliberately separates **validation**, **staging**, **human review**, and **publication**.

## Input format

UTF-8 JSONL: one JSON object per line.

Required fields:
- `category`: one of the 12 exact category names used by the app.
- `difficulty`: `easy`, `medium`, or `hard` (defaults to medium).
- `question_hi`: Hindi question text.
- `options`: exactly four distinct, non-empty strings.
- `correct_option`: zero-based integer (0–3).
- `explanation_hi`: Hindi explanation.

## 1. Validate locally

```bash
python3 tools/import_questions.py data/questions.jsonl --dry-run
```

The importer rejects malformed JSON, unsupported categories, missing text, invalid answer indexes, repeated options, and duplicates within the same file. The duplicate fingerprint matches the live question bank's existing MD5 format over exact category + trimmed question text. It is a deduplication key, not a security credential.

## 2. Upload to the private staging table

Set secrets only in your terminal/CI secret store. Never put the service-role key in website JavaScript, APK assets, GitHub source, or a public issue.

```bash
export SUPABASE_URL="https://YOUR_PROJECT.supabase.co"
export SUPABASE_SERVICE_ROLE_KEY="YOUR_SERVER_SIDE_SERVICE_ROLE_KEY"
python3 tools/import_questions.py data/questions.jsonl
```

Uploads are chunked (200 rows by default) to `public.question_import_staging`. The staging table has RLS enabled and no grants for `anon` or `authenticated`; only `service_role` is granted access. Every row starts with `review_status='pending'`. Nothing is published by upload.

## 3. Review in Supabase SQL Editor

Replace the UUID with the batch ID printed by the importer.

```sql
select category, difficulty, question_hi, options, correct_option, explanation_hi,
       validation_status, validation_errors, review_status
from public.question_import_staging
where batch_id = 'YOUR-BATCH-UUID'
order by category, created_at;
``

After independently checking the reasoning and answer key, approve only reviewed rows:

```sql
update public.question_import_staging
set review_status = 'approved', reviewed_at = now()
where batch_id = 'YOUR-BATCH-UUID'
  and validation_status = 'valid'
  and review_status = 'pending';
``

Reject rows that fail review:

```sql
update public.question_import_staging
set review_status = 'rejected', reviewed_at = now()
where batch_id = 'YOUR-BATCH-UUID'
  and review_status = 'pending';
``

## 4. Publish approved rows

Run as the Supabase `service_role` or database administrator (not from the browser):

```sql
select * from public.promote_approved_question_import_batch('YOUR-BATCH-UUID');
``

The function inserts only valid, approved, not-yet-imported rows into `public.questions`, marks them verified/published, and skips fingerprints already present in the live question table. Re-running a batch does not create duplicate live rows.

## Operational safeguards

- Keep service-role credentials server-side only.
- Never auto-approve AI-generated content. A syntactically valid question can still have a wrong answer or ambiguous wording.
- Start with small batches, review every row, then increase volume only after QA is reliable.
- Track published counts from `public.questions`; staged or rejected rows do not count toward the 1,000,000 target.
