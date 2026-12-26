#!/usr/bin/env python3
"""Generate deterministic, answer-checked Hindi reasoning questions as JSONL.

This is a content generator, not a publisher. Review output before using
tools/import_questions.py; staging rows remain unpublished until approved.
"""
import argparse
import json
import random
from pathlib import Path

CATEGORIES = [
    "Number Series", "Missing Numbers", "Mathematical Reasoning",
    "Direction Test", "Coding-Decoding",
]

def item(category, question, options, answer, explanation, difficulty="easy"):
    assert len(options) == 4 and len(set(options)) == 4
    assert 0 <= answer < 4
    return {
        "category": category, "difficulty": difficulty,
        "question_hi": question, "options": [str(x) for x in options],
        "correct_option": answer, "explanation_hi": explanation,
        "source_type": "generated",
    }

def shuffled(correct, distractors, rng):
    values = [str(correct)] + [str(x) for x in distractors]
    assert len(set(values)) == 4
    rng.shuffle(values)
    return values, values.index(str(correct))

def generate_number_series(rng, n):
    out = []
    for i in range(n):
        a = rng.randint(2, 5000)
        d = rng.randint(2, 300)
        length = rng.choice([4, 5])
        seq = [a + d*j for j in range(length)]
        correct = a + d*length
        opts, idx = shuffled(correct, [correct+d, correct-d, correct+2*d], rng)
        q = "श्रृंखला में अगली संख्या ज्ञात कीजिए: " + ", ".join(map(str, seq)) + ", ?"
        e = f"हर बार {d} जोड़ा गया है। इसलिए अगली संख्या {seq[-1]} + {d} = {correct} होगी।"
        out.append(item("Number Series", q, opts, idx, e))
    return out

def generate_missing_numbers(rng, n):
    out = []
    for _ in range(n):
        a, d = rng.randint(3, 5000), rng.randint(2, 100)
        pos = rng.randint(1, 4)
        seq = [a+d*j for j in range(5)]
        correct = seq[pos]
        shown = ["?" if j == pos else str(v) for j, v in enumerate(seq)]
        opts, idx = shuffled(correct, [correct+d, correct-d, correct+2*d], rng)
        q = "रिक्त स्थान भरिए: " + ", ".join(shown)
        e = f"यह समानांतर अंतर {d} वाली श्रृंखला है। प्रत्येक पद में {d} जुड़ता है, इसलिए रिक्त संख्या {correct} है।"
        out.append(item("Missing Numbers", q, opts, idx, e))
    return out

def generate_math(rng, n):
    out = []
    for _ in range(n):
        a, b = rng.randint(12, 80), rng.randint(2, 20)
        op = rng.choice(["+", "-", "×"])
        if op == "+":
            correct, expr, explanation = a+b, f"{a} + {b}", f"{a} + {b} = {a+b}"
        elif op == "-":
            a = max(a, b+1)
            correct, expr, explanation = a-b, f"{a} - {b}", f"{a} - {b} = {a-b}"
        else:
            a, b = rng.randint(3, 20), rng.randint(2, 12)
            correct, expr, explanation = a*b, f"{a} × {b}", f"{a} × {b} = {a*b}"
        candidates = [correct+1, correct-1, correct+3]
        opts, idx = shuffled(correct, candidates, rng)
        out.append(item("Mathematical Reasoning", f"{expr} का मान क्या है?", opts, idx,
                        f"गणना: {explanation}। अतः सही उत्तर {correct} है।"))
    return out

def generate_direction(rng, n):
    out = []
    dirs = ["उत्तर", "दक्षिण", "पूर्व", "पश्चिम"]
    # Coordinates avoid ambiguous compass-turn wording.
    while len(out) < n:
        x, y = 0, 0
        moves = []
        for _step in range(3):
            direction = rng.choice(dirs)
            distance = rng.randint(2, 9)
            moves.append((direction, distance))
            if direction == "उत्तर": y += distance
            elif direction == "दक्षिण": y -= distance
            elif direction == "पूर्व": x += distance
            else: x -= distance
        dx, dy = x, y
        if dx == 0 and dy == 0:
            continue
        if abs(dx) >= abs(dy):
            correct = ("पूर्व" if dx > 0 else "पश्चिम") if dy == 0 else (("उत्तर-पूर्व" if dx > 0 else "उत्तर-पश्चिम") if dy > 0 else ("दक्षिण-पूर्व" if dx > 0 else "दक्षिण-पश्चिम"))
        else:
            correct = ("उत्तर" if dy > 0 else "दक्षिण") if dx == 0 else (("उत्तर-पूर्व" if dy > 0 else "दक्षिण-पूर्व") if dx > 0 else ("उत्तर-पश्चिम" if dy > 0 else "दक्षिण-पश्चिम"))
        labels = ["उत्तर", "दक्षिण", "पूर्व", "पश्चिम", "उत्तर-पूर्व", "उत्तर-पश्चिम", "दक्षिण-पूर्व", "दक्षिण-पश्चिम"]
        distractors = [v for v in labels if v != correct]
        opts, idx = shuffled(correct, rng.sample(distractors, 3), rng)
        desc = "। ".join(f"{d} की ओर {dist} कदम" for d, dist in moves)
        explanation = f"पूर्व-पश्चिम का शुद्ध अंतर {dx} और उत्तर-दक्षिण का शुद्ध अंतर {dy} है। इसलिए अंतिम दिशा {correct} है।"
        out.append(item("Direction Test", f"एक व्यक्ति पहले {desc} चलता है। वह प्रारंभिक स्थान से किस दिशा में है?", opts, idx, explanation))
    return out

def generate_coding(rng, n):
    out = []
    for _ in range(n):
        shift = rng.randint(1, 5)
        word = "".join(chr(rng.randint(65, 85)) for _ in range(rng.randint(3, 5)))
        coded = "".join(chr((ord(c)-65+shift) % 26 + 65) for c in word)
        wrong = []
        for delta in [1, 2, 3]:
            wrong.append("".join(chr((ord(c)-65+((shift+delta-1)%25+1)) % 26 + 65) for c in word))
        opts, idx = shuffled(coded, wrong, rng)
        explanation = f"हर अक्षर को अंग्रेज़ी वर्णमाला में {shift} स्थान आगे बढ़ाया गया है। " + f"{word} का कूट {coded} है।"
        out.append(item("Coding-Decoding", f"यदि किसी शब्द के प्रत्येक अक्षर को अंग्रेज़ी वर्णमाला में {shift} स्थान आगे लिखें, तो {word} का कूट क्या होगा?", opts, idx, explanation))
    return out

GENERATORS = {
    "Number Series": generate_number_series,
    "Missing Numbers": generate_missing_numbers,
    "Mathematical Reasoning": generate_math,
    "Direction Test": generate_direction,
    "Coding-Decoding": generate_coding,\n    "Analogy": generate_analogy,\n    "Classification": generate_classification,\n    "Verbal Reasoning": generate_verbal,\n    "Logical Reasoning": generate_logical,\n    "Puzzles": generate_puzzles,\n    "Non-Verbal Reasoning": generate_nonverbal,\n    "Blood Relations": generate_blood_relations,
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=1000, help="questions per supported category")
    parser.add_argument("--seed", type=int, default=20261226)
    parser.add_argument("--output", default="data/generated_questions.jsonl")
    args = parser.parse_args()
    if args.count < 1 or args.count > 200000:
        raise SystemExit("--count must be between 1 and 200000 per category")
    rng = random.Random(args.seed)
    rows = []
    seen = set()
    for category, fn in GENERATORS.items():
        # Deterministic collision retries; reject exact duplicate question text.
        made, attempts = 0, 0
        while made < args.count and attempts < args.count * 30:
            attempts += 1
            candidate = fn(rng, 1)[0]
            key = (candidate["category"], candidate["question_hi"])
            if key in seen:
                continue
            seen.add(key)
            rows.append(candidate)
            made += 1
        if made != args.count:
            raise SystemExit(f"Could only create {made}/{args.count} unique questions for {category}")
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Generated {len(rows)} unique questions across {len(GENERATORS)} categories: {path}")

if __name__ == "__main__":
    main()
