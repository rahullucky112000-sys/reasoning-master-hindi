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
    "Direction Test", "Coding-Decoding", "Analogy", "Classification",
    "Verbal Reasoning", "Logical Reasoning", "Puzzles", "Non-Verbal Reasoning",
    "Blood Relations",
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


def generate_analogy(rng, n):
    out=[]
    for _ in range(n):
        value=rng.randint(2,10000)
        multiplier=rng.randint(2,9)
        answer=(value+1)*multiplier
        opts,idx=shuffled(answer,[answer+multiplier,answer-multiplier,answer+2*multiplier],rng)
        out.append(item("Analogy",f"{value} : {value*multiplier} :: {value+1} : ?",opts,idx,f"पहले युग्म में {value} को {multiplier} से गुणा किया गया है। उसी नियम से {value+1} × {multiplier} = {answer} होगा।"))
    return out

def generate_classification(rng,n):
    groups=[
        (["सेब","आम","केला","गाजर"],"गाजर","सब्ज़ी"),
        (["कुर्सी","मेज़","सोफ़ा","गुलाब"],"गुलाब","फूल"),
        (["सोमवार","मंगलवार","शुक्रवार","जनवरी"],"जनवरी","महीना"),
        (["तांबा","लोहा","सोना","लकड़ी"],"लकड़ी","अधातु"),
        (["कबूतर","तोता","कौआ","बाघ"],"बाघ","स्तनधारी"),
        (["वृत्त","त्रिभुज","वर्ग","घन"],"घन","त्रि-आयामी आकृति"),
        (["मीटर","किलोमीटर","सेंटीमीटर","लीटर"],"लीटर","आयतन की इकाई"),
        (["गंगा","यमुना","गोदावरी","हिमालय"],"हिमालय","पर्वत"),
        (["शेर","चीता","तेंदुआ","हिरण"],"हिरण","शाकाहारी"),
        (["हाइड्रोजन","ऑक्सीजन","नाइट्रोजन","पानी"],"पानी","यौगिक")
    ]
    prompts=["निम्नलिखित में से अलग शब्द चुनिए: ","कौन-सा विकल्प बाकी तीन से भिन्न है? ","समूह में असंगत शब्द पहचानिए: ","इन चार में से अलग वस्तु कौन-सी है? ","वर्गीकरण के अनुसार अलग विकल्प चुनें: "]
    out=[]
    for _ in range(n):
        if rng.random()<0.88:
            divisor=rng.randint(2,12)
            base=divisor*rng.randint(10,50000)
            good=[]
            while len(good)<3:
                candidate=base+divisor*rng.randint(1,1000)
                if candidate not in good:
                    good.append(candidate)
            bad=base+1
            while bad%divisor==0:
                bad+=1
            vals=good+[bad]
            opts,idx=shuffled(bad,good,rng)
            q=rng.choice(prompts)+" , ".join(opts)
            explanation=f"तीन संख्याएँ {divisor} से पूरी तरह विभाजित होती हैं, जबकि {bad} को {divisor} से विभाजित करने पर शेष बचता है। इसलिए {bad} अलग है।"
        else:
            vals,odd,why=rng.choice(groups)
            opts,idx=shuffled(odd,[v for v in vals if v!=odd],rng)
            q=rng.choice(prompts)+" , ".join(opts)
            explanation=f"{odd} {why} है जबकि शेष तीन एक ही समूह के हैं।"
        out.append(item("Classification",q,opts,idx,explanation))
    return out

def generate_verbal(rng,n):
    out=[]; names=["अमन","सीमा","रवि","नेहा","कविता","मोहन","रीना","विकास","पूजा","करण"]
    for _ in range(n):
        x,y=rng.sample(names,2); a=rng.randint(2,20); b=a+rng.randint(1,10)
        correct=f"{y}, {x} से बड़ा/बड़ी है"; wrong=[f"{x}, {y} से बड़ा/बड़ी है","दोनों की आयु समान है","दी गई जानकारी से निष्कर्ष नहीं निकलता"]
        opts,idx=shuffled(correct,wrong,rng)
        out.append(item("Verbal Reasoning",f"{x} की आयु {a} वर्ष और {y} की आयु {b} वर्ष है। सही निष्कर्ष चुनिए।",opts,idx,f"{b} वर्ष, {a} वर्ष से अधिक हैं। इसलिए {y}, {x} से बड़ा/बड़ी है।"))
    return out

def generate_logical(rng,n):
    out=[]
    for _ in range(n):
        a=rng.randint(2,5000); d=rng.randint(2,100); seq=[a+i*d for i in range(4)]; ans=a+4*d
        opts,idx=shuffled(ans,[ans+d,ans-d,ans+2*d],rng)
        out.append(item("Logical Reasoning","अगला पद ज्ञात करें: "+", ".join(map(str,seq))+", ?",opts,idx,f"हर चरण में {d} की वृद्धि है। अगला पद {seq[-1]} + {d} = {ans} है।"))
    return out

def generate_puzzles(rng,n):
    out=[]
    for _ in range(n):
        a=rng.randint(5,5000); b=rng.randint(2,50); c=rng.randint(2,30); total=a+b*c
        opts,idx=shuffled(a,[a+1,a-1,a+3],rng)
        out.append(item("Puzzles",f"एक संख्या में {b} का {c} गुना जोड़ने पर {total} मिलता है। मूल संख्या क्या थी?",opts,idx,f"मूल संख्या = {total} - ({b} × {c}) = {total} - {b*c} = {a}।"))
    return out

def generate_nonverbal(rng,n):
    symbols=["○","△","□","◇","☆","⬟"]; out=[]
    for _ in range(n):
        sym=rng.choice(symbols); step=rng.randint(1,5); start=rng.randint(1,1000); seq=[start+i*step for i in range(4)]; ans=start+4*step
        opts,idx=shuffled(f"{sym} {ans}",[f"{sym} {ans+step}",f"{sym} {ans-step}",f"{sym} {ans+2*step}"],rng)
        out.append(item("Non-Verbal Reasoning",f"आकृति-श्रृंखला: {sym} {seq[0]}, {sym} {seq[1]}, {sym} {seq[2]}, {sym} {seq[3]}। अगला पद?",opts,idx,f"आकृति {sym} समान है और संख्या हर बार {step} बढ़ती है। अगली संख्या {ans} होगी।"))
    return out

def generate_blood_relations(rng,n):
    out=[]; names=["अजय","विजय","संजय","रोहित","मोहन","सोहन","अमित","सुमित","राहुल","करण","नीरज","दीपक"]
    for _ in range(n):
        child,parent,grand=rng.sample(names,3)
        parent_gender=rng.choice(["पुत्र","पुत्री"])
        grand_gender=rng.choice(["पिता","माता"])
        if grand_gender=="पिता":
            correct="दादा" if parent_gender=="पुत्र" else "नाना"
        else:
            correct="दादी" if parent_gender=="पुत्र" else "नानी"
        wrong=[v for v in ["दादा","दादी","नाना","नानी"] if v!=correct]
        opts,idx=shuffled(correct,wrong,rng)
        out.append(item("Blood Relations",f"{child}, {parent} का बेटा/बेटी है। {parent}, {grand} के {parent_gender} हैं और {grand} {grand_gender} हैं। {grand}, {child} के क्या लगते हैं?",opts,idx,f"{parent}, {grand} के {parent_gender} हैं। इसलिए {grand}, {child} के {correct} लगते हैं।"))
    return out


GENERATORS = {
    "Number Series": generate_number_series,
    "Missing Numbers": generate_missing_numbers,
    "Mathematical Reasoning": generate_math,
    "Direction Test": generate_direction,
    "Coding-Decoding": generate_coding,
    "Analogy": generate_analogy,
    "Classification": generate_classification,
    "Verbal Reasoning": generate_verbal,
    "Logical Reasoning": generate_logical,
    "Puzzles": generate_puzzles,
    "Non-Verbal Reasoning": generate_nonverbal,
    "Blood Relations": generate_blood_relations,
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
