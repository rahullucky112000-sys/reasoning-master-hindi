# Hindi reasoning question generation

The generator currently supports five deterministic, answer-computable categories:
Number Series, Missing Numbers, Mathematical Reasoning, Direction Test, and
Coding-Decoding. It intentionally does not fabricate questions for the other
seven categories until their templates have explicit answer logic and tests.

## Generate a review batch

From the repository root:

```bash
python tools/generate_questions.py --count 1000 --seed 20261226 --output data/generated_questions.jsonl
python tools/import_questions.py --input data/generated_questions.jsonl --dry-run
```

The default creates 5,000 records (1,000 per supported category). Use a new seed
for a different candidate batch. The output is JSONL and can be passed to the
existing staging importer.

## Safety and publishing

- Generation does not publish anything to the live question bank.
- The importer validates structure and stages records privately.
- Review the staged questions and their explanations before approval.
- Promote only approved rows. The public quiz RPCs expose published, verified
  rows only.
- Duplicate hashes are enforced by the database on promotion.
- These templates use bounded arithmetic and explicit transformations; they
  are not a substitute for human review of Hindi wording and distractors.

## Current coverage limitation

This is an initial generator for 5 of the 12 supported categories. Analogy,
Blood Relations, Classification, Logical Reasoning, Non-Verbal Reasoning,
Puzzles, and Verbal Reasoning need their own constrained templates and
answer-validation tests before bulk generation. Do not represent generated
candidate counts as published question counts.
