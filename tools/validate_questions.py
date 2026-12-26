#!/usr/bin/env python3
"""Semantic quality checks for generated Hindi reasoning question JSONL."""
import json
import re
import sys
from pathlib import Path

EXPECTED = {
    "Number Series", "Missing Numbers", "Mathematical Reasoning", "Direction Test",
    "Coding-Decoding", "Analogy", "Classification", "Verbal Reasoning",
    "Logical Reasoning", "Puzzles", "Non-Verbal Reasoning", "Blood Relations",
}

def fail(i, category, message):
    raise ValueError(f"row {i} [{category}]: {message}")

def validate(row, i):
    category = row.get("category")
    if category not in EXPECTED:
        fail(i, category, "unknown category")
    q, opts, exp = row.get("question_hi"), row.get("options"), row.get("explanation_hi")
    if not isinstance(q, str) or not q.strip() or not isinstance(exp, str) or not exp.strip():
        fail(i, category, "question/explanation is empty")
    if not isinstance(opts, list) or len(opts) != 4 or any(not isinstance(x, str) or not x.strip() for x in opts):
        fail(i, category, "must have four non-empty string options")
    if len(set(opts)) != 4:
        fail(i, category, "duplicate options")
    idx = row.get("correct_option")
    if not isinstance(idx, int) or isinstance(idx, bool) or idx not in range(4):
        fail(i, category, "invalid correct_option index")
    ans = opts[idx]

    if category == "Number Series":
        m = re.search(r"श्रृंखला में अगली संख्या ज्ञात कीजिए: ([\d, ]+), \?", q)
        if not m: fail(i, category, "question format mismatch")
        seq = [int(x.strip()) for x in m.group(1).split(",")]
        expected = seq[-1] + (seq[1] - seq[0])
        if int(ans) != expected: fail(i, category, "incorrect next term")
    elif category == "Missing Numbers":
        m = re.search(r"रिक्त स्थान भरिए: ([\d?, ]+)", q)
        if not m: fail(i, category, "question format mismatch")
        raw = [x.strip() for x in m.group(1).split(",")]
        pos = raw.index("?")
        known = [(j, int(v)) for j, v in enumerate(raw) if v != "?"]
        (j0, v0), (j1, v1) = known[:2]
        step = (v1-v0)//(j1-j0)
        if int(ans) != v0 + step*(pos-j0): fail(i, category, "incorrect missing term")
    elif category == "Mathematical Reasoning":
        m = re.search(r"([\d]+) ([+×-]) ([\d]+) का मान क्या है", q)
        if not m: fail(i, category, "question format mismatch")
        a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
        expected = a+b if op == "+" else a-b if op == "-" else a*b
        if int(ans) != expected: fail(i, category, "incorrect arithmetic answer")
    elif category == "Direction Test":
        moves = re.findall(r"(उत्तर|दक्षिण|पूर्व|पश्चिम) की ओर (\d+) कदम", q)
        if len(moves) != 3: fail(i, category, "expected three moves")
        x = y = 0
        for direction, distance in moves:
            d = int(distance)
            if direction == "उत्तर": y += d
            elif direction == "दक्षिण": y -= d
            elif direction == "पूर्व": x += d
            else: x -= d
        if x == 0 and y == 0: fail(i, category, "zero displacement")
        if abs(x) >= abs(y):
            expected = ("पूर्व" if x > 0 else "पश्चिम") if y == 0 else (("उत्तर-पूर्व" if x > 0 else "उत्तर-पश्चिम") if y > 0 else ("दक्षिण-पूर्व" if x > 0 else "दक्षिण-पश्चिम"))
        else:
            expected = ("उत्तर" if y > 0 else "दक्षिण") if x == 0 else (("उत्तर-पूर्व" if y > 0 else "दक्षिण-पूर्व") if x > 0 else ("उत्तर-पश्चिम" if y > 0 else "दक्षिण-पश्चिम"))
        if ans != expected: fail(i, category, "incorrect final direction")
    elif category == "Coding-Decoding":
        m = re.search(r"में (\d+) स्थान आगे लिखें, तो ([A-Z]+) का कूट", q)
        if not m: fail(i, category, "question format mismatch")
        shift, word = int(m.group(1)), m.group(2)
        expected = "".join(chr((ord(c)-65+shift)%26+65) for c in word)
        if ans != expected: fail(i, category, "incorrect coded word")
    elif category == "Analogy":
        m = re.search(r"(\d+) : (\d+) :: (\d+) : \?", q)
        if not m: fail(i, category, "question format mismatch")
        a, b, c = map(int, m.groups())
        if int(ans) != c*(b//a) or b % a: fail(i, category, "analogy multiplier mismatch")
    elif category == "Classification":
        m = re.search(r"तीन संख्याएँ (\d+) से पूरी तरह विभाजित", exp)
        if not m: fail(i, category, "missing divisibility rule")
        divisor = int(m.group(1))
        nums = [int(x) for x in opts]
        if int(ans) % divisor == 0 or sum(v % divisor == 0 for v in nums) != 3:
            fail(i, category, "classification rule does not identify exactly one odd item")
    elif category == "Verbal Reasoning":
        m = re.search(r"की आयु (\d+) वर्ष और .*? की आयु (\d+) वर्ष", q)
        if not m: fail(i, category, "question format mismatch")
        if int(m.group(2)) <= int(m.group(1)): fail(i, category, "age comparison is not greater")
        if "बड़ा/बड़ी है" not in ans or "निष्कर्ष नहीं" in ans: fail(i, category, "incorrect age conclusion")
    elif category == "Logical Reasoning":
        m = re.search(r"अगला पद ज्ञात करें: ([\d, ]+), \?", q)
        if not m: fail(i, category, "question format mismatch")
        seq = [int(x.strip()) for x in m.group(1).split(",")]
        if len(set(seq[j+1]-seq[j] for j in range(len(seq)-1))) != 1:
            fail(i, category, "sequence is not arithmetic")
        if int(ans) != seq[-1] + seq[1]-seq[0]: fail(i, category, "incorrect next term")
    elif category == "Puzzles":
        m = re.search(r"में (\d+) का (\d+) गुना जोड़ने पर (\d+) मिलता है", q)
        if not m: fail(i, category, "question format mismatch")
        b, c, total = map(int, m.groups())
        if int(ans) != total-b*c: fail(i, category, "incorrect reverse-operation answer")
    elif category == "Non-Verbal Reasoning":
        if "आकृति-श्रृंखला:" not in q or "अगला पद" not in q:
            fail(i, category, "question format mismatch")
        body = q.split("आकृति-श्रृंखला:", 1)[1].split("।", 1)[0].strip()
        tokens = body.split()
        if not tokens: fail(i, category, "missing shape symbol")
        symbol = tokens[0]
        seq = [int(x) for x in re.findall(r"\d+", body)]
        if len(seq) != 4 or len(set(seq[j+1]-seq[j] for j in range(3))) != 1:
            fail(i, category, "invalid visual-number sequence")
        if ans != f"{symbol} {seq[-1]+seq[1]-seq[0]}": fail(i, category, "incorrect next visual term")
    elif category == "Blood Relations":
        m = re.search(r"(व्यक्ति\d+), (व्यक्ति\d+) का बेटा/बेटी है। (व्यक्ति\d+), (व्यक्ति\d+) के (पुत्र|पुत्री) हैं और (व्यक्ति\d+) (पिता|माता) हैं", q)
        if not m: fail(i, category, "question format mismatch")
        child, parent, repeated_parent, grand, parent_gender, grand_name, grand_gender = m.groups()
        if parent != repeated_parent or grand != grand_name or len({child, parent, grand}) != 3:
            fail(i, category, "inconsistent relation identities")
        expected = ("दादा" if parent_gender == "पुत्र" else "नाना") if grand_gender == "पिता" else ("दादी" if parent_gender == "पुत्र" else "नानी")
        if ans != expected: fail(i, category, "incorrect grandparent relation")

    explanation_has_answer = ans in exp
    if category == "Non-Verbal Reasoning":
        explanation_has_answer = ans.split()[-1] in exp
    if not explanation_has_answer:
        fail(i, category, "correct option is not referenced in explanation")
    if row.get("source_type") != "generated":
        fail(i, category, "unexpected source_type")

def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/generated_questions.jsonl")
    counts = {c: 0 for c in EXPECTED}
    seen = set()
    total = 0
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if not line.strip(): continue
            row = json.loads(line)
            validate(row, i)
            key = (row["category"], row["question_hi"].strip())
            if key in seen: fail(i, row["category"], "duplicate question text")
            seen.add(key)
            counts[row["category"]] += 1
            total += 1
    if set(c for c, n in counts.items() if n) != EXPECTED:
        raise ValueError("one or more categories are missing")
    print(f"Quality checks passed: {total} questions; {len(EXPECTED)} categories; semantic answer, options, explanation and uniqueness checks passed.")
    for category in sorted(counts):
        print(f"{category}: {counts[category]}")

if __name__ == "__main__":
    main()
