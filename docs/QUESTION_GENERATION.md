# Hindi reasoning question generation

The generator supports all 12 app categories with answer-computable templates:
- Number Series
- Missing Numbers
- Mathematical Reasoning
- Direction Test
- Coding-Decoding
- Analogy
- Classification
- Verbal Reasoning
- Logical Reasoning
- Puzzles
- Non-Verbal Reasoning
- Blood Relations

## Generate a review batch

Generate a candidate batch (the count is per category):

```bash
python tools/generate_questions.py --count 1000 --seed 20261226 --output data/generated_questions.jsonl
python tools/import_questions.py data/generated_questions.jsonl --dry-run
```

At 1,000 per category, the output contains 12,000 candidate records. The CI workflow stress-tests 100,000 per category (1,200,000 total) for generator capacity and duplicate question text. A successful generator test does not mean those records have been uploaded, reviewed, or published.

## Validation, staging, and publication

- Generation writes UTF-8 JSONL and does not publish anything.
- `tools/import_questions.py --dry-run` validates structure, options, answer indexes, explanations, and duplicate fingerprints within the file.
- Upload uses the private Supabase staging table and a server-side service-role credential. Never put that credential in website JavaScript, APK assets, or GitHub source.
- Uploaded rows remain pending review. Never auto-approve generated content.
- Review the mathematical rule, correct answer, Hindi wording, and distractors before approval.
- Only approved and valid rows are promoted to the live question bank.
- Published counts must be measured from `public.questions`; generated or staged rows do not count toward the 1,000,000+ published-question goal.

## Quality limitations

The generator checks structural validity and uses explicit rules, but that does not prove every item is pedagogically strong or that every Hindi question is unambiguous. Some templates are intentionally simple and repetitive in their reasoning pattern. Review quality and diversity before bulk publication.
